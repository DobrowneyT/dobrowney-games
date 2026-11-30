"""The shared sound player, with SDL's dummy audio driver (no speakers needed)."""
import os
import shutil
import time
from pathlib import Path

os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame  # noqa: E402
import pytest  # noqa: E402

from dobrowney.core import audio, settings  # noqa: E402

TONE = Path(__file__).parent / "data" / "tone.ogg"     # 0.5 s, 440 Hz


@pytest.fixture
def root(tmp_path):
    for sub, names in (("sounds", ["beep", "hum", "buzz"]), ("music", ["trail", "town"])):
        (tmp_path / "game" / sub).mkdir(parents=True)
        for n in names:
            shutil.copy(TONE, tmp_path / "game" / sub / f"{n}.ogg")
    return tmp_path / "game"


@pytest.fixture
def prefs(tmp_path):
    return tmp_path / "settings.json"


@pytest.fixture
def make(root, prefs):
    audio.pre_init()
    pygame.init()
    made = []

    def make_audio():
        a = audio.Audio("game", root=root, settings_path=prefs)
        a.fade_ms = a.music_fade_ms = 30
        made.append(a)
        return a
    yield make_audio
    pygame.quit()


def wait_for(cond, secs=2.0):
    end = time.time() + secs
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


# ---- settings file -------------------------------------------------------------------
def test_settings_keep_other_keys(prefs):
    settings.save({"a": 1}, prefs)
    settings.save({"b": 2}, prefs)
    assert settings.load(prefs) == {"a": 1, "b": 2}


def test_broken_or_missing_settings_are_empty(prefs):
    assert settings.load(prefs) == {}
    prefs.write_text("{not json")
    assert settings.load(prefs) == {}
    prefs.write_text("[1, 2]")
    assert settings.load(prefs) == {}


def test_settings_default_to_the_shared_folder(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert settings.default_path() == tmp_path / "dobrowney-games" / "settings.json"


# ---- effects --------------------------------------------------------------------------
def test_play_a_sound(make):
    a = make()
    assert a.available
    a.play("beep")
    assert list(a.played) == ["beep"]
    assert pygame.mixer.get_busy()


def test_a_missing_sound_is_quiet_not_a_crash(make, caplog):
    a = make()
    a.play("nope")
    a.play("nope")
    assert list(a.played) == ["nope", "nope"]
    assert sum("nope" in r.message for r in caplog.records) == 1    # warned once


def test_loops_play_until_stopped_and_cross_fade(make):
    a = make()
    a.loop("hum")
    assert a.looping == "hum"
    first = a._loop_channel
    assert pygame.mixer.Channel(first).get_busy()
    a.loop("hum")                                   # the same loop: nothing restarts
    assert a._loop_channel == first
    a.loop("buzz")                                  # the next one on the other channel
    assert a._loop_channel != first and pygame.mixer.Channel(a._loop_channel).get_busy()
    a.loop(None)
    assert a.looping is None
    assert wait_for(lambda: not any(pygame.mixer.Channel(i).get_busy()
                                    for i in audio.LOOP_CHANNELS))


def test_a_loop_stopped_at_once_still_stops(make):
    a = make()
    a.fade_ms = 800                 # stopped well inside its fade-in
    a.loop("hum")
    a.loop(None)
    assert wait_for(lambda: not any(pygame.mixer.Channel(i).get_busy()
                                    for i in audio.LOOP_CHANNELS), 0.5)


def test_loops_are_kept_off_the_effect_channels(make):
    a = make()
    a.loop("hum")
    for _ in range(20):                             # lots of effects at once
        a.play("beep")
    assert pygame.mixer.Channel(a._loop_channel).get_sound() is not None
    assert a.looping == "hum"


# ---- music ----------------------------------------------------------------------------
def test_music_loops_and_fades_to_the_next_track(make):
    a = make()
    a.music("trail")
    assert a.playing_music == "trail" and pygame.mixer.music.get_busy()
    a.music("trail")                                # asking again changes nothing
    assert a.playing_music == "trail"
    a.music("town")                                 # fades out first...
    assert wait_for(lambda: (a.update(), a.playing_music == "town")[1])
    assert pygame.mixer.music.get_busy()
    time.sleep(0.6)                                 # longer than the track: it loops
    assert pygame.mixer.music.get_busy()
    a.music(None)
    assert wait_for(lambda: (a.update(), not pygame.mixer.music.get_busy())[1])
    assert a.playing_music is None


def test_missing_music_is_tried_once(make, caplog):
    a = make()
    a.music("nope")
    for _ in range(5):
        a.update()
    assert a.playing_music is None
    assert sum("nope" in r.message for r in caplog.records) == 1
    a.music("trail")
    assert a.playing_music == "trail"


# ---- volume and mute ------------------------------------------------------------------
def test_volumes_are_kept_between_games(make, prefs):
    a = make()
    a.set_music_volume(0.3)
    a.set_effects_volume(7)                         # clamped to 0..1
    assert pygame.mixer.music.get_volume() == pytest.approx(0.3, abs=0.01)
    b = make()
    assert b.music_volume == pytest.approx(0.3) and b.effects_volume == 1.0
    assert settings.load(prefs)["music_volume"] == pytest.approx(0.3)


def test_strange_saved_volumes_fall_back_to_the_defaults(make, prefs):
    settings.save({"music_volume": "loud", "effects_volume": None, "muted": "yes"}, prefs)
    a = make()
    assert a.music_volume == audio.DEFAULTS["music_volume"]
    assert a.effects_volume == audio.DEFAULTS["effects_volume"]
    assert not a.muted


def test_mute_silences_everything_and_is_remembered(make, prefs):
    a = make()
    a.music("trail")
    a.loop("hum")
    assert a.toggle_mute() is True
    assert not pygame.mixer.get_busy()              # effects and loops stopped
    assert pygame.mixer.music.get_volume() == 0
    a.play("beep")
    assert not pygame.mixer.get_busy() and list(a.played) == ["beep"]
    assert make().muted                             # the next game starts muted too
    assert a.toggle_mute() is False                 # sound back on: the loop comes back
    assert pygame.mixer.Channel(a._loop_channel).get_busy()
    assert pygame.mixer.music.get_volume() == pytest.approx(a.music_volume, abs=0.01)
    assert settings.load(prefs)["muted"] is False


def test_m_key_mutes_but_not_while_typing(make):
    a = make()
    m = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m)
    assert not a.handle_key(m, typing=True) and not a.muted
    assert a.handle_key(m) and a.muted
    assert not a.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_n))
    assert a.handle_key(m) and not a.muted


# ---- no sound device ------------------------------------------------------------------
def test_no_sound_device_still_works_silently(monkeypatch, root, prefs):
    pygame.display.init()

    def no_device(*args, **kw):
        raise pygame.error("no audio device")
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    monkeypatch.setattr(pygame.mixer, "init", no_device)
    a = audio.Audio("game", root=root, settings_path=prefs)
    assert not a.available
    a.play("beep")
    a.loop("hum")
    a.music("trail")
    a.update()
    a.set_music_volume(0.2)
    assert a.toggle_mute() is True
    assert list(a.played) == ["beep"] and a.looping == "hum" and a.playing_music is None
    pygame.quit()


def test_close_lets_go_of_the_sound_device(make):
    a = make()
    a.music("trail")
    a.loop("hum")
    a.close()
    assert pygame.mixer.get_init() is None and not a.available
    a.play("beep")                                  # still safe to call
    a.update()
    b = make()                                      # and sound comes back with a new one
    assert b.available and pygame.mixer.get_init()


# ---- voices ------------------------------------------------------------------------------
def test_someone_speaks_and_the_music_dips(make, root):
    (root / "voices").mkdir()
    shutil.copy(TONE, root / "voices" / "hello.ogg")
    a = make()
    a.music("trail")
    a.say("hello")
    assert a.speaking and list(a.spoken) == ["hello"]
    assert pygame.mixer.music.get_volume() == pytest.approx(a.music_volume * audio.DUCK, abs=0.02)
    for _ in range(20):                              # many effects: the voice goes on
        a.play("beep")
    assert pygame.mixer.Channel(audio.VOICE_CHANNEL).get_busy()
    assert wait_for(lambda: (a.update(), not a.speaking)[1])
    assert pygame.mixer.music.get_volume() == pytest.approx(a.music_volume, abs=0.02)


def test_hush_mute_and_the_voice_volume(make, root, prefs):
    (root / "voices").mkdir()
    shutil.copy(TONE, root / "voices" / "hello.ogg")
    a = make()
    a.say("hello")
    a.hush()
    assert not a.speaking
    a.say("hello")
    a.toggle_mute()
    assert not a.speaking
    a.say("hello")                                   # muted: nothing
    assert not a.speaking and list(a.spoken) == ["hello"] * 3
    a.toggle_mute()
    a.set_voice_volume(0.4)
    assert make().voice_volume == pytest.approx(0.4)
    a.say("nobody")                                  # a missing clip: quiet
    assert not a.speaking
