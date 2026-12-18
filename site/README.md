# Catalog website

The site uses React, Base UI, TypeScript and Vite. Install `uv` and Node.js
22.12 or newer (CI uses Node 24). From the repository root:

```sh
npm ci
npm run dev
```

Open the local URL printed by Vite. The dev command validates the project
files and generates `site/public/catalog.json` before starting Vite. Frontend
edits hot reload. After changing project data, regenerate the catalog with
`uv run scripts/build_site.py --catalog-only` and refresh the page.

## Production build

```sh
uv run scripts/build_site.py
npm run preview
```

`npm run build` runs the same Python command. Python validates the data and
writes the catalog, then runs `npm run bundle` to type-check and build `dist/`.
Vite fingerprints the JS and CSS, uses relative asset paths and copies
`site/public/` unchanged. `dist/` and the generated catalog are disposable.
No GitHub login, metadata fetch or deployment is required.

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

## Tests

After a production build, run:

```sh
uv run pytest
npx playwright install chromium firefox webkit
npm test
```

Playwright serves `dist/` at `/awesome-gpui/` on port 8140 and checks the
desktop layout in Chromium, Firefox and WebKit, plus portrait and landscape
touch emulation in Chromium. The tests stub project images and prevent
outbound navigation. Check real images in the local preview.

## Publishing

The **Publish catalog** workflow builds `main` at 08:37 and 20:37 UTC and
deploys `dist/` to GitHub Pages. To refresh sooner, choose **Actions → Publish
catalog → Run workflow** on `main`. Pull requests build without GitHub metadata
and run the browser tests; they do not deploy. The publishing workflow runs
the same browser checks with metadata before uploading the static site.
