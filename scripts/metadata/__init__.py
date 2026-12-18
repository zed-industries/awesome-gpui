"""Refresh repository metadata without replacing project data from the catalog sources."""

import json
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, NamedTuple, NewType, Protocol, TypedDict, TypeVar
from urllib.parse import unquote, urlparse
from urllib.request import urlopen

PUBLISHED_CATALOG = "https://zed-industries.github.io/awesome-gpui/catalog.json"


class Metadata(TypedDict, total=False):
    stars: int
    archived: bool
    last_commit_at: str | None


class RepositoryUrl(NamedTuple):
    original: str
    repo: str
    path: str | None


GitHubUrl = NewType("GitHubUrl", RepositoryUrl)
Url = TypeVar("Url", bound=RepositoryUrl)
Project = dict[str, Any]


class MetadataProvider(Protocol[Url]):
    def fetch(self, urls: list[Url]) -> dict[str, Metadata]:
        """Return fresh fields keyed by original URL. Omit failed lookups.

        An explicit last_commit_at of None means a successful lookup found no commits.
        """
        ...


@dataclass
class RepositoryBuckets:
    github: list[GitHubUrl] = field(default_factory=list)
    projects_by_url: dict[str, Project] = field(default_factory=dict)


def bucket_repositories(projects: Iterable[Project]) -> RepositoryBuckets:
    """Route and parse each repository URL once, retaining its exact fallback key."""
    buckets = RepositoryBuckets()
    for project in projects:
        url = project.get("repo_url")
        if not url:
            continue
        parsed = urlparse(url)
        if parsed.hostname not in {"github.com", "www.github.com"}:
            continue
        parts = [unquote(part) for part in parsed.path.split("/") if part]
        if len(parts) < 2:
            continue
        owner, name = parts[0], parts[1].removesuffix(".git")
        if not owner or not name:
            continue
        path = "/".join(parts[4:]) if len(parts) >= 5 and parts[2] == "tree" else None
        buckets.github.append(GitHubUrl(RepositoryUrl(url, f"{owner}/{name}", path)))
        buckets.projects_by_url[url] = project
    return buckets


def download_previous_metadata() -> dict[str, Metadata]:
    try:
        with urlopen(PUBLISHED_CATALOG, timeout=10) as response:
            catalog = json.load(response)
        entries = catalog.get("projects") if isinstance(catalog, dict) else None
        if not isinstance(entries, list):
            raise TypeError("invalid catalog")
    except (OSError, ValueError, TypeError) as error:
        print(f"warning: previous catalog unavailable: {error}", file=sys.stderr)
        return {}

    previous = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("repo_url"), str):
            continue
        metadata: Metadata = {}
        if type(entry.get("stars")) is int and entry["stars"] >= 0:
            metadata["stars"] = entry["stars"]
        if isinstance(entry.get("archived"), bool):
            metadata["archived"] = entry["archived"]
        if isinstance(entry.get("last_commit_at"), str):
            metadata["last_commit_at"] = entry["last_commit_at"]
        previous[entry["repo_url"]] = metadata
    return previous


def refresh_bucket(
    provider: MetadataProvider[Url],
    urls: list[Url],
    projects_by_url: dict[str, Project],
    previous: dict[str, Metadata],
) -> None:
    if not urls:
        return
    fresh = provider.fetch(urls)
    for url in urls:
        project = projects_by_url[url.original]
        project.update(previous.get(url.original, {}))
        project.update(fresh.get(url.original, {}))


def refresh_metadata(
    projects: Iterable[Project], *, github: MetadataProvider[GitHubUrl]
) -> None:
    buckets = bucket_repositories(projects)
    previous = download_previous_metadata()
    refresh_bucket(github, buckets.github, buckets.projects_by_url, previous)
