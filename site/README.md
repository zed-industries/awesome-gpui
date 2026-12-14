# Catalog website

From the repository root:

```sh
uv run scripts/build_site.py
uv run python -m http.server --bind 127.0.0.1 --directory dist 8000
```

Open http://localhost:8000. Build again after changing project data or site files.
`dist/` is disposable and not checked in. No GitHub login, metadata fetch, or
deployment is required.

To try **Stars** with live counts, supply `GITHUB_TOKEN` through your
environment or local `.env`, then run `uv run scripts/build_site.py --github-metadata`.
Metadata builds read the previous [published catalog](https://zed-industries.github.io/awesome-gpui/catalog.json)
without credentials, then refresh all GitHub metadata. If a lookup fails, the previous
metadata for that exact repository URL (including any directory) remains in `dist/catalog.json`.
If Pages is unavailable, the build proceeds without fallback data.

The browser shows the age of the latest commit on the default branch (`last_commit_at`).
For directory links, only commits affecting that directory count. The dot is green
through 30 days, amber through six months, gray after that, and hollow for archived
repositories.

Projects without a star count sort after projects with
a count (including zero); ties sort alphabetically.

Use the category tabs to browse the catalog. **App tags** is available in Apps
and All. Archived projects are hidden unless you check **Include archived**.
Search matches project names and descriptions. Filters and sorting by stars or
name are shareable through the URL.

Click a screenshot or cover to open the project dialog with the complete
description and links. Press Escape or click outside to return to the same spot.

## Publishing

The **Publish catalog** workflow builds `main` at 08:37 and 20:37 UTC and
deploys `dist/` to GitHub Pages. To refresh sooner, choose **Actions → Publish
catalog → Run workflow** on `main`. Pull requests build without GitHub metadata
and check JavaScript syntax; they do not deploy.
