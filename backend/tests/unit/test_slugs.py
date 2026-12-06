import re

import pytest

from app.modules.identity.models import User
from app.modules.identity.service import personal_workspace_slug, slugify

SLUG_FORMAT = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")  # same as ck_workspaces_slug_format


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("Riya Sharma", "riya-sharma"),
        ("  Adv. K. S. Iyer  ", "adv-k-s-iyer"),
        ("José Álvarez", "jose-alvarez"),
        ("राम", ""),  # nothing ASCII left
        ("---", ""),
        ("a" * 60, "a" * 40),
        ("x" * 39 + " y", "x" * 39),  # cut at 40 must not leave a trailing hyphen
    ],
)
def test_slugify(value: str, expected: str) -> None:
    assert slugify(value) == expected


@pytest.mark.parametrize(
    ("full_name", "email", "prefix"),
    [
        ("Riya Sharma", "riya@example.com", "riya-sharma-"),
        (None, "dev.advocate@example.com", "dev-advocate-"),
        ("राम", None, "personal-"),
        (None, None, "personal-"),
    ],
)
def test_personal_workspace_slug(full_name, email, prefix) -> None:
    slug = personal_workspace_slug(User(full_name=full_name, email=email))
    assert slug.startswith(prefix)
    assert SLUG_FORMAT.match(slug)
    assert len(slug) <= 150
