"""Fetch GitHub stars and activity for the static catalog."""

import json
import sys
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen

BATCH_SIZE = 100
Batch = list[tuple[str, list[str]]]


def metadata_query(batch: Batch) -> dict[str, Any]:
    """Only generated aliases enter the query; catalog values are variables."""
    variables = {}
    fields = []
    for i, (repo, paths) in enumerate(batch):
        variables[f"owner{i}"], variables[f"name{i}"] = repo.split("/", 1)
        histories = []
        for j, path in enumerate(paths):
            variables[f"path{i}_{j}"] = path
            histories.append(
                f"p{j}: history(first: 1, path: $path{i}_{j}) {{ nodes {{ committedDate }} }}"
            )
        branch = ""
        if histories:
            branch = "defaultBranchRef { target { ... on Commit { " + " ".join(histories) + " } } }"
        fields.append(f"""
            r{i}: repository(owner: $owner{i}, name: $name{i}) {{
                stargazerCount
                pushedAt
                isArchived
                {branch}
            }}""")
    arguments = ", ".join(f"${key}: String!" for key in variables)
    query = f"query({arguments}) {{ rateLimit {{ cost remaining }} {''.join(fields)} }}"
    return {"query": query, "variables": variables}


def fetch_batch(batch: Batch, token: str) -> dict[str, Any]:
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
        "User-Agent": "awesome-gpui-catalog",
    }
    body = json.dumps(metadata_query(batch)).encode()
    request = Request("https://api.github.com/graphql", data=body, headers=headers)
    with urlopen(request, timeout=30) as response:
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


def apply_repository(metadata, paths, projects_by_path):
    # A directory with no commits must not inherit activity from the whole repo.
    dates = {None: metadata.get("pushedAt")}
    branch = metadata.get("defaultBranchRef") or {}
    target = branch.get("target") or {}
    for j, path in enumerate(paths):
        history = target.get(f"p{j}") or {}
        nodes = history.get("nodes") or []
        dates[path] = nodes[0]["committedDate"] if nodes else None

    for path, entries in projects_by_path.items():
        activity = activity_status(parse_date(dates[path]), metadata["isArchived"])
        for project in entries:
            project["stars"] = metadata["stargazerCount"]
            project["activity"] = activity


def error_target(batch: Batch, path: list, fallback: str) -> str:
    """Translate a GraphQL error path back to the catalog repository or directory."""
    for i, (repo, paths) in enumerate(batch):
        if path[:1] == [f"r{i}"]:
            for j, directory in enumerate(paths):
                if f"p{j}" in path:
                    return f"{repo}/{directory}"
            return repo
    return fallback


def add_metadata(projects: list[dict[str, Any]], token: str) -> None:
    """Enrich entries in place, sharing requests across projects in the same repo."""
    grouped = {}
    for project in projects:
        target = github_target(project.get("repo_url", ""))
        if target:
            repo, path = target
            grouped.setdefault(repo, {}).setdefault(path, []).append(project)

    repositories = [(repo, [p for p in entries if p]) for repo, entries in grouped.items()]
    errors = set()
    for start in range(0, len(repositories), BATCH_SIZE):
        batch = repositories[start:start + BATCH_SIZE]
        label = f"batch {start // BATCH_SIZE + 1}"
        try:
            response = fetch_batch(batch, token)
        except (OSError, ValueError) as error:
            errors.add(f"{label}: {error}")
            if isinstance(error, HTTPError) and error.code in (401, 403, 429):
                break
            continue

        # GraphQL can return usable data alongside errors for individual fields.
        data = response.get("data") or {}
        failures = response.get("errors") or []
        for failure in failures:
            source = error_target(batch, failure.get("path") or [], label)
            errors.add(f"{source}: {failure['message']}")
        for i, (repo, paths) in enumerate(batch):
            metadata = data.get(f"r{i}")
            if metadata:
                apply_repository(metadata, paths, grouped[repo])
            elif not failures:
                errors.add(f"{repo}: no data returned")

        limit = data.get("rateLimit")
        if limit:
            print(f"GitHub GraphQL {label}: cost {limit['cost']}, {limit['remaining']} remaining")
        rate_limited = any(e.get("type") == "RATE_LIMITED" for e in failures)
        if rate_limited or (limit and limit["remaining"] == 0):
            if start + len(batch) < len(repositories):
                errors.add("remaining repositories: rate limit exhausted")
            break

    for error in sorted(errors):
        print(f"warning: GitHub metadata unavailable for {error}", file=sys.stderr)
