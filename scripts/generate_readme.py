#!/usr/bin/env -S uv run --script
"""Generate README.md from projects/ and current GitHub metadata."""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlencode, urlparse
from urllib.request import Request, urlopen

from dotenv import load_dotenv

if __package__:
    from .project_catalog import load_projects
else:
    from project_catalog import load_projects

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = ROOT / "README.template.md"
README_PATH = ROOT / "README.md"
PLACEHOLDER = "<!-- PROJECTS -->"
API_ROOT = "https://api.github.com"
METADATA_WORKERS = 8



def github_get(path: str, token: str | None, params: dict[str, str] | None = None) -> Any:
    url = f"{API_ROOT}{path}"
    if params:
        url = f"{url}?{urlencode(params)}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "awesome-gpui-readme-generator",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(url, headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def activity_status(date: datetime | None, archived: bool = False) -> str:
    if archived:
        return "📦"
    if date is None:
        return "❓"

    days = max(0, (datetime.now(timezone.utc) - date).days)
    if days <= 30:
        return "🟢"
    if days <= 90:
        return "🟡"
    return "⚪"


def compact_stars(value: int | None) -> str:
    if value is None:
        return "—"
    if value < 1_000:
        return str(value)
    if value < 1_000_000:
        number, suffix = value / 1_000, "k"
    else:
        number, suffix = value / 1_000_000, "m"
    precision = 1 if number < 100 else 0
    return f"{number:.{precision}f}".rstrip("0").rstrip(".") + suffix


def star_display(value: int | None) -> str:
    stars = compact_stars(value)
    return f"{stars} 🔥" if value is not None and value >= 1_000 else stars


def escape_cell(value: str) -> str:
    return value.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def github_target(url: str) -> tuple[str, str | None] | None:
    parsed = urlparse(url)
    if parsed.hostname is None or parsed.hostname.lower() not in {"github.com", "www.github.com"}:
        return None

    parts = [unquote(part) for part in parsed.path.split("/") if part]
    if len(parts) < 2:
        return None

    owner, repository_name = parts[0], parts[1].removesuffix(".git")
    if not owner or not repository_name:
        return None

    path = "/".join(parts[4:]) if len(parts) >= 5 and parts[2] == "tree" else None
    return f"{owner}/{repository_name}", path


def render_table(projects: list[dict[str, Any]], results: dict[int, dict[str, Any]]) -> str:
    lines = [
        "| Image | Project | Description | Stars | Status |",
        "| --- | --- | --- | ---: | :---: |",
    ]
    for project in projects:
        result = results[id(project)]
        link = project.get("repo_url") or project["website_url"]
        name = escape_cell(project["name"])
        description = escape_cell(project["description"])
        image = project.get("image")
        image_cell = f'<img src="{escape(image, quote=True)}" alt="" height="64">' if image else ""
        lines.append(
            f"| {image_cell} | [{name}]({link}) | {description} | {result['stars']} | "
            f"{result['status']} |"
        )
    return "\n".join(lines)


def group_projects(
    projects: list[dict[str, Any]],
) -> dict[str, dict[str | None, list[dict[str, Any]]]]:
    catalog: dict[str, dict[str | None, list[dict[str, Any]]]] = {}
    for project in projects:
        category = project["category"]
        subcategory = project.get("subcategory")
        catalog.setdefault(category, {}).setdefault(subcategory, []).append(project)
    return catalog


def render_catalog(
    catalog: dict[str, dict[str | None, list[dict[str, Any]]]],
    results: dict[int, dict[str, Any]],
) -> str:
    sections = [
        "**Key:**\n\n"
        "- 🔥 1,000+ stars\n"
        "- 🟢 active: latest commit within 30 days\n"
        "- 🟡 quiet: latest commit 31–90 days ago\n"
        "- ⚪ dormant: latest commit more than 90 days ago\n"
        "- 📦 archived\n"
        "- ❓ unavailable"
    ]
    for category, subcategories in catalog.items():
        sections.append(f"## {category}")
        if None in subcategories:
            sections.append(render_table(subcategories[None], results))
            continue

        for subcategory, entries in subcategories.items():
            if subcategory is not None:
                sections.extend([f"### {subcategory}", render_table(entries, results)])

    return "\n\n".join(sections)


def collect_metadata(projects: list[dict[str, Any]], token: str | None) -> dict[int, dict[str, Any]]:
    targets = {
        id(project): github_target(project["repo_url"]) if "repo_url" in project else None
        for project in projects
    }
    repositories: dict[str, dict[str, Any] | None] = {}
    errors: set[str] = set()

    with ThreadPoolExecutor(max_workers=METADATA_WORKERS) as executor:
        repository_requests = {
            repository: executor.submit(github_get, f"/repos/{repository}", token)
            for repository in dict.fromkeys(target[0] for target in targets.values() if target)
        }
        for repository, future in repository_requests.items():
            try:
                repositories[repository] = future.result()
            except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
                repositories[repository] = None
                errors.add(f"{repository}: {error}")

        # Only fetch path activity for repositories whose metadata was available.
        # Workers perform requests; all result handling and rendering stays ordered.
        path_requests = {
            (repository, path): executor.submit(
                github_get,
                f"/repos/{repository}/commits",
                token,
                {"path": path, "per_page": "1"},
            )
            for repository, path in dict.fromkeys(
                target for target in targets.values() if target and target[1]
            )
            if repositories[repository] is not None
        }

    results: dict[int, dict[str, Any]] = {}
    for project in projects:
        target = targets[id(project)]
        if target is None:
            results[id(project)] = {
                "metadata": None,
                "stars": "N/A",
                "status": "N/A",
            }
            continue

        repository, path = target
        metadata = repositories.get(repository)
        if metadata is None:
            results[id(project)] = {
                "metadata": None,
                "stars": "—",
                "status": "❓",
            }
            continue

        date = parse_date(metadata.get("pushed_at"))
        if path:
            try:
                commits = path_requests[repository, path].result()
                if commits:
                    commit = commits[0].get("commit", {})
                    date = parse_date(commit.get("committer", {}).get("date")) or parse_date(
                        commit.get("author", {}).get("date")
                    )
                else:
                    date = None
            except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
                date = None
                errors.add(f"{repository}/{path}: {error}")

        results[id(project)] = {
            "metadata": metadata,
            "stars": star_display(metadata.get("stargazers_count")),
            "status": activity_status(date, bool(metadata.get("archived"))),
        }

    for error in sorted(errors):
        print(f"warning: GitHub metadata unavailable for {error}", file=sys.stderr)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if README.md is not current")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    token = os.environ.get("GITHUB_TOKEN")
    try:
        projects = load_projects()
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    if template.count(PLACEHOLDER) != 1:
        raise ValueError(f"{TEMPLATE_PATH.name} must contain exactly one {PLACEHOLDER} marker")

    catalog = group_projects(projects)
    results = collect_metadata(projects, token)
    generated = template.replace(PLACEHOLDER, render_catalog(catalog, results)).rstrip() + "\n"

    if args.check:
        current = README_PATH.read_text(encoding="utf-8") if README_PATH.exists() else ""
        if current != generated:
            print("README.md is out of date; run `uv run scripts/generate_readme.py`.", file=sys.stderr)
            return 1
        print("README.md is current.")
        return 0

    README_PATH.write_text(generated, encoding="utf-8")
    print(f"Generated {README_PATH.relative_to(ROOT)} with {len(projects)} projects.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
