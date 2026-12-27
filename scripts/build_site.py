"""Build the static catalog into dist/."""

import argparse
import json
import os
import shutil
import subprocess

from dotenv import load_dotenv
from metadata import refresh_metadata
from metadata.git import populate_added_dates
from metadata.github import GitHubProvider
from validate_projects import ROOT, load_projects_with_paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--github-metadata",
        action="store_true",
        help="Fetch GitHub repository stars and activity",
    )
    parser.add_argument(
        "--catalog-only",
        action="store_true",
        help="Generate catalog.json for the Vite development server",
    )
    args = parser.parse_args()
    try:
        categories, entries = load_projects_with_paths()
    except ValueError as error:
        raise SystemExit(str(error)) from error
    projects = [entry for _, entry in entries]
    catalog = {"categories": categories, "projects": projects}
    populate_added_dates(entries, repo_root=ROOT)
    if args.github_metadata:
        load_dotenv(ROOT / ".env")
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            parser.error(
                "--github-metadata requires GITHUB_TOKEN to avoid GitHub's anonymous rate limit"
            )
        refresh_metadata(projects, github=GitHubProvider(token))
    # Vite serves public/ in development and copies it unchanged into dist/.
    output = ROOT / "site" / "public" / "catalog.json"
    output.write_text(json.dumps(catalog, ensure_ascii=False), encoding="utf-8")
    if args.catalog_only:
        return
    npm = shutil.which("npm")
    if not npm or not (ROOT / "node_modules" / "vite").is_dir():
        parser.error(
            "Install Node.js 22.12+ and run `npm ci` from the repository root first"
        )
    env = os.environ.copy()
    env.pop("GITHUB_TOKEN", None)
    subprocess.run([npm, "run", "bundle"], cwd=ROOT, env=env, check=True)
    print(f"Built dist/ with {len(projects)} projects.")


if __name__ == "__main__":
    main()
