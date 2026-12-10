# Add your GPUI project

Add one JSON file under `projects/`, using an existing file as a model. Name it after the project using lowercase letters, digits, and hyphens (for example, `projects/my-app.json`). To update a listing, edit its existing file.

Validate and preview your change with [uv](https://docs.astral.sh/uv/):

```sh
uv run scripts/project_catalog.py
uv run scripts/generate_readme.py
```

Review the generated `README.md`, then run `git restore README.md` and open a pull request with just your project file change. The generator sorts the entries for you.

If your open PR still edits the old `projects.json`, you don't need to resolve the conflict yourself. A maintainer will move the entry into its own file during review.
