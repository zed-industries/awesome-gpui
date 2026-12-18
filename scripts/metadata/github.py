"""Fetch GitHub stars and activity for the static catalog."""

import json
import sys
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from . import GitHubUrl, Metadata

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
        fields.append(f"""
            r{i}: repository(owner: $owner{i}, name: $name{i}) {{
                stargazerCount
                isArchived
                defaultBranchRef {{ target {{ ... on Commit {{
                    committedDate
                    {" ".join(histories)}
                }} }} }}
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


def repository_metadata(
    metadata: dict[str, Any],
    paths: list[str],
    urls_by_path: dict[str | None, list[str]],
) -> dict[str, Metadata]:
    # A directory with no commits must not inherit activity from the whole repo.
    dates: dict[str | None, str | None] = {}
    branch = metadata.get("defaultBranchRef") or {}
    target = branch.get("target") or {}
    if "committedDate" in target:
        dates[None] = target["committedDate"]
    for j, directory in enumerate(paths):
        history = target.get(f"p{j}")
        if history and history.get("nodes") is not None:
            nodes = history["nodes"]
            dates[directory] = nodes[0]["committedDate"] if nodes else None

    results = {}
    for path, urls in urls_by_path.items():
        fields: Metadata = {
            "stars": metadata["stargazerCount"],
            "archived": metadata["isArchived"],
        }
        if path in dates:
            fields["last_commit_at"] = dates[path]
        for url in urls:
            results[url] = fields
    return results


def error_target(batch: Batch, path: list, fallback: str) -> str:
    """Translate a GraphQL error path back to the catalog repository or directory."""
    for i, (repo, paths) in enumerate(batch):
        if path[:1] == [f"r{i}"]:
            for j, directory in enumerate(paths):
                if f"p{j}" in path:
                    return f"{repo}/{directory}"
            return repo
    return fallback


class GitHubProvider:
    def __init__(self, token: str):
        self.token = token

    def fetch(self, urls: list[GitHubUrl]) -> dict[str, Metadata]:
        """Share one repository query across all its directory URLs."""
        grouped: dict[str, dict[str | None, list[str]]] = {}
        for url in urls:
            grouped.setdefault(url.repo, {}).setdefault(url.path, []).append(
                url.original
            )

        repositories = [
            (repo, [p for p in paths if p]) for repo, paths in grouped.items()
        ]
        results: dict[str, Metadata] = {}
        errors = set()
        for start in range(0, len(repositories), BATCH_SIZE):
            batch = repositories[start : start + BATCH_SIZE]
            label = f"batch {start // BATCH_SIZE + 1}"
            try:
                response = fetch_batch(batch, self.token)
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
                    results.update(repository_metadata(metadata, paths, grouped[repo]))
                elif not failures:
                    errors.add(f"{repo}: no data returned")

            limit = data.get("rateLimit")
            if limit:
                print(
                    f"GitHub GraphQL {label}: cost {limit['cost']}, {limit['remaining']} remaining"
                )
            rate_limited = any(e.get("type") == "RATE_LIMITED" for e in failures)
            if rate_limited or (limit and limit["remaining"] == 0):
                if start + len(batch) < len(repositories):
                    errors.add("remaining repositories: rate limit exhausted")
                break

        for message in sorted(errors):
            print(
                f"warning: GitHub metadata unavailable for {message}", file=sys.stderr
            )
        return results
