"""Fetch GitHub stars and activity for the static catalog."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any
from urllib.parse import unquote, urlencode, urlparse
from urllib.request import Request, urlopen

METADATA_WORKERS = 8


def github_get(path: str, token: str | None, params: dict[str, str] | None = None) -> Any:
    url = f"https://api.github.com{path}"
    if params:
        url = f"{url}?{urlencode(params)}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "awesome-gpui-catalog",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return json.load(response)


def parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def activity_status(date: datetime | None, archived: bool = False) -> str | None:
    if archived:
        return "archived"
    if date is None:
        return None
    days = (datetime.now(timezone.utc) - date).days
    if days <= 30:
        return "active"
    if days <= 90:
        return "quiet"
    return "dormant"


def github_target(url: str) -> tuple[str, str | None] | None:
    parsed = urlparse(url)
    if parsed.hostname not in {"github.com", "www.github.com"}:
        return None
    parts = [unquote(part) for part in parsed.path.split("/") if part]
    if len(parts) < 2:
        return None
    owner, repository_name = parts[0], parts[1].removesuffix(".git")
    if not owner or not repository_name:
        return None
    path = "/".join(parts[4:]) if len(parts) >= 5 and parts[2] == "tree" else None
    return f"{owner}/{repository_name}", path


def add_metadata(projects: list[dict[str, Any]], token: str | None) -> None:
    """Enrich entries in place, sharing requests across projects in the same repo."""
    targets = [github_target(project.get("repo_url", "")) for project in projects]
    errors = set()
    repositories = {}
    with ThreadPoolExecutor(max_workers=METADATA_WORKERS) as executor:
        requests = {
            repo: executor.submit(github_get, f"/repos/{repo}", token)
            for repo in dict.fromkeys(target[0] for target in targets if target)
        }
        for repo, future in requests.items():
            try:
                repositories[repo] = future.result()
            except (OSError, ValueError) as error:
                errors.add(f"{repo}: {error}")

        # For monorepos, measure activity in the listed directory, not the whole repo.
        paths = {
            (repo, path): executor.submit(
                github_get, f"/repos/{repo}/commits", token, {"path": path, "per_page": "1"}
            )
            for repo, path in dict.fromkeys(target for target in targets if target and target[1])
            if repo in repositories
        }

    for project, target in zip(projects, targets, strict=True):
        if not target or target[0] not in repositories:
            continue
        repo, path = target
        metadata = repositories[repo]
        date = parse_date(metadata.get("pushed_at"))
        if path:
            date = None
            try:
                commits = paths[target].result()
                if commits:
                    commit = commits[0].get("commit", {})
                    date = parse_date(commit.get("committer", {}).get("date")) or parse_date(
                        commit.get("author", {}).get("date")
                    )
            except (OSError, ValueError) as error:
                errors.add(f"{repo}/{path}: {error}")
        project["stars"] = metadata.get("stargazers_count")
        project["activity"] = activity_status(date, bool(metadata.get("archived")))

    for error in sorted(errors):
        print(f"warning: GitHub metadata unavailable for {error}", file=sys.stderr)
