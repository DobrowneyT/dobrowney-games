"""The shared settings panel, clicked like a player would."""
import os

os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame  # noqa: E402
import pytest  # noqa: E402

from dobrowney.core import audio, settings, settings_screen  # noqa: E402
from dobrowney.core import widgets as w  # noqa: E402


@pytest.fixture
def panel():
    pygame.init()
    pygame.display.set_mode((1280, 720))
    closed = []
    a = audio.Audio("klondike")
    p = settings_screen.SettingsPanel(a, lambda: closed.append(1), sample="coins")
    p.closed = closed
    yield p
    pygame.quit()


def click(p, key):
    b = next((b for b in p.buttons if b.key == key), None)
    assert b is not None, f"no button {key}: {[x.key for x in p.buttons]}"
    assert b.enabled, f"{key} is disabled"
    assert b.click(b.rect.center)
    p.draw(pygame.display.get_surface())


def button(p, key):
    return next(b for b in p.buttons if b.key == key)


def test_volumes_go_up_and_down_and_are_saved(panel):
    a = panel.audio
    start = a.music_volume
    click(panel, "music+")
    assert a.music_volume == pytest.approx(start + 0.1)
    click(panel, "effects-")
    assert a.played[-1] == "coins"                 # you hear the new effects volume
    assert settings.load()["music_volume"] == pytest.approx(start + 0.1)
    while button(panel, "music-").enabled:
        click(panel, "music-")
    assert a.music_volume == 0 and button(panel, "music+").enabled
    while button(panel, "effects+").enabled:
        click(panel, "effects+")
    assert a.effects_volume == 1


def test_sound_on_and_off(panel):
    click(panel, "sound:off")
    assert panel.audio.muted and button(panel, "sound:off").selected
    click(panel, "sound:on")
    assert not panel.audio.muted and button(panel, "sound:on").selected
    panel.audio.toggle_mute()                      # pressing M while it's open
    panel.draw(pygame.display.get_surface())
    assert button(panel, "sound:off").selected


def test_large_text_is_bigger_and_remembered(panel):
    normal = w.font(20).get_height()
    click(panel, "text:large")
    assert w.text_size() == "large" and w.font(20).get_height() > normal
    assert settings.load()["text_size"] == "large"
    w.set_text_size("normal")
    settings_screen.apply_saved()                  # the next game starts with large text
    assert w.text_size() == "large"
    click(panel, "text:normal")
    assert w.font(20).get_height() == normal


def test_full_screen_or_window_is_remembered(panel):
    assert settings_screen.start_in_window(False) is False     # full screen by default
    click(panel, "screen:window")
    assert settings.load()["fullscreen"] is False
    assert button(panel, "screen:window").selected
    assert settings_screen.start_in_window(False) is True
    click(panel, "screen:full")
    assert settings_screen.start_in_window(False) is False
    assert settings_screen.start_in_window(True) is True       # --window always wins


def test_f11_is_remembered_too(panel, monkeypatch):
    toggled = []
    monkeypatch.setattr(pygame.display, "toggle_fullscreen", lambda: toggled.append(1))
    monkeypatch.setattr(settings_screen, "is_fullscreen", lambda: False)
    settings_screen.toggle_fullscreen()            # F11 in a window: full screen
    assert toggled == [1] and settings.load()["fullscreen"] is True
    monkeypatch.setattr(settings_screen, "is_fullscreen", lambda: True)
    settings_screen.toggle_fullscreen()
    assert toggled == [1, 1] and settings.load()["fullscreen"] is False


def test_done_closes(panel):
    click(panel, "settings:done")
    assert panel.closed == [1]
