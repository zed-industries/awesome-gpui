# Add your GPUI project

Add one JSON file under `projects/`, using an existing file as a model. Name it after the project using lowercase letters, digits, and hyphens (for example, `projects/my-app.json`). To update a listing, edit its existing file.

Choose a `category` from the [schema](projects.schema.json). Include a `subcategory` only for apps, where it is required.

Provide at least one canonical HTTPS link: `repo_url` for the source repository (or the project's directory within it), and `website_url` for the homepage or resource page. Include both when available. The catalog links the project name to `repo_url` first and uses GitHub repositories for stars and activity.

Use `icon` for a square project logo and `screenshot` for an image showing the project in use. Both fields are optional and take stable HTTPS image URLs.

Validate and preview your change with [uv](https://docs.astral.sh/uv/):

```sh
uv run scripts/project_catalog.py
uv run scripts/build_catalog.py
uv run python -m http.server --bind 127.0.0.1 --directory dist 8000
```

Open [the local preview](http://127.0.0.1:8000/?category=) and search for your project. Check its description, links, and images. The local build skips GitHub metadata by default, so you don't need a token.

Open a pull request with just your project file change. The [catalog](https://zed-industries.github.io/awesome-gpui/) updates twice daily, so merged entries may not appear immediately.

If your open PR still edits the old `projects.json`, you don't need to resolve the conflict yourself. A maintainer will move the entry into its own file during review.
