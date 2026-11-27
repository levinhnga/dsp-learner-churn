"""Semantic version bump used by the continuous delivery workflow."""

from __future__ import annotations

import re

_CONVENTIONAL = re.compile(r"^(?P<type>[A-Za-z]+)(?:\([^)]+\))?(?P<breaking>!)?:")


def next_version(current: str | None, messages: list[str]) -> str:
    """Return the next ``vMAJOR.MINOR.PATCH`` tag.

    The first release is ``v1.0.0``. After that, ``BREAKING`` or ``type!``
    bumps the major, ``feat`` bumps the minor, and every other commit bumps
    the patch. The highest bump in the commit list wins.
    """
    if not current:
        return "v1.0.0"
    major, minor, patch = _parse(current)
    bump = "patch"
    for message in messages:
        kind = _kind(message)
        if kind == "major":
            bump = "major"
            break
        if kind == "minor":
            bump = "minor"
    if bump == "major":
        major, minor, patch = major + 1, 0, 0
    elif bump == "minor":
        minor, patch = minor + 1, 0
    else:
        patch += 1
    return f"v{major}.{minor}.{patch}"


def _parse(tag: str) -> tuple[int, int, int]:
    text = tag[1:] if tag.startswith("v") else tag
    parts = text.split(".")
    if len(parts) != 3:
        raise ValueError(f"Tag {tag} is not semantic version")
    return int(parts[0]), int(parts[1]), int(parts[2])


def _kind(message: str) -> str:
    subject = message.strip()
    if subject.startswith("BREAKING") or "BREAKING CHANGE" in subject:
        return "major"
    match = _CONVENTIONAL.match(subject)
    if match and match.group("breaking"):
        return "major"
    if subject.startswith("feat"):
        return "minor"
    return "patch"
