import json
from io import BytesIO
from urllib.error import URLError

from scripts import metadata


class FakeProvider:
    def __init__(self, results):
        self.results = results
        self.calls = []

    def fetch(self, urls: list[metadata.GitHubUrl]) -> dict[str, metadata.Metadata]:
        self.calls.append([url.original for url in urls])
        return self.results


def test_bucket_repositories_parses_only_supported_repositories():
    root = "https://github.com/owner/repo.git"
    directory = "https://www.github.com/owner/repo/tree/main/a%20b/src"
    projects = [
        {"repo_url": root},
        {"repo_url": "https://github.com/owner"},
        {"repo_url": "https://github.com/owner/.git"},
        {"repo_url": "https://github.com.example/owner/repo"},
        {"website_url": root},
        {"repo_url": directory},
    ]
    buckets = metadata.bucket_repositories(iter(projects))
    assert buckets.github == [
        metadata.RepositoryUrl(root, "owner/repo", None),
        metadata.RepositoryUrl(directory, "owner/repo", "a b/src"),
    ]
    assert buckets.projects_by_url == {root: projects[0], directory: projects[-1]}


def test_empty_bucket_skips_provider(monkeypatch):
    monkeypatch.setattr(metadata, "download_previous_metadata", dict)
    provider = FakeProvider({})
    metadata.refresh_metadata(
        [{"repo_url": "https://other.example/owner/repo"}], github=provider
    )
    assert not provider.calls


def test_one_download_and_field_level_fallback(monkeypatch):
    root = "https://github.com/owner/repo"
    empty = root + "/tree/main/empty"
    new = root + "/tree/main/new"
    missing = "https://github.com/owner/missing"
    unsupported = "https://other.example/owner/repo"
    projects = [{"repo_url": url} for url in (root, empty, new, missing, unsupported)]
    projects.append({"website_url": root})
    old = {"stars": 42, "archived": True, "last_commit_at": "2025-01-01T00:00:00Z"}
    previous = [
        dict(old, repo_url=url, name="Old name")
        for url in (root, empty, missing, unsupported)
    ]
    downloads = []

    def download(url, timeout):
        downloads.append(url)
        return BytesIO(json.dumps({"projects": previous}).encode())

    monkeypatch.setattr(metadata, "urlopen", download)
    provider = FakeProvider(
        {
            root: {"stars": 0, "archived": False},
            empty: {"last_commit_at": None},
        }
    )
    metadata.refresh_metadata(iter(projects), github=provider)

    assert downloads == [metadata.PUBLISHED_CATALOG]
    assert provider.calls == [[root, empty, new, missing]]
    assert projects == [
        dict(old, repo_url=root, stars=0, archived=False),
        dict(old, repo_url=empty, last_commit_at=None),
        {"repo_url": new},
        dict(old, repo_url=missing),
        {"repo_url": unsupported},
        {"website_url": root},
    ]


def test_unavailable_catalog_does_not_block_refresh(monkeypatch, capsys):
    def offline(url, timeout):
        raise URLError("offline")

    monkeypatch.setattr(metadata, "urlopen", offline)
    url = "https://github.com/owner/repo"
    projects = [{"repo_url": url}]
    provider = FakeProvider({url: {"stars": 1234}})
    metadata.refresh_metadata(projects, github=provider)
    assert "previous catalog unavailable" in capsys.readouterr().err
    assert projects == [{"repo_url": url, "stars": 1234}]
