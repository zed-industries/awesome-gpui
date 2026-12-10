import json

import pytest

from scripts.project_catalog import load_projects


def write_project(directory, slug, *, name=None, category="Libraries", url=None, **extra):
    (directory / f"{slug}.json").write_text(
        json.dumps({
            "name": name or slug,
            "category": category,
            "url": url or f"https://example.com/{slug}",
            "description": slug,
            **extra,
        }),
        encoding="utf-8",
    )


def test_catalog_sort_uses_schema_order_and_project_name(tmp_path):
    write_project(tmp_path, "a", name="Zulu", category="Apps", subcategory="Developer Tools")
    write_project(tmp_path, "b", name="alpha", category="Apps", subcategory="Productivity")
    write_project(tmp_path, "c", name="beta", category="Apps", subcategory="Developer Tools")
    write_project(tmp_path, "d", name="Able")
    assert [entry["name"] for entry in load_projects(tmp_path)] == ["beta", "Zulu", "alpha", "Able"]


def test_catalog_reports_invalid_entry_filename(tmp_path):
    write_project(tmp_path, "invalid", category="Apps")
    with pytest.raises(ValueError, match=r"invalid\.json: .*subcategory"):
        load_projects(tmp_path)


def test_catalog_enforces_uri_format(tmp_path):
    write_project(tmp_path, "invalid", url="https://example.com/invalid path")
    with pytest.raises(ValueError, match=r"invalid\.json: .*is not a 'uri'"):
        load_projects(tmp_path)


def test_catalog_rejects_duplicate_urls(tmp_path):
    write_project(tmp_path, "first", url="https://EXAMPLE.com/project")
    write_project(tmp_path, "second", url="https://example.com/project/")
    with pytest.raises(ValueError, match=r"second\.json: duplicate project URL .*first\.json"):
        load_projects(tmp_path)
