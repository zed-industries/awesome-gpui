# Add your GPUI project

Create a file in [`projects/`](projects/) named after your project, like `my-app.json`. Use lowercase letters and numbers, with single hyphens between words.

Copy this example and keep the fields in the order shown. Omit unused fields instead of leaving them empty.

```json
{
  "name": "Raix Explorer",
  "description": "A fast lightweight file manager for linux written with Rust and GPUI",
  "category": "Apps",
  "tags": ["Text Editors", "Writing"],
  "repo_url": "https://github.com/raiyan323/Raix-Explorer.git",
  "website_url": "https://github.com/raiyan323/Raix-Explorer.git",
   "icon": "https://github.com/raiyan323/Raix-Explorer/blob/main/assets/raix-explorer.png",
  "screenshot": "https://github.com/raiyan323/Raix-Explorer/blob/main/assets/ss1.png"
}
```

- **Category:** Choose `Apps`, `Libraries`, `Tooling`, or `Resources`.
- **Tags:** Only `Apps` need `tags`. Pick 1–3 distinct [tags](projects.schema.json) that describe the app's main purpose. Match the capitalization shown and list them alphabetically. Omit `tags` for other categories.
- **Links:** Include `repo_url`, `website_url`, or both. Use HTTPS and list each URL only once across the catalog. Hostname capitalization and trailing slashes don't make URLs distinct. In a shared repo, link to your project's folder.

## Optional images

After the links, add a square `icon`, a `screenshot`, or both in that order. Use a public GitHub attachment or a raw image pinned to a commit.

**GitHub attachments:** Upload the image to an issue, pull request, or comment in a public repository. Copy the `https://github.com/user-attachments/assets/<UUIDv4>` URL from the Markdown, not the comment link or temporary download URL. The UUID must be lowercase.

**Raw images:** Use one of these formats. Replace `SHA` with the full lowercase commit ID (40 hexadecimal characters, or 64 for GitLab SHA-256 repositories). Branches, tags, and personal websites aren't accepted.

```text
https://raw.githubusercontent.com/owner/repo/SHA/path/image.png
https://gitlab.com/group/repo/-/raw/SHA/path/image.png
https://codeberg.org/owner/repo/raw/commit/SHA/path/image.png
https://bitbucket.org/owner/repo/raw/SHA/path/image.png
https://tangled.org/owner/repo/raw/SHA/path/image.png
```

File and folder names can contain only ASCII letters, digits, and `-`, `_`, `.`, `+`, `@`, `~`. No spaces, URL escapes, query strings, fragments, or empty, `.` or `..` path segments.

On GitHub, open the image file, press `y` to pin it to a commit, then copy the raw URL. See [Zed's listing](projects/zed.json) for examples.

## Before you submit

Run `uv run scripts/validate_projects.py` from the repo root. Validation checks URL formats offline. Open the links and images directly or in the [local preview](site/README.md) to make sure they work.

Open a pull request with just your project's JSON file.
