---
name: awesome-gpui-projects
description: Add or update projects in awesome-gpui, including categories, URLs, images, sorting, schema validation, and generated README checks. Use for any project-list maintenance in this repository, including drafting or opening pull requests for project-list changes.
---

# Awesome GPUI Projects

For each project:

- Provide at least one canonical `https://` link: `repo_url` for source and `website_url` for the homepage or resource page. Use both when available.
- The README links to `repo_url` when present and falls back to `website_url` otherwise.
- The README generator fetches stars and activity from GitHub `repo_url` values. Listings without a GitHub repository show `N/A`; failed GitHub lookups show unknown values.
- Choose a schema-defined `category`.
- Apps must have a schema-defined `subcategory`; other categories must not.
- `icon` and `screenshot` are optional and must be HTTPS URLs. Prefer a stable repository-hosted square logo for `icon` and a still image showing the project in use for `screenshot`.
- Keep descriptions concise and preserve existing style.

Follow the [contribution guide](../../../CONTRIBUTING.md). Validate the catalog and check that metadata changes in the README preview are expected. If GitHub redirects a project URL, use the canonical URL. Never commit `.env` or generated Python bytecode.

## Opening a PR

Use the [PR template](../../../.github/pull_request_template.md) for the title and body, including when opening a PR with `gh`. Check the box only after following the guide. The optional PR screenshot or demo is separate from the `screenshot` field in the project's JSON file.
