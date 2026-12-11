import threading
from datetime import datetime, timezone
from urllib.error import URLError

from scripts import github_metadata


def project(name, repo_url=None, **links):
    return {
        "name": name,
        **({"repo_url": repo_url} if repo_url else {}),
        **links,
        "category": "Libraries",
        "description": name,
    }


def metadata(archived=False):
    return {
        "stargazers_count": 1234,
        "pushed_at": datetime.now(timezone.utc).isoformat(),
        "archived": archived,
    }


def test_requests_overlap_with_at_most_eight_workers(monkeypatch):
    projects = [
        project(str(i), f"https://github.com/owner/repo{i}/tree/main/src")
        for i in range(16)
    ]
    barrier = threading.Barrier(8, timeout=10)
    lock = threading.Lock()
    active = 0
    peak = 0
    calls = []

    def fetch(path, token, params=None):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
            calls.append((path, token, params))
        try:
            # All eight workers must reach each batch, in both request phases.
            barrier.wait()
            if params:
                return [{"commit": {"committer": {"date": metadata()["pushed_at"]}}}]
            return metadata()
        finally:
            with lock:
                active -= 1

    monkeypatch.setattr(github_metadata, "github_get", fetch)
    github_metadata.add_metadata(projects, "test-token")

    assert peak == 8
    assert len(calls) == 32
    assert all(token == "test-token" for _, token, _ in calls)
    assert [p["name"] for p in projects] == [str(i) for i in range(16)]
    assert all(p["stars"] == 1234 for p in projects)
    assert all(p["activity"] == "active" for p in projects)


def test_shared_targets_are_deduplicated_and_non_github_is_skipped(monkeypatch):
    projects = [
        project("Root", "https://github.com/owner/repo", website_url="https://example.com"),
        project("Path", "https://github.com/owner/repo/tree/main/src"),
        project("Same path", "https://github.com/owner/repo/tree/main/src"),
        project("Website", website_url="https://github.com/website-only/project"),
    ]
    calls = []

    def fetch(path, token, params=None):
        calls.append((path, token, params))
        return [] if params else metadata()

    monkeypatch.setattr(github_metadata, "github_get", fetch)
    github_metadata.add_metadata(projects, "test-token")

    assert calls == [
        ("/repos/owner/repo", "test-token", None),
        ("/repos/owner/repo/commits", "test-token", {"path": "src", "per_page": "1"}),
    ]
    assert projects[0]["activity"] == "active"
    assert projects[1]["activity"] is projects[2]["activity"] is None
    assert projects[1]["stars"] == projects[2]["stars"] == 1234
    assert "stars" not in projects[3]
    assert "activity" not in projects[3]


def test_failures_preserve_fallbacks_and_sorted_warnings(monkeypatch, capsys):
    projects = [
        project("Missing", "https://github.com/z/missing/tree/main/src"),
        project("Path error", "https://github.com/a/repo/tree/main/broken"),
        project("Old path", "https://github.com/a/repo/tree/main/old"),
        project("Archived", "https://github.com/a/archive"),
    ]
    calls = []

    def fetch(path, token, params=None):
        calls.append((path, params))
        if path == "/repos/z/missing":
            raise URLError("unavailable")
        if params and params["path"] == "broken":
            raise ValueError("invalid JSON")
        if params:
            return [{"commit": {"author": {"date": "2000-01-01T00:00:00Z"}}}]
        return metadata(archived=path.endswith("/archive"))

    monkeypatch.setattr(github_metadata, "github_get", fetch)
    github_metadata.add_metadata(projects, "test-token")

    assert ("/repos/z/missing/commits", {"path": "src", "per_page": "1"}) not in calls
    assert "stars" not in projects[0]
    assert "activity" not in projects[0]
    assert projects[1]["stars"] == 1234
    assert projects[1]["activity"] is None
    assert projects[2]["activity"] == "dormant"
    assert projects[3]["activity"] == "archived"
    lines = capsys.readouterr().err.splitlines()
    assert len(lines) == 2
    assert "a/repo/broken: invalid JSON" in lines[0]
    assert "z/missing:" in lines[1]
