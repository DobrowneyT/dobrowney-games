"""In a downloaded copy (#40), say when a newer version is on the downloads page.

Once, when the launch pad starts, a background thread asks GitHub for the latest
release. It never blocks or slows the start, and every failure (offline, slow, a strange
answer) is silent. The games themselves never use the network. The kids' laptop doesn't
use this: kidgames offers its updates there (updates.py).
"""
from __future__ import annotations

import json
import threading
import urllib.request
from typing import Callable

from dobrowney import version

REPO = "DobrowneyT/dobrowney-games"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
PAGE = f"https://github.com/{REPO}/releases/latest"
TIMEOUT = 8                     # seconds


def fetch_latest() -> dict:
    req = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "dobrowney-games"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.load(r)


class Checker:
    """`found` becomes (tag, page) when a newer release exists; it stays None otherwise."""

    def __init__(self, current: str, fetch: Callable[[], dict] = fetch_latest):
        self.current, self.fetch = current, fetch
        self.found: tuple[str, str] | None = None
        self.hidden = False
        self.thread: threading.Thread | None = None

    def start(self) -> None:
        self.thread = threading.Thread(target=self.check, name="releases", daemon=True)
        self.thread.start()

    def check(self) -> None:
        try:
            data = self.fetch()
            tag = data["tag_name"]
            page = data.get("html_url")
            if not (isinstance(page, str) and page.startswith("https://github.com/")):
                page = PAGE
            if version.newer(tag, self.current):
                self.found = (str(tag), page)
        except Exception:               # offline, a timeout, a strange answer: say nothing
            pass

    def hide(self) -> None:
        self.hidden = True

    def banner(self) -> str:
        if self.found and not self.hidden:
            return f"A new version ({self.found[0]}) is on the downloads page."
        return ""

    @property
    def link(self) -> str:
        return self.found[1] if self.found else PAGE


def for_this_copy() -> Checker | None:
    """A checker only in a downloaded build (it knows its own version tag)."""
    if version.TAG and version.frozen():
        return Checker(version.TAG)
    return None


def open_page(url: str) -> bool:
    """Open the downloads page in the web browser. A Linux build sets LD_LIBRARY_PATH for
    its own libraries; the browser gets the system's (PyInstaller keeps them in *_ORIG)."""
    import os
    import webbrowser
    saved = os.environ.get("LD_LIBRARY_PATH")
    if version.frozen() and saved is not None:
        orig = os.environ.get("LD_LIBRARY_PATH_ORIG")
        if orig is None:
            del os.environ["LD_LIBRARY_PATH"]
        else:
            os.environ["LD_LIBRARY_PATH"] = orig
    try:
        return webbrowser.open(url)
    finally:
        if saved is not None:
            os.environ["LD_LIBRARY_PATH"] = saved
