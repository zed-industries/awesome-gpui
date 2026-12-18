"""Accept commit-pinned raw images and direct GitHub attachment URLs."""

import re

REPO = r"[A-Za-z0-9_][A-Za-z0-9_.-]*"
SHA = r"[0-9a-f]{40}"
GITHUB_ATTACHMENT = re.compile(
    r"https://github\.com/user-attachments/assets/"
    r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
)
ROUTES = (
    rf"raw\.githubusercontent\.com/{REPO}/{REPO}/{SHA}",
    rf"gitlab\.com/(?:{REPO}/)+{REPO}/-/raw/(?:{SHA}|[0-9a-f]{{64}})",
    rf"codeberg\.org/{REPO}/{REPO}/raw/commit/{SHA}",
    rf"bitbucket\.org/{REPO}/{REPO}/raw/{SHA}",
    rf"tangled\.org/{REPO}/{REPO}/raw/{SHA}",
)


def is_allowed_image(url):
    # Attachment IDs are assigned by GitHub, not hashes of the image bytes.
    if GITHUB_ATTACHMENT.fullmatch(url):
        return True

    # Match the literal URL, not just a parsed hostname or a hash anywhere in
    # the path. Don't let browser path normalization change the selected ref.
    if any(part in ("", ".", "..") for part in url.removeprefix("https://").split("/")):
        return False
    return any(
        re.fullmatch(rf"https://{route}/[A-Za-z0-9_./+@~-]+", url) for route in ROUTES
    )


def image_errors(path, entry):
    for field in ("icon", "screenshot"):
        if field in entry and not is_allowed_image(entry[field]):
            yield f"{path}: $.{field}: {entry[field]}"
