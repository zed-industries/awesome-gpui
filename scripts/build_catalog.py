"""Build the static catalog prototype into dist/."""

import argparse
import json
import os
import shutil

from dotenv import load_dotenv

from generate_readme import collect_metadata
from project_catalog import ROOT, load_projects


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--github-metadata", "--github-stars", action="store_true",
                        help="Fetch GitHub repository stars and activity")
    args = parser.parse_args()
    projects = load_projects()
    metadata = {}
    if args.github_metadata:
        load_dotenv(ROOT / ".env")
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            parser.error("--github-metadata requires GITHUB_TOKEN to avoid GitHub's anonymous rate limit")
        metadata = collect_metadata(projects, token)
    source = ROOT / "site"
    output = ROOT / "dist"
    output.mkdir(exist_ok=True)
    for filename in (
        "index.html", "catalog.css", "catalog.js", "github.svg", "gitlab.svg", "star.svg",
        "THIRD-PARTY-NOTICES.md",
    ):
        shutil.copyfile(source / filename, output / filename)
    for project in projects:
        result = metadata.get(id(project), {})
        repository = result.get("metadata") or {}
        project["stars"] = repository.get("stargazers_count")
        project["activity"] = {"🟢": "active", "🟡": "quiet", "⚪": "dormant", "📦": "archived"}.get(result.get("status"))
    (output / "catalog.json").write_text(json.dumps(projects, ensure_ascii=False), encoding="utf-8")
    print(f"Built dist/ with {len(projects)} projects.")


if __name__ == "__main__":
    main()
