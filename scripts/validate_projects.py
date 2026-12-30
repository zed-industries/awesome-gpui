"""Validate projects and load the catalog with its schema-defined categories."""

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker

if __package__:
    from .validate_images import image_errors
else:
    from validate_images import image_errors

ROOT = Path(__file__).resolve().parent.parent


def url_key(url):
    parts = urlsplit(url)
    return parts._replace(netloc=parts.netloc.lower(), path=parts.path.rstrip("/"))


def load_projects_with_paths(directory=ROOT / "projects"):
    schema = json.loads((ROOT / "projects.schema.json").read_text(encoding="utf-8"))
    properties = schema["$defs"]["project"]["properties"]
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    paths = sorted(directory.glob("*.json"))
    if not paths:
        raise ValueError(f"No project JSON files found in {directory}")

    entries = []
    invalid_images = []
    urls = {}
    for path in paths:
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", path.stem):
            raise ValueError(f"{path}: expected a lowercase, hyphen-separated filename")
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            raise ValueError(f"{path}: {error}") from error
        for error in validator.iter_errors(entry):
            raise ValueError(f"{path}: {error.json_path}: {error.message}")

        tags = entry.get("tags", [])
        expected = sorted(tags, key=str.casefold)
        if tags != expected:
            raise ValueError(
                f"{path}: $.tags: expected alphabetical order: {json.dumps(expected)}"
            )

        for field in ("repo_url", "website_url"):
            if field not in entry:
                continue
            url = entry[field]
            key = url_key(url)
            if key in urls:
                raise ValueError(
                    f"{path}: duplicate project URL {url} (also in {urls[key]})"
                )
            urls[key] = path

        fields = [field for field in properties if field in entry]
        if list(entry) != fields:
            raise ValueError(f"{path}: expected field order: {', '.join(fields)}")

        invalid_images.extend(image_errors(path, entry))
        entries.append((path, entry))

    if invalid_images:
        raise ValueError(
            "Use raw image URLs pinned to full commit IDs or direct GitHub attachment URLs "
            "(see CONTRIBUTING.md):\n" + "\n".join(invalid_images)
        )
    categories = properties["category"]["enum"]
    return categories, entries


def load_catalog(directory=ROOT / "projects"):
    categories, entries = load_projects_with_paths(directory)
    return {"categories": categories, "projects": [entry for _, entry in entries]}


if __name__ == "__main__":
    try:
        print(f"Validated {len(load_catalog()['projects'])} projects.")
    except ValueError as error:
        raise SystemExit(str(error))
