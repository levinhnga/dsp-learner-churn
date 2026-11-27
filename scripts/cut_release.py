"""Create a GitHub release when develop is merged into main."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.release import next_version  # noqa: E402


def main() -> None:
    current = _tag()
    messages = _messages(current)
    version = next_version(current, messages)
    notes = "\n".join(messages) or "Release."
    subprocess.check_call(
        ["gh", "release", "create", version, "--title", version, "--notes", notes]
    )
    print(version)


def _tag() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "describe", "--tags", "--abbrev=0"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except subprocess.CalledProcessError:
        return None


def _messages(current: str | None) -> list[str]:
    command = ["git", "log", "--pretty=%s"]
    if current:
        command = ["git", "log", f"{current}..HEAD", "--pretty=%s"]
    output = subprocess.check_output(command, text=True)
    return [line.strip() for line in output.splitlines() if line.strip()]


if __name__ == "__main__":
    main()
