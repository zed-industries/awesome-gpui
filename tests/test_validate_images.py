import pytest

from scripts.validate_images import is_allowed_image

SHA = "ab12" * 10
ATTACHMENT = (
    "https://github.com/user-attachments/assets/99063140-6b80-4a3d-913e-2b14f424cfb7"
)


@pytest.mark.parametrize(
    "route",
    [
        f"raw.githubusercontent.com/owner/repo/{SHA}",
        f"gitlab.com/group/subgroup/repo/-/raw/{SHA}",
        f"gitlab.com/group/repo/-/raw/{'a' * 64}",
        f"codeberg.org/owner/repo/raw/commit/{SHA}",
        f"bitbucket.org/owner/repo/raw/{SHA}",
        f"tangled.org/owner.example/repo/raw/{SHA}",
    ],
)
def test_pinned_image(route):
    assert is_allowed_image(f"https://{route}/images/logo.svg")


def test_github_attachment():
    assert is_allowed_image(ATTACHMENT)


@pytest.mark.parametrize(
    "url",
    [
        ATTACHMENT.replace("https:", "http:"),
        ATTACHMENT.replace("github.com", "github.com.example.org"),
        ATTACHMENT.replace("user-attachments", "owner/repo"),
        ATTACHMENT.replace("-4a3d-", "-1a3d-"),
        ATTACHMENT.replace("-913e-", "-713e-"),
        ATTACHMENT[:-1],
        ATTACHMENT + "/image.png",
        ATTACHMENT + "?raw=true",
        ATTACHMENT + "#fragment",
        f"https://raw.githubusercontent.com.example.org/o/r/{SHA}/x",
        f"https://raw.githubusercontent.com@evil.org/o/r/{SHA}/x",
        f"https://gitlab.com/o/r/-/raw/main/-/raw/{SHA}/x",
        f"https://codeberg.org/o/r/raw/branch/{SHA}/x",
        f"http://raw.githubusercontent.com/o/r/{SHA}/x",
        *[
            f"https://raw.githubusercontent.com/o/r/{ref}/x"
            for ref in (
                "main",
                "refs/heads/main",
                "v1.0",
                SHA[:7],
                SHA + "a",
                "z" * 40,
                f"{SHA}/../main",
                f"{SHA}/%2e%2e/main",
                f"{SHA}\\..\\main",
                f"{SHA}?ref=main",
                f"{SHA}#fragment",
            )
        ],
    ],
)
def test_reject_unsupported_image(url):
    assert not is_allowed_image(url)


def test_reject_missing_file():
    assert not is_allowed_image(f"https://raw.githubusercontent.com/owner/repo/{SHA}/")
