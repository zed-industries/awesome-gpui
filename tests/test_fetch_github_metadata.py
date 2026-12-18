import json
from datetime import UTC, datetime
from io import BytesIO
from urllib.error import URLError

from scripts import metadata as pipeline
from scripts.metadata import github


def url(repo):
    return f"https://github.com/{repo}"


def github_urls(urls: list[str]) -> list[pipeline.GitHubUrl]:
    return pipeline.bucket_repositories({"repo_url": u} for u in urls).github


def metadata(stars=1234, archived=False):
    return {
        "stargazerCount": stars,
        "defaultBranchRef": {
            "target": {"committedDate": datetime.now(UTC).isoformat()}
        },
        "isArchived": archived,
    }


def test_sequential_batches_restart_aliases(monkeypatch, capsys):
    urls = [url(f"owner/repo{i}") for i in range(101)]
    sizes = []

    def fetch(batch, token):
        assert token == "test-token"
        sizes.append(len(batch))
        data = {
            f"r{i}": metadata(int(repo.removeprefix("owner/repo")))
            for i, (repo, _) in enumerate(batch)
        }
        data["rateLimit"] = {"cost": 1, "remaining": 1000 - len(sizes)}
        return {"data": data}

    monkeypatch.setattr(github, "fetch_batch", fetch)
    results = github.GitHubProvider("test-token").fetch(github_urls(urls))
    assert sizes == [100, 1]
    assert [results[u]["stars"] for u in urls] == list(range(101))
    assert all(p["last_commit_at"] and not p["archived"] for p in results.values())
    assert "998 remaining" in capsys.readouterr().out


def test_shared_targets_use_variables_and_one_request(monkeypatch):
    root = url("owner/repo")
    path = url("owner/repo/tree/main/a%22b")
    alias = "https://www.github.com/owner/repo/tree/main/a%22b"
    requests = []

    def send(request, timeout):
        assert request.full_url == "https://api.github.com/graphql"
        assert request.get_header("Authorization") == "Bearer test-token"
        requests.append(json.loads(request.data))
        target = {"committedDate": "2026-01-01T00:00:00Z", "p0": {"nodes": []}}
        repo = dict(metadata(), defaultBranchRef={"target": target})
        return BytesIO(json.dumps({"data": {"r0": repo}}).encode())

    monkeypatch.setattr(github, "urlopen", send)
    provider = github.GitHubProvider("test-token")
    results = provider.fetch(github_urls([root, path, alias]))
    (body,) = requests
    assert body["variables"] == {"owner0": "owner", "name0": "repo", "path0_0": 'a"b'}
    assert 'a"b' not in body["query"]
    assert body["query"].count("history(") == 1
    assert "pushedAt" not in body["query"]
    assert results[root]["last_commit_at"] == "2026-01-01T00:00:00Z"
    assert (
        results[path]
        == results[alias]
        == {
            "stars": 1234,
            "archived": False,
            "last_commit_at": None,
        }
    )


def test_partial_errors_keep_sibling_repositories_and_directories(monkeypatch, capsys):
    missing = url("z/missing/tree/main/src")
    broken = url("a/repo/tree/main/broken")
    old = url("a/repo/tree/main/old")
    archived = url("a/archive")
    target = {"p0": None, "p1": {"nodes": [{"committedDate": "2000-01-01T00:00:00Z"}]}}
    response = {
        "data": {
            "r0": None,
            "r1": dict(metadata(), defaultBranchRef={"target": target}),
            "r2": metadata(archived=True),
        },
        "errors": [
            {"path": ["r0"], "message": "not found"},
            {
                "path": ["r1", "defaultBranchRef", "target", "p0"],
                "message": "unavailable",
            },
        ],
    }
    monkeypatch.setattr(github, "fetch_batch", lambda *_: response)
    urls = github_urls([missing, broken, old, archived])
    results = github.GitHubProvider("token").fetch(urls)
    assert missing not in results
    assert results[broken] == {"stars": 1234, "archived": False}
    assert results[old]["last_commit_at"] == "2000-01-01T00:00:00Z"
    assert results[archived]["archived"] is True
    warnings = capsys.readouterr().err.splitlines()
    assert len(warnings) == 2
    assert "a/repo/broken: unavailable" in warnings[0]
    assert "z/missing: not found" in warnings[1]


def test_failed_batch_continues_but_exhausted_quota_stops(monkeypatch, capsys):
    urls = [url(f"a/repo{i}") for i in range(3)]

    def fetch(batch, token):
        if batch[0][0] == "a/repo0":
            raise URLError("offline")
        return {"data": {"r0": metadata(), "rateLimit": {"cost": 1, "remaining": 0}}}

    monkeypatch.setattr(github, "BATCH_SIZE", 1)
    monkeypatch.setattr(github, "fetch_batch", fetch)
    results = github.GitHubProvider("token").fetch(github_urls(urls))
    assert list(results) == [urls[1]]
    assert results[urls[1]]["stars"] == 1234
    warnings = capsys.readouterr().err
    assert "offline" in warnings
    assert "rate limit exhausted" in warnings


def test_failed_directory_retains_date_but_empty_directory_clears_it(monkeypatch):
    broken = {"repo_url": url("a/repo/tree/main/broken")}
    empty = {"repo_url": url("a/repo/tree/main/empty")}
    date = "2025-01-01T00:00:00Z"
    previous = [
        dict(p, stars=42, archived=True, last_commit_at=date) for p in (broken, empty)
    ]
    catalog = json.dumps({"projects": previous}).encode()
    monkeypatch.setattr(pipeline, "urlopen", lambda *args, **kwargs: BytesIO(catalog))
    target = {"committedDate": "2026-01-01T00:00:00Z", "p0": None, "p1": {"nodes": []}}
    repo = dict(metadata(stars=0), defaultBranchRef={"target": target})
    monkeypatch.setattr(github, "fetch_batch", lambda *_: {"data": {"r0": repo}})
    pipeline.refresh_metadata([broken, empty], github=github.GitHubProvider("token"))

    assert broken["stars"] == 0 and broken["archived"] is False
    assert broken["last_commit_at"] == date
    assert empty["last_commit_at"] is None
