import os
import subprocess
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402
import pytest  # noqa: E402

from dobrowney.core import assets  # noqa: E402
from dobrowney.launchpad import app as lp  # noqa: E402


class Runner:
    def __init__(self, code=0):
        self.calls, self.code = [], code

    def __call__(self, cmd, cwd=None):
        assert pygame.display.get_surface() is None      # the launch pad window is closed
        self.calls.append((cmd, cwd))
        return subprocess.CompletedProcess(cmd, self.code)


@pytest.fixture
def pad(monkeypatch):
    monkeypatch.delenv("DOBROWNEY_PLAY_DIR", raising=False)
    runner = Runner()
    p = lp.Launchpad(window=True, runner=runner)
    p.runner_obj = runner
    yield p
    pygame.quit()


def click(p, pos):
    p.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    p.draw()


def test_shows_a_card_per_game(pad):
    pad.draw()
    assert [g.id for _, g in pad.cards] == ["klondike"]
    assert pad.icons["klondike"] is not None


def test_clicking_a_card_runs_the_game_and_comes_back(pad):
    rect, _ = pad.cards[0]
    click(pad, rect.center)
    cmd, cwd = pad.runner_obj.calls[0]
    assert cmd == [sys.executable, "-m", "dobrowney", "klondike", "--window"]
    assert cwd == str(assets.ROOT)
    assert pygame.display.get_surface() is not None and pad.running and not pad.message


def test_uses_kidgames_play_scripts_when_installed(monkeypatch, tmp_path):
    play = tmp_path / "klondike" / "play"
    play.parent.mkdir()
    play.write_text("#!/bin/sh\n")
    play.chmod(0o755)
    monkeypatch.setenv("DOBROWNEY_PLAY_DIR", str(tmp_path))
    assert lp.game_command("klondike", False) == [str(play)]
    assert lp.game_command("klondike", True) == [str(play), "--window"]
    assert lp.game_command("other", False)[-1] == "other"


def test_a_crashed_game_shows_a_message(monkeypatch):
    p = lp.Launchpad(window=True, runner=Runner(code=1))
    click(p, p.cards[0][0].center)
    assert "problem" in p.message and p.running
    pygame.quit()


def test_quit_and_escape(pad):
    click(pad, pad.buttons[0].rect.center)
    assert not pad.running
    pad.running = True
    pad.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert not pad.running


def test_settings_from_the_launch_pad(pad):
    b = next(b for b in pad.buttons if b.key == "settings")
    click(pad, b.rect.center)
    assert pad.panel is not None
    large = next(b for b in pad.panel.buttons if b.key == "text:large")
    click(pad, large.rect.center)
    from dobrowney.core import widgets
    assert widgets.text_size() == "large"
    rect, _ = pad.cards[0]
    click(pad, rect.center)                   # behind the panel: no game starts
    assert pad.runner_obj.calls == []
    pad.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert pad.panel is None and pad.running  # Esc closes the panel first
    pad.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert not pad.running
