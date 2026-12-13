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
If Pages is unavailable, the build proceeds without fallback data. `metadata_fetched_at`
records the last complete lookup, not the project's last activity.

The browser shows the age of the latest commit on the default branch (`last_commit_at`).
For directory links, only commits affecting that directory count. The dot is green
through 30 days, amber through six months, gray after that, and hollow for archived
repositories. Hover over or focus the dot to see the relative commit age.

Projects without a star count sort after projects with
a count (including zero); ties sort alphabetically.

Use **Category** to browse apps, libraries, tooling, or resources.
Projects marked as archived are hidden unless you check **Include archived**.
Projects without activity data remain visible. All filters and sorting are shareable through the URL.

## Publishing

The **Publish catalog** workflow builds `main` at 08:37 and 20:37 UTC and
deploys `dist/` to GitHub Pages. To refresh sooner, choose **Actions → Publish
catalog → Run workflow** on `main`. Pull requests build without GitHub metadata
and check JavaScript syntax; they do not deploy.
