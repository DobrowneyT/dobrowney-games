"""The settings panel every game (and the launch pad) opens: music and effects volume,
sound on/off, text size, full screen or window. Changes take effect at once and are
saved in the shared settings file (core/settings.py), so they hold in every game.

It works like a pop-up: it has a `title`, `buttons` and draw(surf); the caller draws the
buttons on top and passes clicks to them, and `on_close` is called by Done.

    apply_saved()                      # at start, after pygame.init(): the text size
    start_in_window(window_flag)       # full screen or not, from --window and the setting
    toggle_fullscreen()                # F11, saved too
"""
from __future__ import annotations

from typing import Callable

import pygame

from . import settings
from . import widgets as w
from .audio import Audio

VOLUME_STEP = 0.1


def apply_saved() -> None:
    w.set_text_size(settings.load().get("text_size", "normal"))


def start_in_window(window_flag: bool) -> bool:
    """--window always gives a window; otherwise the saved choice (full screen by default)."""
    return window_flag or settings.load().get("fullscreen", True) is False


def is_fullscreen() -> bool:
    surf = pygame.display.get_surface()
    return bool(surf and surf.get_flags() & pygame.FULLSCREEN)


def set_fullscreen(on: bool) -> None:
    if is_fullscreen() != on:
        try:
            pygame.display.toggle_fullscreen()
        except pygame.error:
            pass                    # e.g. no real screen (tests): the choice is still saved
    settings.save({"fullscreen": on})


def toggle_fullscreen() -> None:
    set_fullscreen(not is_fullscreen())


class SettingsPanel:
    title = "Settings"
    SIZE = (680, 596)

    def __init__(self, audio: Audio, on_close: Callable[[], None], sample: str | None = None,
                 screen: tuple[int, int] = (1280, 720)):
        self.audio = audio
        self.on_close = on_close
        self.sample = sample            # an effect played when its volume changes
        self.screen = screen
        self.rect = pygame.Rect(0, 0, *self.SIZE)
        self.rect.center = (screen[0] // 2, screen[1] // 2)
        self.fullscreen = is_fullscreen()
        self.buttons: list[w.Button] = []
        self.layout()

    # ---- rows ------------------------------------------------------------------------
    ROWS = ("Music", "Sound effects", "Voices", "Sound", "Text size", "Screen")

    def row_y(self, i: int) -> int:
        return self.rect.y + 84 + i * 66

    def layout(self) -> None:
        x = self.rect.x + 270
        a = self.audio
        bs = []
        for i, (key, vol) in enumerate(self.volumes()):
            y = self.row_y(i)
            bs.append(w.Button((x, y, 50, 44), "-", lambda k=key: self.volume(k, -1),
                               enabled=vol > 0.001, size=24, key=f"{key}-"))
            bs.append(w.Button((x + 300, y, 50, 44), "+", lambda k=key: self.volume(k, 1),
                               enabled=vol < 0.999, size=24, key=f"{key}+"))
        bs += self.choices(3, [("On", not a.muted, lambda: self.mute(False), "sound:on"),
                               ("Off", a.muted, lambda: self.mute(True), "sound:off")])
        size = w.text_size()
        bs += self.choices(4, [("Normal", size == "normal", lambda: self.text("normal"),
                                "text:normal"),
                               ("Large", size == "large", lambda: self.text("large"),
                                "text:large")])
        bs += self.choices(5, [("Full screen", self.fullscreen, lambda: self.screen_mode(True),
                                "screen:full"),
                               ("Window", not self.fullscreen,
                                lambda: self.screen_mode(False), "screen:window")])
        bs.append(w.Button((self.rect.centerx - 90, self.rect.bottom - 64, 180, 48), "Done",
                           self.on_close, size=22, key="settings:done"))
        self.buttons = bs

    def volumes(self) -> list[tuple[str, float]]:
        a = self.audio
        return [("music", a.music_volume), ("effects", a.effects_volume),
                ("voices", a.voice_volume)]

    def choices(self, row: int, options) -> list[w.Button]:
        out = []
        for j, (label, chosen, fn, key) in enumerate(options):
            b = w.Button((self.rect.x + 270 + j * 180, self.row_y(row), 170, 44), label, fn,
                         size=19, key=key)
            b.selected = chosen
            out.append(b)
        return out

    # ---- changes ---------------------------------------------------------------------
    def volume(self, which: str, step: int) -> None:
        if which == "music":
            self.audio.set_music_volume(round(self.audio.music_volume + step * VOLUME_STEP, 2))
        elif which == "voices":
            self.audio.set_voice_volume(round(self.audio.voice_volume + step * VOLUME_STEP, 2))
        else:
            self.audio.set_effects_volume(
                round(self.audio.effects_volume + step * VOLUME_STEP, 2))
            if self.sample:
                self.audio.play(self.sample)
        self.layout()

    def mute(self, on: bool) -> None:
        if self.audio.muted != on:
            self.audio.toggle_mute()
        self.layout()

    def text(self, size: str) -> None:
        w.set_text_size(size)
        settings.save({"text_size": size})
        self.layout()

    def screen_mode(self, full: bool) -> None:
        set_fullscreen(full)
        self.fullscreen = full
        self.layout()

    # ---- drawing ---------------------------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        self.layout()               # the sound may have been muted with M meanwhile
        shade = pygame.Surface(self.screen, pygame.SRCALPHA)
        shade.fill((40, 30, 20, 110))
        surf.blit(shade, (0, 0))
        w.panel(surf, self.rect, (250, 242, 220))
        w.text(surf, "Settings", (self.rect.centerx, self.rect.y + 22), 30, w.ACCENT,
               bold=True, center=True)
        for i, label in enumerate(self.ROWS):
            w.text(surf, label, (self.rect.x + 40, self.row_y(i) + 10), 21, bold=True)
        for i, (_, vol) in enumerate(self.volumes()):
            x, y = self.rect.x + 270 + 62, self.row_y(i) + 12
            for k in range(10):
                on = vol >= (k + 1) * VOLUME_STEP - 0.001
                r = pygame.Rect(x + k * 23, y, 19, 20)
                pygame.draw.rect(surf, w.GOOD if on else w.PAPER, r, border_radius=3)
                pygame.draw.rect(surf, w.EDGE, r, 1, border_radius=3)
        w.text(surf, "Settings are saved and used in every game.",
               (self.rect.centerx, self.rect.bottom - 100), 15, w.MUTED, center=True)
