"""Sound effects, background loops and music for every game.

    audio = Audio("klondike")     # after pygame.init()
    audio.play("coins")           # assets/klondike/sounds/coins.ogg, once
    audio.loop("walk")            # assets/klondike/sounds/walk.ogg, over and over;
                                  #   another name cross-fades, loop(None) fades it out
    audio.music("trail")          # assets/klondike/music/trail.ogg, looped, faded in;
                                  #   another name fades this one out first
    audio.say("clerk-1a2b3c")     # assets/klondike/voices/clerk-1a2b3c.ogg: someone
                                  #   speaking (one voice at a time; the music dips)
    audio.update()                # once a frame: starts the next music after a fade
    audio.handle_key(event)       # M turns all sound off and on again

With no sound device (or SDL's dummy audio driver in tests) everything still works,
silently. Volumes and mute live in the shared settings file (core/settings.py), so they
are the same in every game.
"""
from __future__ import annotations

import logging
import time
from collections import deque
from pathlib import Path

import pygame

from . import assets, settings

log = logging.getLogger(__name__)

FADE_MS = 800           # loops
MUSIC_FADE_MS = 2000    # music, between parts of a game
MUTE_KEY = pygame.K_m
DEFAULTS = {"music_volume": 0.5, "effects_volume": 0.8, "voice_volume": 0.9, "muted": False}
LOOP_CHANNELS = (0, 1)      # reserved for loops; two, so one can fade out as the next fades in
VOICE_CHANNEL = 2           # reserved for voices, so effects never cut anyone off
DUCK = 0.35                 # the music's share of its volume while someone speaks


def pre_init() -> None:
    """Call before pygame.init(): a bigger buffer than pygame's default, so an old,
    busy laptop doesn't crackle."""
    pygame.mixer.pre_init(44100, -16, 2, 1024)


def _volume(v, default: float) -> float:
    try:
        return max(0.0, min(1.0, float(v)))
    except (TypeError, ValueError):
        return default


class Audio:
    def __init__(self, game: str, root: Path | None = None,
                 settings_path: Path | None = None):
        self.root = root or assets.asset(game)
        self.settings_path = settings_path
        saved = {**DEFAULTS, **settings.load(settings_path)}
        self.music_volume = _volume(saved["music_volume"], DEFAULTS["music_volume"])
        self.effects_volume = _volume(saved["effects_volume"], DEFAULTS["effects_volume"])
        self.voice_volume = _volume(saved["voice_volume"], DEFAULTS["voice_volume"])
        self.muted = saved["muted"] is True
        self.fade_ms = FADE_MS
        self.music_fade_ms = MUSIC_FADE_MS
        self.played: deque[str] = deque(maxlen=200)    # every effect asked for (for tests)
        self.spoken: deque[str] = deque(maxlen=200)    # every voice asked for (for tests)
        self._speaking = False
        self._sounds: dict[str, pygame.mixer.Sound | None] = {}
        self._loop: str | None = None
        self._loop_channel: int | None = None
        self._loop_started = 0.0
        self._music: str | None = None        # what should be playing
        self._music_now: str | None = None    # what is playing
        self._music_failed: str | None = None
        self.available = self._start_mixer()
        self._apply_volumes()

    def _start_mixer(self) -> bool:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2, 1024)
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(len(LOOP_CHANNELS) + 1)
            return True
        except pygame.error as err:
            log.info("no sound: %s", err)
            return False

    def _sound(self, name: str) -> pygame.mixer.Sound | None:
        if name not in self._sounds:
            path = self.root / "sounds" / f"{name}.ogg"
            try:
                self._sounds[name] = pygame.mixer.Sound(str(path))
            except (pygame.error, FileNotFoundError) as err:
                log.warning("can't load sound %s: %s", path, err)
                self._sounds[name] = None
        return self._sounds[name]

    # ---- sound effects ------------------------------------------------------------
    def play(self, name: str, volume: float = 1.0) -> None:
        """Play sounds/NAME.ogg once. `volume` (0..1) is on top of the effects volume."""
        self.played.append(name)
        if not self.available or self.muted:
            return
        s = self._sound(name)
        ch = s.play() if s else None
        if ch:
            ch.set_volume(self.effects_volume * volume)

    # ---- voices -------------------------------------------------------------------------
    @property
    def speaking(self) -> bool:
        return self.available and pygame.mixer.Channel(VOICE_CHANNEL).get_busy()

    def say(self, name: str) -> None:
        """Play voices/NAME.ogg (stopping anyone already speaking); the music dips."""
        self.spoken.append(name)
        if not self.available or self.muted:
            return
        path = self.root / "voices" / f"{name}.ogg"
        try:
            sound = pygame.mixer.Sound(str(path))       # not kept: voices are long
        except (pygame.error, FileNotFoundError) as err:
            if name not in self._sounds:
                log.warning("can't load voice %s: %s", path, err)
                self._sounds[name] = None
            return
        ch = pygame.mixer.Channel(VOICE_CHANNEL)
        ch.stop()
        ch.set_volume(self.voice_volume)
        ch.play(sound)
        self._speaking = True
        self._apply_volumes()

    def hush(self) -> None:
        """Stop anyone speaking (e.g. when their pop-up closes)."""
        if self.available:
            pygame.mixer.Channel(VOICE_CHANNEL).stop()
        self._speaking = False
        self._apply_volumes()

    # ---- loops (footsteps, wind, a train chugging) -------------------------------
    @property
    def looping(self) -> str | None:
        return self._loop

    def loop(self, name: str | None) -> None:
        """Keep sounds/NAME.ogg playing over and over (None: fade it out). Asking for
        the loop that is already playing changes nothing, so call this every frame."""
        if name != self._loop:
            self._loop = name
            self._restart_loop()

    def _restart_loop(self) -> None:
        if not self.available:
            return
        old = self._loop_channel
        if old is not None:
            # SDL_mixer ignores a fade-out while the fade-in is still going, which
            # would leave the loop playing for ever: stop a loop that only just began.
            if (time.monotonic() - self._loop_started) * 1000 < self.fade_ms + 50:
                pygame.mixer.Channel(old).stop()
            else:
                pygame.mixer.Channel(old).fadeout(self.fade_ms)
        self._loop_channel = None
        s = self._sound(self._loop) if self._loop and not self.muted else None
        if s:
            idx = LOOP_CHANNELS[1] if old == LOOP_CHANNELS[0] else LOOP_CHANNELS[0]
            ch = pygame.mixer.Channel(idx)
            ch.set_volume(self.effects_volume)
            ch.play(s, loops=-1, fade_ms=self.fade_ms)
            self._loop_channel = idx
            self._loop_started = time.monotonic()

    # ---- music -----------------------------------------------------------------------
    @property
    def playing_music(self) -> str | None:
        return self._music_now

    def music(self, name: str | None) -> None:
        """Loop music/NAME.ogg for this scene (None: fade to silence). A different
        track fades the old one out first; update() then starts the new one."""
        if name == self._music:
            return
        self._music = name
        if self.available and pygame.mixer.music.get_busy():
            pygame.mixer.music.fadeout(self.music_fade_ms)
        self.update()

    def update(self) -> None:
        """Call once a frame."""
        if not self.available:
            return
        if self._speaking and not self.speaking:        # done talking: music back up
            self._speaking = False
            self._apply_volumes()
        if pygame.mixer.music.get_busy():
            return
        self._music_now = None
        if self._music and self._music != self._music_failed:
            path = self.root / "music" / f"{self._music}.ogg"
            try:
                pygame.mixer.music.load(str(path))
                pygame.mixer.music.play(loops=-1, fade_ms=self.music_fade_ms)
                self._music_now = self._music
            except pygame.error as err:
                log.warning("can't load music %s: %s", path, err)
                self._music_failed = self._music     # don't try again every frame

    def close(self) -> None:
        """Stop everything and let go of the sound device (e.g. while another program,
        like a game started from the launch pad, wants it). Make a new Audio after."""
        if self.available:
            pygame.mixer.music.stop()
            pygame.mixer.stop()
            pygame.mixer.quit()
        self.available = False
        self._music_now = self._loop_channel = None

    # ---- volume and mute ----------------------------------------------------------
    def set_music_volume(self, v: float) -> None:
        self.music_volume = _volume(v, self.music_volume)
        self._apply_volumes()
        self._save()

    def set_voice_volume(self, v: float) -> None:
        self.voice_volume = _volume(v, self.voice_volume)
        self._apply_volumes()
        self._save()

    def set_effects_volume(self, v: float) -> None:
        self.effects_volume = _volume(v, self.effects_volume)
        self._apply_volumes()
        self._save()

    def toggle_mute(self) -> bool:
        """Turn all sound off, or back on. Returns True when it is now off."""
        self.muted = not self.muted
        if self.available:
            if self.muted:
                pygame.mixer.stop()          # effects, loops and voices
                self._loop_channel = None
                self._speaking = False
            else:
                self._restart_loop()
        self._apply_volumes()
        self._save()
        return self.muted

    def handle_key(self, e: pygame.event.Event, typing: bool = False) -> bool:
        """M turns the sound off and on (but not while typing in a text box)."""
        if e.type == pygame.KEYDOWN and e.key == MUTE_KEY and not typing:
            self.toggle_mute()
            return True
        return False

    def _apply_volumes(self) -> None:
        if not self.available:
            return
        duck = DUCK if self._speaking else 1.0
        pygame.mixer.music.set_volume(0.0 if self.muted else self.music_volume * duck)
        if self._loop_channel is not None:
            pygame.mixer.Channel(self._loop_channel).set_volume(self.effects_volume)
        pygame.mixer.Channel(VOICE_CHANNEL).set_volume(self.voice_volume)

    def _save(self) -> None:
        settings.save({"music_volume": self.music_volume,
                       "effects_volume": self.effects_volume,
                       "voice_volume": self.voice_volume,
                       "muted": self.muted}, self.settings_path)
