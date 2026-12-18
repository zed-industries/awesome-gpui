# Python checks

Use uv for Python tooling. After changing Python code, run these from the repository root:

```sh
uv run --locked pytest
uvx ruff format --check scripts tests
uvx ruff check scripts tests
uvx ty check
```

Use `uvx ruff format` on the files you edit to apply formatting.
