"""Build the static catalog prototype into dist/."""

import argparse
import hashlib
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
    # Keep cached CSS and JavaScript in sync with the HTML across deployments.
    html = (source / "index.html").read_text(encoding="utf-8")
    for filename in ("catalog.css", "catalog.js"):
        contents = (source / filename).read_bytes()
        version = hashlib.sha256(contents).hexdigest()[:12]
        html = html.replace(f'"./{filename}"', f'"./{filename}?v={version}"')
        (output / filename).write_bytes(contents)
    (output / "index.html").write_text(html, encoding="utf-8")
    for filename in ("github.svg", "gitlab.svg", "star.svg", "THIRD-PARTY-NOTICES.md"):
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
