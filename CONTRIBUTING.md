# Add your GPUI project

**Language:** English | [简体中文](CONTRIBUTING.zh-CN.md)

Add one JSON file under `projects/`, using an existing file as a model. Name it after the project using lowercase letters, digits, and hyphens (for example, `projects/my-app.json`). To update a listing, edit its existing file.

Provide at least one canonical HTTPS link: `repo_url` for the source repository (or the project's directory within it), and `website_url` for the homepage or resource page. The README links the project name to `repo_url` when present and falls back to `website_url` otherwise. GitHub stars and activity come from `repo_url`.

Use `icon` for a square project logo and `screenshot` for an image showing the project in use in the web catalog preview. Both fields are optional and take stable HTTPS image URLs.

Validate and preview your change with [uv](https://docs.astral.sh/uv/):

```sh
uv run scripts/project_catalog.py
uv run scripts/generate_readme.py
```

Review the generated `README.md`, then run `git restore README.md` and open a pull request with just your project file change. The generator sorts the entries for you.

If your open PR still edits the old `projects.json`, you don't need to resolve the conflict yourself. A maintainer will move the entry into its own file during review.
