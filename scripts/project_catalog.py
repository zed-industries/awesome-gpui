"""Validate and load the project catalog in schema category order."""

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parent.parent


def url_key(url):
    parts = urlsplit(url)
    return parts._replace(netloc=parts.netloc.lower(), path=parts.path.rstrip("/"))


def load_projects(directory=ROOT / "projects"):
    schema = json.loads((ROOT / "projects.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    paths = sorted(directory.glob("*.json"))
    if not paths:
        raise ValueError(f"No project JSON files found in {directory}")

    projects = []
    urls = {}
    for path in paths:
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", path.stem):
            raise ValueError(f"{path}: expected a lowercase, hyphen-separated filename")
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            raise ValueError(f"{path}: {error}") from error
        error = next(validator.iter_errors(entry), None)
        if error is not None:
            raise ValueError(f"{path}: {error.json_path}: {error.message}")

        for field in ("repo_url", "website_url"):
            if field not in entry:
                continue
            url = entry[field]
            key = url_key(url)
            if key in urls:
                raise ValueError(f"{path}: duplicate project URL {url} (also in {urls[key]})")
            urls[key] = path
        projects.append(entry)

    properties = schema["$defs"]["project"]["properties"]
    categories = properties["category"]["enum"]
    subcategories = properties["subcategory"]["enum"]
    return sorted(
        projects,
        key=lambda entry: (
            categories.index(entry["category"]),
            subcategories.index(entry["subcategory"]) if "subcategory" in entry else len(subcategories),
            entry["name"].casefold(),
            entry["name"],
        ),
    )


if __name__ == "__main__":
    try:
        print(f"Validated {len(load_projects())} projects.")
    except ValueError as error:
        raise SystemExit(str(error))
