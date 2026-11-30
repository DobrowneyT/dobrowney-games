"""Offering updates through kidgames' files; a temp folder stands in for /var/lib/kidgames."""
import json
import os
import subprocess
from datetime import datetime, timedelta, timezone

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402
import pytest  # noqa: E402

from dobrowney.launchpad import app as lp  # noqa: E402
from dobrowney.launchpad import updates  # noqa: E402

T0 = datetime(2026, 11, 30, 18, 0, 0, 500000, tzinfo=timezone.utc)


class Clock:
    def __init__(self):
        self.t = 100.0
        self.wall = T0

    def __call__(self):
        return self.t

    def later(self, secs):
        self.t += secs
        self.wall += timedelta(seconds=secs)


@pytest.fixture
def kg(tmp_path):
    (tmp_path / "requests").mkdir()
    return tmp_path


@pytest.fixture
def clock():
    return Clock()


def updater(kg, clock):
    return updates.Updater(kg, clock=clock, wall=lambda: clock.wall)


def status(kg, state, changes=(), checked_at=None, raw=None):
    text = raw if raw is not None else json.dumps({
        "state": state, "current": "aaa", "latest": "bbb", "changes": list(changes),
        "checked_at": checked_at or T0.replace(microsecond=0).isoformat()})
    (kg / updates.STATUS_FILE).write_text(text)


def run(u, clock, secs):
    for _ in range(int(secs / 0.25)):
        clock.later(0.25)
        u.poll()


# ---- the rules -------------------------------------------------------------------------
def test_a_new_version_is_offered(kg, clock):
    u = updater(kg, clock)
    u.start()
    assert (kg / "requests" / "check").exists() and u.phase == updates.CHECKING
    run(u, clock, 1)
    assert u.phase == updates.CHECKING and u.banner() == ""    # no answer yet
    status(kg, "available", ["Klondike: sounds", "Fix the map"])
    run(u, clock, 1)
    assert u.phase == updates.OFFER
    assert u.banner() == "New version: 2 changes. Update?"


def test_yes_updates_then_restarts(kg, clock):
    u = updater(kg, clock)
    u.start()
    status(kg, "available", ["one"])
    run(u, clock, 1)
    assert u.banner() == "New version: 1 change. Update?"
    u.accept()
    assert (kg / "requests" / "update").exists() and u.phase == updates.UPDATING
    assert u.banner() == "Updating..."
    status(kg, "updating")
    run(u, clock, 30)
    assert u.phase == updates.UPDATING
    status(kg, "updated")
    run(u, clock, 1)
    assert u.phase == updates.UPDATED


def test_not_now(kg, clock):
    u = updater(kg, clock)
    u.start()
    status(kg, "available", ["one"])
    run(u, clock, 1)
    u.decline()
    assert u.phase == updates.IDLE and u.banner() == ""
    assert not (kg / "requests" / "update").exists()


@pytest.mark.parametrize("state", ["up-to-date", "unknown"])
def test_nothing_to_offer_shows_nothing(kg, clock, state):
    u = updater(kg, clock)
    u.start()
    status(kg, state)
    run(u, clock, 1)
    assert u.phase == updates.IDLE and u.banner() == ""


def test_an_old_answer_is_ignored_and_then_it_gives_up(kg, clock):
    status(kg, "available", ["old"], checked_at="2026-11-29T09:00:00+00:00")
    u = updater(kg, clock)
    u.start()
    run(u, clock, 9)
    assert u.phase == updates.CHECKING
    run(u, clock, 2)                                   # past the 10 seconds
    assert u.phase == updates.IDLE and u.banner() == ""
    status(kg, "available", ["late"], checked_at=clock.wall.isoformat())
    run(u, clock, 1)                                   # too late: still nothing
    assert u.phase == updates.IDLE


def test_an_answer_in_the_same_second_counts(kg, clock):
    u = updater(kg, clock)
    u.start()                                          # asked at 18:00:00.5
    status(kg, "available", checked_at="2026-11-30T18:00:00Z")
    run(u, clock, 1)
    assert u.phase == updates.OFFER and u.banner() == "New version. Update?"


def test_local_times_without_a_zone_are_understood(kg, clock):
    u = updater(kg, clock)
    u.start()
    local = (T0 + timedelta(seconds=1)).astimezone().replace(tzinfo=None)
    status(kg, "available", checked_at=local.isoformat())
    run(u, clock, 1)
    assert u.phase == updates.OFFER


@pytest.mark.parametrize("raw", ["", "{broken", "[]", '{"state": "exploded"}',
                                 '{"state": "available", "checked_at": "yesterday"}',
                                 '{"state": "available", "checked_at": 5}'])
def test_strange_files_show_nothing(kg, clock, raw):
    status(kg, None, raw=raw)
    u = updater(kg, clock)
    u.start()
    run(u, clock, 11)
    assert u.phase == updates.IDLE and u.banner() == ""


def test_changes_that_are_not_a_list_count_as_none(kg, clock):
    status(kg, None, raw=json.dumps({"state": "available", "changes": "lots",
                                     "checked_at": T0.isoformat()}))
    u = updater(kg, clock)
    u.start()
    run(u, clock, 1)
    assert u.phase == updates.OFFER and u.changes == []


def test_no_kidgames_folder_shows_nothing(tmp_path, clock):
    u = updater(tmp_path / "nothing", clock)
    u.start()                                          # can't leave the request
    assert u.phase == updates.IDLE
    run(u, clock, 1)
    assert u.banner() == ""


def test_a_failed_or_slow_update_shows_nothing(kg, clock):
    for ending, secs in (("unknown", 1), ("updating", 121)):
        u = updater(kg, clock)
        u.start()
        status(kg, "available", ["x"], checked_at=clock.wall.isoformat())
        run(u, clock, 1)
        u.accept()
        status(kg, ending)
        run(u, clock, secs)
        assert u.phase == updates.IDLE and u.banner() == ""


def test_reads_the_file_at_most_twice_a_second(kg, clock, monkeypatch):
    reads = []
    real = updates.read_status
    monkeypatch.setattr(updates, "read_status", lambda p: reads.append(1) or real(p))
    u = updater(kg, clock)
    u.start()
    for _ in range(30):                                # 30 frames in one second
        clock.later(1 / 30)
        u.poll()
    assert 1 <= len(reads) <= 3


def test_the_folder_can_be_moved_for_tests(monkeypatch, tmp_path):
    monkeypatch.delenv("DOBROWNEY_UPDATE_DIR", raising=False)
    assert updates.folder() == updates.DEFAULT_DIR
    monkeypatch.setenv("DOBROWNEY_UPDATE_DIR", str(tmp_path))
    assert updates.folder() == tmp_path


# ---- the launch pad --------------------------------------------------------------------
class Runner:
    def __init__(self):
        self.calls = []

    def __call__(self, cmd, cwd=None):
        self.calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0)


def click(p, key):
    b = next((b for b in p.banner_buttons() + p.buttons if b.key == key), None)
    assert b is not None, key
    p.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=b.rect.center))
    p.draw()


@pytest.fixture
def installed(monkeypatch, kg, tmp_path):
    monkeypatch.setenv("DOBROWNEY_PLAY_DIR", str(tmp_path / "games"))
    monkeypatch.setenv("DOBROWNEY_UPDATE_DIR", str(kg))
    yield kg
    pygame.quit()


def test_not_installed_by_kidgames_never_asks(monkeypatch, kg):
    monkeypatch.delenv("DOBROWNEY_PLAY_DIR", raising=False)
    monkeypatch.setenv("DOBROWNEY_UPDATE_DIR", str(kg))
    p = lp.Launchpad(window=True, runner=Runner())
    assert p.updater is None and not (kg / "requests" / "check").exists()
    p.tick()
    p.draw()
    pygame.quit()


def test_the_launch_pad_offers_updates_and_restarts(installed, clock):
    restarts = []
    p = lp.Launchpad(window=True, runner=Runner(), updater=updater(installed, clock),
                     restart=lambda: restarts.append(1))
    assert (installed / "requests" / "check").exists()
    p.draw()                                           # nothing shown yet
    assert p.banner_buttons() == []
    status(installed, "available", ["a", "b", "c"])
    clock.later(1)
    p.tick()
    p.draw()
    assert p.updater.banner() == "New version: 3 changes. Update?"
    click(p, "update:yes")
    assert p.updating and p.banner_buttons() == []
    rect = p.cards[0][0]
    p.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    assert p.runner.calls == []                        # no games while updating
    p.draw()
    status(installed, "updated")
    clock.later(1)
    p.tick()
    assert restarts == [1]


def test_not_now_hides_the_banner_and_games_still_play(installed, clock):
    p = lp.Launchpad(window=True, runner=Runner(), updater=updater(installed, clock),
                     restart=lambda: None)
    status(installed, "available", ["a"])
    clock.later(1)
    p.tick()
    click(p, "update:no")
    assert p.updater.banner() == "" and p.banner_buttons() == []
    p.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=p.cards[0][0].center))
    assert len(p.runner.calls) == 1


def test_restarting_runs_its_own_play_script(installed, monkeypatch, tmp_path):
    play = tmp_path / "games" / "launchpad" / "play"
    play.parent.mkdir(parents=True)
    play.write_text("#!/bin/sh\n")
    play.chmod(0o755)
    calls = []
    monkeypatch.setattr(lp.os, "execv", lambda path, args: calls.append((path, args)))
    p = lp.Launchpad(window=True, runner=Runner())
    p.restart_self()
    assert calls == [(str(play), [str(play), "--window"])]


def test_a_failed_restart_carries_on(installed, monkeypatch):
    def fail(path, args):
        raise OSError("no")
    monkeypatch.setattr(lp.os, "execv", fail)
    p = lp.Launchpad(window=True, runner=Runner())
    p.updater.phase = updates.UPDATED
    p.tick()
    assert p.updater.phase == updates.IDLE and pygame.display.get_surface() is not None
    p.draw()
