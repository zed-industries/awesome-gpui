# Add your GPUI project

Edit `projects.json` locally, using an existing entry as a model. Then validate, sort, and preview your change with [uv](https://docs.astral.sh/uv/):

```sh
uv run check-jsonschema --schemafile projects.schema.json projects.json
uv run scripts/sort_projects.py
uv run scripts/sort_projects.py --check
uv run scripts/generate_readme.py
```

Review the generated `README.md`, then run `git restore README.md` and open a pull request with just the `projects.json` change.
