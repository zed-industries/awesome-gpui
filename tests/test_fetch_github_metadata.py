import json
from datetime import datetime, timezone
from io import BytesIO
from urllib.error import URLError

from scripts import fetch_github_metadata as github_metadata


def project(repo):
    return {"repo_url": f"https://github.com/{repo}"}


def metadata(stars=1234, archived=False):
    return {
        "stargazerCount": stars,
        "defaultBranchRef": {"target": {"committedDate": datetime.now(timezone.utc).isoformat()}},
        "isArchived": archived,
    }


def test_sequential_batches_restart_aliases(monkeypatch, capsys):
    projects = [project(f"owner/repo{i}") for i in range(101)]
    sizes = []

    def fetch(batch, token):
        assert token == "test-token"
        sizes.append(len(batch))
        data = {f"r{i}": metadata(int(repo.removeprefix("owner/repo")))
                for i, (repo, _) in enumerate(batch)}
        data["rateLimit"] = {"cost": 1, "remaining": 1000 - len(sizes)}
        return {"data": data}

    monkeypatch.setattr(github_metadata, "fetch_batch", fetch)
    github_metadata.add_metadata(projects, "test-token")
    assert sizes == [100, 1]
    assert [p["stars"] for p in projects] == list(range(101))
    assert all(p["last_commit_at"] and not p["archived"] for p in projects)
    assert all(p["metadata_fetched_at"] and "activity" not in p for p in projects)
    assert "998 remaining" in capsys.readouterr().out


def test_shared_targets_use_variables_and_one_request(monkeypatch):
    root = project("owner/repo")
    path = project("owner/repo/tree/main/a%22b")
    duplicate = path.copy()
    website = {"website_url": "https://github.com/website-only/project"}
    requests = []

    def send(request, timeout):
        assert request.full_url == "https://api.github.com/graphql"
        assert request.get_header("Authorization") == "Bearer test-token"
        requests.append(json.loads(request.data))
        target = {"committedDate": "2026-01-01T00:00:00Z", "p0": {"nodes": []}}
        repo = dict(metadata(), defaultBranchRef={"target": target})
        return BytesIO(json.dumps({"data": {"r0": repo}}).encode())

    monkeypatch.setattr(github_metadata, "urlopen", send)
    github_metadata.add_metadata([root, path, duplicate, website], "test-token")
    body, = requests
    assert body["variables"] == {"owner0": "owner", "name0": "repo", "path0_0": 'a"b'}
    assert 'a"b' not in body["query"]
    assert body["query"].count("history(") == 1
    assert "pushedAt" not in body["query"]
    assert root["last_commit_at"] == "2026-01-01T00:00:00Z"
    assert path["last_commit_at"] is duplicate["last_commit_at"] is None
    assert path["stars"] == duplicate["stars"] == 1234
    assert "stars" not in website and "last_commit_at" not in website


def test_partial_errors_keep_sibling_repositories_and_directories(monkeypatch, capsys):
    missing = project("z/missing/tree/main/src")
    broken = project("a/repo/tree/main/broken")
    old = project("a/repo/tree/main/old")
    archived = project("a/archive")
    target = {"p0": None, "p1": {"nodes": [{"committedDate": "2000-01-01T00:00:00Z"}]}}
    response = {
        "data": {
            "r0": None,
            "r1": dict(metadata(), defaultBranchRef={"target": target}),
            "r2": metadata(archived=True),
        },
        "errors": [
            {"path": ["r0"], "message": "not found"},
            {"path": ["r1", "defaultBranchRef", "target", "p0"], "message": "unavailable"},
        ],
    }
    monkeypatch.setattr(github_metadata, "fetch_batch", lambda *_: response)
    github_metadata.add_metadata([missing, broken, old, archived], "token")
    assert "stars" not in missing and "last_commit_at" not in missing
    assert broken["stars"] == 1234 and "last_commit_at" not in broken
    assert old["last_commit_at"] == "2000-01-01T00:00:00Z"
    assert archived["archived"] is True
    warnings = capsys.readouterr().err.splitlines()
    assert len(warnings) == 2
    assert "a/repo/broken: unavailable" in warnings[0]
    assert "z/missing: not found" in warnings[1]


def test_failed_batch_continues_but_exhausted_quota_stops(monkeypatch, capsys):
    projects = [project(f"a/repo{i}") for i in range(3)]

    def fetch(batch, token):
        if batch[0][0] == "a/repo0":
            raise URLError("offline")
        return {"data": {"r0": metadata(), "rateLimit": {"cost": 1, "remaining": 0}}}

    monkeypatch.setattr(github_metadata, "BATCH_SIZE", 1)
    monkeypatch.setattr(github_metadata, "fetch_batch", fetch)
    github_metadata.add_metadata(projects, "token")
    assert ["stars" in p for p in projects] == [False, True, False]
    assert "offline" in capsys.readouterr().err


def test_published_metadata_survives_failures_without_replacing_project_data(monkeypatch):
    root = project("a/repo")
    broken = project("a/repo/tree/main/broken")
    empty = project("a/repo/tree/main/empty")
    new = project("a/repo/tree/main/new")
    missing = project("a/missing")
    projects = [root, broken, empty, new, missing]
    previous = [
        dict(p, name="Old name", stars=42, archived=True,
             last_commit_at="2025-01-01T00:00:00Z", metadata_fetched_at="2025-01-02T00:00:00Z")
        for p in (root, broken, empty, missing)
    ]

    def download(url, timeout):
        assert url == github_metadata.PUBLISHED_CATALOG
        return BytesIO(json.dumps({"projects": previous}).encode())

    monkeypatch.setattr(github_metadata, "urlopen", download)
    github_metadata.restore_metadata(projects)
    assert new == project("a/repo/tree/main/new")
    assert all("name" not in p for p in projects)
    target = {"committedDate": "2026-01-01T00:00:00Z", "p0": None, "p1": {"nodes": []}, "p2": None}
    repo = dict(metadata(stars=0), defaultBranchRef={"target": target})
    response = {"data": {"r0": repo, "r1": None}}
    monkeypatch.setattr(github_metadata, "fetch_batch", lambda *_: response)
    github_metadata.add_metadata(projects, "token")

    assert root["last_commit_at"] == target["committedDate"]
    assert root["metadata_fetched_at"] != previous[0]["metadata_fetched_at"]
    assert broken["stars"] == 0 and broken["archived"] is False
    assert broken["last_commit_at"] == previous[1]["last_commit_at"]
    assert broken["metadata_fetched_at"] == previous[1]["metadata_fetched_at"]
    assert empty["last_commit_at"] is None
    assert "last_commit_at" not in new
    assert dict(missing, name="Old name") == previous[-1]


def test_unavailable_catalog_does_not_block_refresh(monkeypatch, capsys):
    def offline(url, timeout):
        raise URLError("offline")

    projects = [project("a/repo")]
    monkeypatch.setattr(github_metadata, "urlopen", offline)
    github_metadata.restore_metadata(projects)
    assert "previous catalog unavailable" in capsys.readouterr().err
    monkeypatch.setattr(github_metadata, "fetch_batch", lambda *_: {"data": {"r0": metadata()}})
    github_metadata.add_metadata(projects, "token")
    assert projects[0]["stars"] == 1234
