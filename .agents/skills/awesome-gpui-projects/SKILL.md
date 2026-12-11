---
name: awesome-gpui-projects
description: Add or update projects in awesome-gpui, including categories, URLs, images, schema validation, and website previews. Use for any project-list maintenance in this repository, including drafting or opening pull requests for project-list changes.
---

# Awesome GPUI Projects

For each project:

- Provide at least one canonical `https://` link: `repo_url` for source and `website_url` for the homepage or resource page. Use both when available.
- The catalog links project names to `repo_url` when present and falls back to `website_url` otherwise.
- Pages fetches stars and activity from GitHub `repo_url` values. The default local build skips this step. Missing metadata is not displayed.
- Choose a schema-defined `category`.
- Apps must have a schema-defined `subcategory`; other categories must not.
- `icon` and `screenshot` are optional and must be HTTPS URLs. Prefer a stable repository-hosted square logo for `icon` and a still image showing the project in use for `screenshot`.
- Keep descriptions concise and preserve existing style.

Follow the [contribution guide](../../../CONTRIBUTING.md). Run `uv run scripts/project_catalog.py` and `uv run scripts/build_catalog.py`. Check the project card in the local preview with Category set to All. If GitHub redirects a project URL, use the canonical URL. Never commit `.env`, `dist/`, or generated Python bytecode.

## Opening a PR

Use the [PR template](../../../.github/pull_request_template.md) for the title and body, including when opening a PR with `gh`. Check the box only after following the guide. The optional PR screenshot or demo is separate from the `screenshot` field in the project's JSON file.
