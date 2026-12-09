---
name: awesome-gpui-projects
description: Add or update projects in awesome-gpui, including categories, URLs, images, sorting, schema validation, and generated README checks. Use for any project-list maintenance in this repository, including drafting or opening pull requests for project-list changes.
---

# Awesome GPUI Projects

For each project:

- Use its canonical `https://` URL.
- The README generator fetches stars and activity for GitHub repositories. Non-GitHub links show `N/A`; failed GitHub lookups show unknown values.
- Choose a schema-defined `category`.
- Apps must have a schema-defined `subcategory`; other categories must not.
- `image` is optional and must be an HTTPS URL. Prefer a stable repository-hosted square icon over a screenshot or badge.
- Keep descriptions concise and preserve existing style.

Follow the [contribution guide](../../../CONTRIBUTING.md). Check that the sorter didn’t change any project values and that metadata changes in the README preview are expected. If GitHub redirects a project URL, use the canonical URL. Never commit `.env` or generated Python bytecode.

## Opening a PR

Use the [PR template](../../../.github/pull_request_template.md) for the title and body, including when opening a PR with `gh`. Check the box only after following the guide. The optional PR screenshot or demo is separate from the `image` field in `projects.json`.
