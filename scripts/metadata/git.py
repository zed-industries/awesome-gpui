"""Derive catalog addition timestamps from git history."""

import json
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlsplit

from . import Project

JSON_URL_RE = re.compile(r'"(?:url|repo_url|website_url)"\s*:\s*"(https?://[^"]+)"')
MD_LINK_RE = re.compile(r"^\s*[-*]\s+\[[^\]]+\]\((https?://[^)\s]+)\)")
TRAILING_PUNCT = ")]\"',.;:>!?"
LEGACY_URL_FIELDS = ("repo_url", "website_url", "url")


class _FileOrigin(NamedTuple):
    first_date: str
    first_sha: str
    original_path: str


def _format_utc_iso(value: str) -> str:
    return datetime.fromisoformat(value).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _normalize_url(url: str) -> str | None:
    parts = urlsplit(url.strip())
    if parts.scheme.lower() not in {"http", "https"} or not parts.netloc:
        return None
    host = parts.netloc.lower()
    host = host.removeprefix("www.")
    path = parts.path.rstrip("/")
    if path.endswith(".git"):
        path = path[:-4].rstrip("/")
    return f"{host}{path}" + (f"?{parts.query}" if parts.query else "")


def _run_git(repo_root: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(repo_root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return completed.stdout


def _has_full_history(repo_root: Path) -> bool:
    try:
        inside = _run_git(repo_root, "rev-parse", "--is-inside-work-tree").strip()
        if inside != "true":
            print(
                "warning: git history unavailable; omitting added_at dates",
                file=sys.stderr,
            )
            return False
        shallow = _run_git(repo_root, "rev-parse", "--is-shallow-repository").strip()
        if shallow == "true":
            print(
                "warning: shallow git clone; omitting added_at dates (fetch full history to compute them)",
                file=sys.stderr,
            )
            return False
    except (OSError, subprocess.CalledProcessError) as error:
        print(
            f"warning: git history unavailable ({error}); omitting added_at dates",
            file=sys.stderr,
        )
        return False
    return True


def _scan_project_files(
    repo_root: Path,
) -> tuple[dict[str, _FileOrigin], Counter[str]]:
    output = _run_git(
        repo_root,
        "log",
        "--first-parent",
        "-m",
        "--reverse",
        "-M",
        "--name-status",
        "--format=COMMIT %cI %H",
        "--",
        "projects",
    )
    origins: dict[str, _FileOrigin] = {}
    added_per_commit: Counter[str] = Counter()
    current_date: str | None = None
    current_sha: str | None = None

    for line in output.splitlines():
        if line.startswith("COMMIT "):
            _, raw_date, current_sha = line.split(" ", 2)
            current_date = _format_utc_iso(raw_date)
            continue
        if not line or not current_date or not current_sha:
            continue
        parts = line.split("\t")
        status = parts[0]
        if status == "A" and len(parts) >= 2:
            path = parts[1]
            added_per_commit[current_sha] += 1
            origins.setdefault(path, _FileOrigin(current_date, current_sha, path))
        elif status.startswith("R") and len(parts) >= 3:
            old_path, new_path = parts[1], parts[2]
            if old_path in origins:
                origins[new_path] = origins.pop(old_path)
            else:
                origins.setdefault(
                    new_path, _FileOrigin(current_date, current_sha, new_path)
                )
        elif status == "D" and len(parts) >= 2:
            origins.pop(parts[1], None)

    return origins, added_per_commit


def _scan_legacy_urls(repo_root: Path) -> dict[str, str]:
    output = _run_git(
        repo_root,
        "log",
        "--first-parent",
        "-m",
        "--reverse",
        "--unified=0",
        "--format=COMMIT %cI",
        "-p",
        "--",
        "README.md",
        "projects.json",
    )
    first_seen: dict[str, str] = {}
    current_date: str | None = None
    current_file: str | None = None

    for line in output.splitlines():
        if line.startswith("COMMIT "):
            _, raw_date = line.split(" ", 1)
            current_date = _format_utc_iso(raw_date)
        elif line.startswith("diff --git "):
            current_file = line.rsplit(" b/", 1)[-1]
        elif (
            line.startswith("+")
            and not line.startswith("+++ ")
            and current_date
            and current_file
        ):
            text = line[1:]
            if current_file == "projects.json":
                raw_urls = JSON_URL_RE.findall(text)
            elif current_file == "README.md":
                match = MD_LINK_RE.match(text)
                raw_urls = [match.group(1)] if match else []
            else:
                raw_urls = []
            for raw_url in raw_urls:
                normalized = _normalize_url(raw_url.rstrip(TRAILING_PUNCT))
                if normalized and normalized not in first_seen:
                    first_seen[normalized] = current_date

    return first_seen


def _read_origin_urls(repo_root: Path, origin: _FileOrigin) -> list[str]:
    try:
        blob = json.loads(
            _run_git(repo_root, "show", f"{origin.first_sha}:{origin.original_path}")
        )
    except (OSError, subprocess.CalledProcessError, ValueError):
        return []
    if not isinstance(blob, dict):
        return []
    urls: list[str] = []
    for field in LEGACY_URL_FIELDS:
        value = blob.get(field)
        if isinstance(value, str):
            normalized = _normalize_url(value)
            if normalized:
                urls.append(normalized)
    return urls


def populate_added_dates(
    entries: Iterable[tuple[Path, Project]], repo_root: Path
) -> None:
    """Attach UTC ISO-8601 added_at timestamps from full git history when available."""
    if not _has_full_history(repo_root):
        return
    try:
        origins, added_per_commit = _scan_project_files(repo_root)
        url_first_seen = _scan_legacy_urls(repo_root)
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        print(
            f"warning: failed to read git history ({error}); omitting added_at dates",
            file=sys.stderr,
        )
        return

    resolved_root = repo_root.resolve()
    for path, project in entries:
        try:
            rel_path = path.resolve().relative_to(resolved_root).as_posix()
        except ValueError:
            continue

        origin = origins.get(rel_path)
        candidates: list[str] = [origin.first_date] if origin else []
        matched_urls: list[str] = []
        for field in ("repo_url", "website_url"):
            value = project.get(field)
            if isinstance(value, str):
                normalized = _normalize_url(value)
                if normalized and normalized in url_first_seen:
                    matched_urls.append(normalized)

        if origin and added_per_commit[origin.first_sha] > 1 and not matched_urls:
            for normalized in _read_origin_urls(repo_root, origin):
                if normalized in url_first_seen:
                    matched_urls.append(normalized)

        candidates.extend(url_first_seen[url] for url in matched_urls)
        if candidates:
            project["added_at"] = min(candidates)
