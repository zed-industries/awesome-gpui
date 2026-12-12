"""Fetch GitHub stars and activity for the static catalog."""

import json
import sys
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen

BATCH_SIZE = 100
PUBLISHED_CATALOG = "https://zed-industries.github.io/awesome-gpui/catalog.json"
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


def restore_metadata(projects: list[dict[str, Any]]) -> None:
    """Seed only GitHub fields from Pages. Successful lookups replace them."""
    try:
        with urlopen(PUBLISHED_CATALOG, timeout=10) as response:
            catalog = json.load(response)
        if not isinstance(catalog, dict) or not isinstance(catalog.get("projects"), list):
            raise ValueError("invalid catalog")
    except (OSError, ValueError) as error:
        print(f"warning: previous catalog unavailable: {error}", file=sys.stderr)
        return

    previous = {
        entry["repo_url"]: entry for entry in catalog["projects"]
        if isinstance(entry, dict) and isinstance(entry.get("repo_url"), str)
    }
    for project in projects:
        url = project.get("repo_url", "")
        if url not in previous or not github_target(url):
            continue
        entry = previous[url]
        if type(entry.get("stars")) is int and entry["stars"] >= 0:
            project["stars"] = entry["stars"]
        if isinstance(entry.get("archived"), bool):
            project["archived"] = entry["archived"]
        elif entry.get("activity") == "archived":  # Pre-timestamp catalog
            project["archived"] = True
        for field in ("last_activity_at", "metadata_fetched_at"):
            if isinstance(entry.get(field), str):
                project[field] = entry[field]


def apply_repository(metadata, paths, projects_by_path):
    # A directory with no commits must not inherit activity from the whole repo.
    dates = {}
    if metadata.get("pushedAt") is not None:
        dates[None] = metadata["pushedAt"]
    branch = metadata.get("defaultBranchRef") or {}
    target = branch.get("target") or {}
    for j, path in enumerate(paths):
        history = target.get(f"p{j}")
        if history and history.get("nodes") is not None:
            nodes = history["nodes"]
            dates[path] = nodes[0]["committedDate"] if nodes else None

    fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for path, entries in projects_by_path.items():
        for project in entries:
            project["stars"] = metadata["stargazerCount"]
            project["archived"] = metadata["isArchived"]
            # A failed path lookup retains its previous date and fetch time.
            if path in dates:
                project["last_activity_at"] = dates[path]
                project["metadata_fetched_at"] = fetched_at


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
