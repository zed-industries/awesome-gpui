# Catalog website

From the repository root:

```sh
uv run scripts/build_catalog.py
uv run python -m http.server --bind 127.0.0.1 --directory dist 8000
```

Open http://localhost:8000. Build again after changing project data or site files.
`dist/` is disposable and not checked in. No GitHub login, metadata fetch, or
deployment is required.

To try **Stars** with live counts, supply `GITHUB_TOKEN` through your
environment or local `.env`, then run `uv run scripts/build_catalog.py --github-metadata`.
Counts and activity are fetched at build time, not in the browser. Projects without a count
sort after projects with a count (including zero); ties sort alphabetically.

Use **Category** to browse apps, libraries, tooling, or resources.
Projects marked as archived are hidden unless you check **Include archived**.
Projects without activity data remain visible. All filters and sorting are shareable through the URL.

## Publishing

The **Publish catalog** workflow builds `main` at 08:37 and 20:37 UTC and
deploys `dist/` to GitHub Pages. To refresh sooner, choose **Actions → Publish
catalog → Run workflow** on `main`. Pull requests build without GitHub metadata
and check JavaScript syntax; they do not deploy.
