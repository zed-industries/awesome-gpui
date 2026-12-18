import json

import pytest

from scripts.validate_projects import load_catalog


def write_project(directory, slug, *, name=None, category="Libraries", **extra):
    (directory / f"{slug}.json").write_text(
        json.dumps(
            {
                "name": name or slug,
                "description": slug,
                "category": category,
                **extra,
            }
        ),
        encoding="utf-8",
    )


def test_catalog_lists_schema_categories_independently_of_project_order(tmp_path):
    write_project(
        tmp_path,
        "a",
        name="Zulu",
        category="Apps",
        tags=["Data"],
        repo_url="https://github.com/owner/a",
    )
    write_project(
        tmp_path,
        "b",
        name="alpha",
        category="Apps",
        tags=["Gaming"],
        website_url="https://example.com/b",
    )
    write_project(
        tmp_path,
        "c",
        name="beta",
        category="Resources",
        website_url="https://example.com/c",
    )
    write_project(
        tmp_path,
        "d",
        name="Able",
        repo_url="https://github.com/owner/d",
        website_url="https://example.com/d",
    )
    catalog = load_catalog(tmp_path)
    assert catalog["categories"] == ["Apps", "Libraries", "Tooling", "Resources"]
    assert [entry["name"] for entry in catalog["projects"]] == [
        "Zulu",
        "alpha",
        "beta",
        "Able",
    ]


def test_catalog_reports_expected_order_for_present_fields(tmp_path):
    write_project(
        tmp_path, "app", category="Apps", website_url="https://example.com", tags=["AI"]
    )
    expected = r"app\.json: expected field order: name, description, category, tags, website_url$"
    with pytest.raises(ValueError, match=expected):
        load_catalog(tmp_path)


def test_catalog_requires_app_tags(tmp_path):
    write_project(tmp_path, "app", category="Apps", website_url="https://example.com")
    with pytest.raises(ValueError, match="'tags' is a required property"):
        load_catalog(tmp_path)


def test_catalog_preserves_app_tags(tmp_path):
    tags = ["AI", "Developer Tools", "Terminals"]
    write_project(
        tmp_path, "app", category="Apps", tags=tags, website_url="https://example.com"
    )
    assert load_catalog(tmp_path)["projects"][0]["tags"] == tags


@pytest.mark.parametrize(
    ("category", "tags"),
    [
        ("Apps", []),
        ("Apps", ["Unknown"]),
        ("Apps", ["Reading & Writing"]),
        ("Apps", ["Data", "Data"]),
        ("Apps", ["Data", "Gaming", "APIs", "Infrastructure"]),
        ("Libraries", ["Data"]),
    ],
)
def test_catalog_rejects_invalid_tags(tmp_path, category, tags):
    write_project(
        tmp_path,
        "invalid",
        category=category,
        tags=tags,
        website_url="https://example.com",
    )
    with pytest.raises(ValueError, match=r"invalid\.json:"):
        load_catalog(tmp_path)


def test_catalog_reports_invalid_entry_filename(tmp_path):
    write_project(tmp_path, "Bad", website_url="https://example.com")
    with pytest.raises(ValueError, match=r"Bad\.json: expected a lowercase"):
        load_catalog(tmp_path)


def test_catalog_rejects_obsolete_subcategory(tmp_path):
    write_project(
        tmp_path,
        "invalid",
        category="Apps",
        tags=["Data"],
        subcategory="Media",
        website_url="https://example.com",
    )
    with pytest.raises(ValueError, match=r"invalid\.json: .*subcategory"):
        load_catalog(tmp_path)


def test_catalog_requires_at_least_one_link(tmp_path):
    write_project(tmp_path, "missing")
    with pytest.raises(ValueError, match=r"missing\.json: .*not valid under any"):
        load_catalog(tmp_path)


@pytest.mark.parametrize("field", ["repo_url", "website_url"])
def test_catalog_enforces_uri_format(tmp_path, field):
    write_project(tmp_path, "invalid", **{field: "https://example.com/invalid path"})
    with pytest.raises(ValueError, match=r"invalid\.json: .*is not a 'uri'"):
        load_catalog(tmp_path)


@pytest.mark.parametrize(
    "url",
    [
        f"https://raw.githubusercontent.com/owner/repo/{'a' * 40}/preview.webp",
        "https://github.com/user-attachments/assets/99063140-6b80-4a3d-913e-2b14f424cfb7",
    ],
)
def test_catalog_accepts_supported_screenshot(tmp_path, url):
    write_project(
        tmp_path, "preview", website_url="https://example.com", screenshot=url
    )
    assert load_catalog(tmp_path)["projects"][0]["screenshot"] == url


def test_catalog_reports_all_unsupported_images(tmp_path):
    write_project(
        tmp_path,
        "one",
        website_url="https://example.com",
        icon="https://example.com/icon.png",
    )
    write_project(
        tmp_path,
        "two",
        website_url="https://example.org",
        screenshot="https://raw.githubusercontent.com/owner/repo/main/preview.webp",
    )
    with pytest.raises(ValueError, match="full commit") as error:
        load_catalog(tmp_path)
    assert "one.json: $.icon:" in str(error.value)
    assert "two.json: $.screenshot:" in str(error.value)


def test_catalog_rejects_duplicate_urls(tmp_path):
    write_project(tmp_path, "first", repo_url="https://EXAMPLE.com/project")
    write_project(tmp_path, "second", website_url="https://example.com/project/")
    with pytest.raises(
        ValueError, match=r"second\.json: duplicate project URL .*first\.json"
    ):
        load_catalog(tmp_path)
