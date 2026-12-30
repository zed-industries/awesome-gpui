import json
import os
import subprocess
from pathlib import Path

from scripts.metadata.git import populate_added_dates


def _git(repo: Path, *args: str, date: str | None = None) -> str:
    env = os.environ.copy()
    env.update(
        {
            "GIT_AUTHOR_NAME": "Test User",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test User",
            "GIT_COMMITTER_EMAIL": "test@example.com",
        }
    )
    if date is not None:
        env["GIT_AUTHOR_DATE"] = date
        env["GIT_COMMITTER_DATE"] = date
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def _init_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init", "-b", "main")
    return path


def _commit(repo: Path, message: str, date: str) -> None:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", message, date=date)


def _write_json(path: Path, data: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


def _load_entries(repo: Path) -> list[tuple[Path, dict]]:
    entries = []
    for path in sorted((repo / "projects").glob("*.json")):
        entries.append((path, json.loads(path.read_text(encoding="utf-8"))))
    return entries


def test_new_file_edits_and_rename_keep_original_utc_date(tmp_path):
    repo = _init_repo(tmp_path / "repo")
    original = _write_json(
        repo / "projects" / "alpha.json",
        {"name": "Alpha", "repo_url": "https://github.com/org/alpha"},
    )
    _commit(repo, "Add alpha", "2026-05-01T12:30:00+02:00")

    _write_json(
        original,
        {"name": "Alpha", "repo_url": "https://github.com/org/alpha-renamed"},
    )
    _commit(repo, "Update alpha URL", "2026-06-01T09:00:00Z")

    renamed = repo / "projects" / "alpha-new.json"
    _git(repo, "mv", "projects/alpha.json", "projects/alpha-new.json")
    _git(repo, "commit", "-m", "Rename alpha", date="2026-07-01T09:00:00Z")

    entries = [(renamed, json.loads(renamed.read_text(encoding="utf-8")))]
    populate_added_dates(entries, repo_root=repo)
    assert entries[0][1]["added_at"] == "2026-05-01T10:30:00Z"


def test_no_ff_merge_uses_merge_date_on_main(tmp_path):
    repo = _init_repo(tmp_path / "repo")
    _write_json(
        repo / "projects" / "seed.json",
        {"name": "Seed", "repo_url": "https://github.com/org/seed"},
    )
    _commit(repo, "Seed", "2026-01-01T00:00:00Z")

    _git(repo, "checkout", "-b", "feature")
    _write_json(
        repo / "projects" / "beta.json",
        {"name": "Beta", "repo_url": "https://github.com/org/beta"},
    )
    _commit(repo, "Add beta on branch", "2026-02-01T00:00:00Z")

    _git(repo, "checkout", "main")
    _git(
        repo,
        "merge",
        "--no-ff",
        "feature",
        "-m",
        "Merge beta",
        date="2026-03-10T15:00:00-05:00",
    )

    entries = _load_entries(repo)
    populate_added_dates(entries, repo_root=repo)
    by_name = {entry["name"]: entry["added_at"] for _, entry in entries}
    assert by_name == {
        "Seed": "2026-01-01T00:00:00Z",
        "Beta": "2026-03-10T20:00:00Z",
    }


def test_bulk_migration_preserves_readme_and_projects_json_dates(tmp_path):
    repo = _init_repo(tmp_path / "repo")
    (repo / "README.md").write_text(
        "- [Legacy](http://WWW.Example.ORG/legacy-app/): Earlier app.\n",
        encoding="utf-8",
    )
    _commit(repo, "Add README", "2025-10-01T08:00:00Z")

    _write_json(
        repo / "projects.json",
        {
            "projects": [
                {
                    "name": "Legacy",
                    "url": "https://example.org/legacy-app",
                },
                {
                    "name": "Migrated",
                    "url": "https://github.com/org/migrated-old",
                    "description": "See [other](https://other.example/app) for context.",
                },
            ]
        },
    )
    _commit(repo, "Add projects.json", "2026-07-10T03:00:00Z")

    # Bulk split commit into projects/*.json using legacy "url" field.
    _write_json(
        repo / "projects" / "legacy.json",
        {"name": "Legacy", "url": "https://example.org/legacy-app"},
    )
    _write_json(
        repo / "projects" / "migrated.json",
        {"name": "Migrated", "url": "https://github.com/org/migrated-old"},
    )
    _commit(repo, "Split catalog", "2026-12-10T16:49:48Z")

    # Subsequent schema upgrade and URL edit.
    _write_json(
        repo / "projects" / "legacy.json",
        {"name": "Legacy", "website_url": "https://example.org/legacy-app"},
    )
    _write_json(
        repo / "projects" / "migrated.json",
        {"name": "Migrated", "repo_url": "https://github.com/org/migrated-new"},
    )
    _commit(repo, "Update schema and URL", "2026-12-12T10:00:00Z")

    # Post-split project whose website appeared only inside another description.
    _write_json(
        repo / "projects" / "other.json",
        {
            "name": "Other",
            "repo_url": "https://github.com/org/other",
            "website_url": "https://other.example/app",
        },
    )
    _commit(repo, "Add other", "2026-12-20T12:00:00Z")

    entries = _load_entries(repo)
    populate_added_dates(entries, repo_root=repo)
    by_name = {entry["name"]: entry["added_at"] for _, entry in entries}
    assert by_name == {
        "Legacy": "2025-10-01T08:00:00Z",
        "Migrated": "2026-07-10T03:00:00Z",
        "Other": "2026-12-20T12:00:00Z",
    }


def test_uncommitted_file_omits_added_at(tmp_path):
    repo = _init_repo(tmp_path / "repo")
    _write_json(
        repo / "projects" / "committed.json",
        {"name": "Committed", "repo_url": "https://github.com/org/committed"},
    )
    _commit(repo, "Add committed", "2026-04-01T00:00:00Z")

    _write_json(
        repo / "projects" / "draft.json",
        {"name": "Draft", "repo_url": "https://github.com/org/draft"},
    )
    entries = _load_entries(repo)
    populate_added_dates(entries, repo_root=repo)
    by_name = {entry["name"]: entry for _, entry in entries}
    assert by_name["Committed"]["added_at"] == "2026-04-01T00:00:00Z"
    assert "added_at" not in by_name["Draft"]


def test_shallow_clone_warns_and_omits_added_at(tmp_path, capsys):
    upstream = _init_repo(tmp_path / "upstream")
    _write_json(
        upstream / "projects" / "first.json",
        {"name": "First", "repo_url": "https://github.com/org/first"},
    )
    _commit(upstream, "First", "2026-01-01T00:00:00Z")
    _write_json(
        upstream / "projects" / "second.json",
        {"name": "Second", "repo_url": "https://github.com/org/second"},
    )
    _commit(upstream, "Second", "2026-02-01T00:00:00Z")

    shallow = tmp_path / "shallow"
    subprocess.run(
        ["git", "clone", "--depth", "1", f"file://{upstream}", str(shallow)],
        capture_output=True,
        text=True,
        check=True,
    )
    entries = _load_entries(shallow)
    populate_added_dates(entries, repo_root=shallow)
    assert all("added_at" not in entry for _, entry in entries)
    assert "shallow git clone" in capsys.readouterr().err


def test_non_git_directory_warns_and_omits_added_at(tmp_path, capsys):
    plain = tmp_path / "plain"
    _write_json(
        plain / "projects" / "one.json",
        {"name": "One", "repo_url": "https://github.com/org/one"},
    )
    entries = _load_entries(plain)
    populate_added_dates(entries, repo_root=plain)
    assert "added_at" not in entries[0][1]
    assert "git history unavailable" in capsys.readouterr().err
