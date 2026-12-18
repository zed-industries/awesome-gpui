"""Build the static catalog into dist/."""

import argparse
import json
import os
import shutil
import subprocess

from dotenv import load_dotenv

from fetch_github_metadata import add_metadata, restore_metadata
from validate_projects import ROOT, load_catalog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--github-metadata", action="store_true",
                        help="Fetch GitHub repository stars and activity")
    parser.add_argument("--catalog-only", action="store_true",
                        help="Generate catalog.json for the Vite development server")
    args = parser.parse_args()
    try:
        catalog = load_catalog()
    except ValueError as error:
        raise SystemExit(str(error)) from error
    projects = catalog["projects"]
    if args.github_metadata:
        load_dotenv(ROOT / ".env")
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            parser.error("--github-metadata requires GITHUB_TOKEN to avoid GitHub's anonymous rate limit")
        restore_metadata(projects)
        add_metadata(projects, token)
    # Vite serves public/ in development and copies it unchanged into dist/.
    output = ROOT / "site" / "public" / "catalog.json"
    output.write_text(json.dumps(catalog, ensure_ascii=False), encoding="utf-8")
    if args.catalog_only:
        return
    npm = shutil.which("npm")
    if not npm or not (ROOT / "node_modules" / "vite").is_dir():
        parser.error("Install Node.js 22.12+ and run `npm ci` from the repository root first")
    env = os.environ.copy()
    env.pop("GITHUB_TOKEN", None)
    subprocess.run([npm, "run", "bundle"], cwd=ROOT, env=env, check=True)
    print(f"Built dist/ with {len(projects)} projects.")


if __name__ == "__main__":
    main()
