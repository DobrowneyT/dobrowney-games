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


# ---- polish (#17) -----------------------------------------------------------------------
def test_music_plays_and_lets_the_game_have_the_sound(monkeypatch):
    calls = []

    def runner(cmd, cwd=None):
        calls.append(pygame.mixer.get_init())           # sound device free while playing
        return subprocess.CompletedProcess(cmd, 0)
    p = lp.Launchpad(window=True, runner=runner)
    p.audio.update()
    assert p.audio.playing_music == "title"
    click(p, p.cards[0][0].center)
    assert calls == [None]
    p.audio.update()
    assert p.audio.available and p.audio.playing_music == "title"   # and the music is back
    pygame.quit()


def test_remembers_the_last_game_and_enter_plays_it(monkeypatch):
    monkeypatch.delenv("DOBROWNEY_PLAY_DIR", raising=False)
    p = lp.Launchpad(window=True, runner=Runner())
    assert p.last is None
    click(p, p.cards[0][0].center)
    pygame.quit()
    runner = Runner()
    p = lp.Launchpad(window=True, runner=runner)
    assert p.last == "klondike"
    p.draw()                                            # "Played last time (Enter)"
    p.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert runner.calls[0][0][-2:] == ["klondike", "--window"]
    pygame.quit()


def test_new_games_get_a_badge_once(monkeypatch):
    from dobrowney import games
    p = lp.Launchpad(window=True, runner=Runner())
    assert p.new == set()                               # first visit: nothing is "new"
    pygame.quit()
    extra = games.GameInfo("gold-pan", "Gold Pan", "A test game", "6+", "testing")
    monkeypatch.setattr(games, "GAMES", games.GAMES + [extra])
    p = lp.Launchpad(window=True, runner=Runner())
    assert p.new == {"gold-pan"}
    p.draw()
    pygame.quit()
    p = lp.Launchpad(window=True, runner=Runner())
    assert p.new == set()                               # seen now
    pygame.quit()


def test_fewer_games_get_bigger_cards():
    assert lp.card_size(1)[0] > lp.card_size(2)[0] > lp.card_size(3)[0]
    assert lp.card_size(7) == lp.card_size(3)


def test_a_broken_state_file_is_ignored():
    lp.state_path().parent.mkdir(parents=True, exist_ok=True)
    lp.state_path().write_text("{oops")
    p = lp.Launchpad(window=True, runner=Runner())
    assert p.last is None and p.new == set()
    pygame.quit()


def test_the_launch_pad_tune_is_shipped_and_credited():
    credits = (assets.ROOT / "CREDITS.md").read_text()
    tune = assets.asset("launchpad", "music", "title.ogg")
    assert tune.stat().st_size < 1_000_000 and "### Launch pad music" in credits
