"""Build the static catalog into dist/."""

import argparse
import hashlib
import json
import os
import shutil

from dotenv import load_dotenv

from fetch_github_metadata import add_metadata, restore_metadata
from validate_projects import ROOT, load_catalog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--github-metadata", action="store_true",
                        help="Fetch GitHub repository stars and activity")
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
    for filename in ("github.svg", "gitlab.svg", "tangled.svg", "star.svg", "og.png", "THIRD-PARTY-NOTICES.md"):
        shutil.copyfile(source / filename, output / filename)
    (output / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False), encoding="utf-8")
    print(f"Built dist/ with {len(projects)} projects.")


if __name__ == "__main__":
    main()
