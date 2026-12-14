# Add your GPUI project

Each project has its own JSON file in [`projects/`](projects/). If you're updating a listing, edit that file. If you're adding a project, copy [Zed's listing](projects/zed.json) and rename it after your project. Use lowercase letters, numbers, and hyphens, like `my-app.json`.

Keep fields in this order, skipping any you don't need: `name`, `description`, `category`, `tags`, `repo_url`, `website_url`, `icon`, `screenshot`.

Fill in your project's `name` and write a short `description` of what it does. For `category`, pick `Apps`, `Libraries`, `Tooling`, or `Resources`.

For `Apps`, include one to three distinct `tags` from the [schema](projects.schema.json). Match the casing in the schema and list tags alphabetically, for example `"tags": ["Developer Tools", "Text Editors"]`. Omit `tags` for all other categories.

Use `Text Editors` for apps built around editing plain text, Markdown, or source code. An embedded editor alone doesn't qualify. Likewise, add `Terminals` if the app is a terminal, not just because it has a terminal panel.

## Where can people find it?

Include at least one of these links, or both if you have them:

- `repo_url`: Where the code lives. If your project shares a repo with others, link to its folder.
- `website_url`: Your project's homepage or the page you want people to visit.

The project name links to the repo if you include one. Otherwise, it links to the website. We use the GitHub repo to look up stars and recent activity.

Use `https://` for all links and leave out any fields you don't need.

## Optional images

You can include an `icon` (a square logo) and a `screenshot` showing your project in use. Use either a public GitHub attachment or a raw image pinned to a full commit ID.

**GitHub attachments:** Upload the image to an issue, PR, or comment in a public repository. Copy the `https://github.com/user-attachments/assets/<UUIDv4>` URL from the Markdown, not the comment link or the temporary download URL.

**Repository images:** On GitHub, open the image file, press `y` to select a permanent link, then copy the raw image URL. See [Zed's listing](projects/zed.json) for an example.

Use one of these formats, replacing `SHA` with the full lowercase commit ID (40 hex characters, or 64 for GitLab SHA-256 repositories):

```text
https://raw.githubusercontent.com/owner/repo/SHA/path/image.png
https://gitlab.com/group/repo/-/raw/SHA/path/image.png
https://codeberg.org/owner/repo/raw/commit/SHA/path/image.png
https://bitbucket.org/owner/repo/raw/SHA/path/image.png
https://tangled.org/owner/repo/raw/SHA/path/image.png
```

Use simple filenames without spaces, URL escapes, query strings or fragments. Branches, tags and personal websites aren't accepted. To update an image later, submit a new URL for review.

The local build and PR checks validate image URL formats offline. They don't verify that the file exists or what it shows. To check the data without building the site, run `uv run scripts/validate_projects.py`.

## Preview your listing

From the root of this repo, run these commands with [uv](https://docs.astral.sh/uv/):

```sh
uv run scripts/build_site.py
uv run python -m http.server --bind 127.0.0.1 --directory dist 8000
```

Open the [local preview](http://127.0.0.1:8000/?category=) and search for your project. Check that the description looks right, the links work, and any images load. You won't see stars or activity in this preview, so you don't need a GitHub token.

## Send us your change

Open a pull request with just your project's JSON file. We update the [catalog](https://zed-industries.github.io/awesome-gpui/) twice a day, so it may take a few hours for your change to show up after we merge it.

If your open PR still edits the old `projects.json`, you don't need to resolve the conflict yourself. A maintainer will move the entry into its own file during review.
