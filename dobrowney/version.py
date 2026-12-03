"""Which version this is. A downloaded build (#40) is made from a version tag, and the
build writes that tag into dobrowney/_release.py (.github/workflows/release.yml); a copy
from git, or kidgames' copy on the laptop, has none, and never looks for new versions."""
from __future__ import annotations

import re
import sys

try:
    from ._release import TAG                    # written by the release build only
except ImportError:
    TAG: str | None = None


def frozen() -> bool:
    """Running as a downloaded executable (PyInstaller), not from Python and the source."""
    return bool(getattr(sys, "frozen", False))


def parse(tag) -> tuple[int, ...] | None:
    """'v1.2' -> (1, 2); anything else -> None."""
    m = re.fullmatch(r"v?(\d+(?:\.\d+)*)", tag.strip()) if isinstance(tag, str) else None
    return tuple(int(n) for n in m.group(1).split(".")) if m else None


def newer(latest, current) -> bool:
    """Is release `latest` newer than `current`? (v1.10 is newer than v1.9; v1.0 = v1)"""
    a, b = parse(latest), parse(current)
    if a is None or b is None:
        return False
    n = max(len(a), len(b))
    return a + (0,) * (n - len(a)) > b + (0,) * (n - len(b))
