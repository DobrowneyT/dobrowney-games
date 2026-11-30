"""Offering updates on the kids' laptop, through kidgames (github.com/DobrowneyT/kidnet).

The launch pad never uses the network and never runs anything as root: it only touches
files that kidgames (running as root) watches and writes, in /var/lib/kidgames/
(DOBROWNEY_UPDATE_DIR overrides that, for tests):

    requests/check            created by us: please check for a new version
    requests/update           created by us: please install it
    dobrowney-update.json     written by kidgames: {"state": "up-to-date" | "available" |
                              "updating" | "updated" | "unknown", "current": sha,
                              "latest": sha, "changes": [commit subjects], "checked_at": ISO}

Anything unexpected (no folder, no file, broken JSON, "unknown", no answer in time)
means: show nothing. Plain Python, no pygame: the launch pad calls poll() every frame.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

DEFAULT_DIR = Path("/var/lib/kidgames")
STATUS_FILE = "dobrowney-update.json"
STATES = {"up-to-date", "available", "updating", "updated", "unknown"}

CHECK_SECS = 10       # wait this long for the answer to a check
UPDATE_SECS = 120     # and this long for an update to finish
POLL_SECS = 0.5       # read the status file at most this often

# phases
IDLE, CHECKING, OFFER, UPDATING, UPDATED = "idle", "checking", "offer", "updating", "updated"


def folder() -> Path:
    return Path(os.environ.get("DOBROWNEY_UPDATE_DIR") or DEFAULT_DIR)


@dataclass
class Status:
    state: str
    changes: list[str] = field(default_factory=list)
    checked_at: datetime | None = None


def parse_time(s) -> datetime | None:
    """An ISO time as an aware datetime (a time without a zone is local time)."""
    if not isinstance(s, str):
        return None
    try:
        t = datetime.fromisoformat(s)
    except ValueError:
        return None
    return t if t.tzinfo else t.astimezone()


def read_status(path: Path) -> Status | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("state") not in STATES:
        return None
    changes = data.get("changes")
    return Status(data["state"],
                  [str(c) for c in changes] if isinstance(changes, list) else [],
                  parse_time(data.get("checked_at")))


def request(dir_: Path, kind: str) -> bool:
    """Leave a request file for kidgames; False if we can't."""
    try:
        (dir_ / "requests" / kind).touch()
        return True
    except OSError:
        return False


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Updater:
    """checking -> offer (Yes / Not now) -> updating -> updated (restart the launch pad).
    Every problem or timeout goes back to idle, which shows nothing."""

    def __init__(self, dir_: Path | None = None, clock: Callable[[], float] = time.monotonic,
                 wall: Callable[[], datetime] = utc_now):
        self.dir = dir_ or folder()
        self.clock, self.wall = clock, wall
        self.phase = IDLE
        self.changes: list[str] = []
        self._asked_at: datetime | None = None
        self._deadline = 0.0
        self._next_read = 0.0

    @property
    def status_path(self) -> Path:
        return self.dir / STATUS_FILE

    def start(self) -> None:
        """Ask kidgames to check for a new version (at the launch pad's start)."""
        self._ask("check", CHECKING, CHECK_SECS)

    def accept(self) -> None:
        """The player said Yes: ask kidgames to install it."""
        if self.phase == OFFER:
            self._ask("update", UPDATING, UPDATE_SECS)

    def decline(self) -> None:
        if self.phase == OFFER:
            self.phase = IDLE

    def _ask(self, kind: str, phase: str, secs: float) -> None:
        # checked_at may be whole seconds, so a check in this same second counts too
        self._asked_at = self.wall().replace(microsecond=0)
        if request(self.dir, kind):
            self.phase = phase
            self._deadline = self.clock() + secs
            self._next_read = 0.0
        else:
            self.phase = IDLE

    def poll(self) -> None:
        """Call every frame; reads the status file now and then, never waits."""
        if self.phase not in (CHECKING, UPDATING):
            return
        now = self.clock()
        if now >= self._deadline:
            self.phase = IDLE
            return
        if now < self._next_read:
            return
        self._next_read = now + POLL_SECS
        s = read_status(self.status_path)
        if s is None:
            return
        if self.phase == CHECKING:
            if s.checked_at is None or s.checked_at < self._asked_at:
                return                          # an old answer: keep waiting
            if s.state == "available":
                self.phase, self.changes = OFFER, s.changes
            else:
                self.phase = IDLE
        elif s.state == "updated":
            self.phase = UPDATED
        elif s.state == "unknown":
            self.phase = IDLE                   # the update went wrong: say nothing

    def banner(self) -> str:
        if self.phase == OFFER:
            n = len(self.changes)
            if n == 0:
                return "New version. Update?"
            return f"New version: {n} change{'s' * (n != 1)}. Update?"
        if self.phase in (UPDATING, UPDATED):
            return "Updating..."
        return ""
