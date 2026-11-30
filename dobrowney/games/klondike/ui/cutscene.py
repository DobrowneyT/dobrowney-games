"""A cut-scene playing: old photographs panning slowly in a frame, the narrator's words
spoken and printed underneath. Not skippable (Esc still opens the menu, which pauses it).

The pictures are saved at the size they are shown (tools/make_klondike_scenes.py), so a
frame only blits part of one (and of a second while they cross-fade): nothing is scaled.
"""
from __future__ import annotations

from typing import Callable

import pygame

from .. import cutscenes, sounds, voices
from ..cutscenes import FRAME, Scene
from . import screens
from dobrowney.core import assets
from dobrowney.core import widgets as w

W, H = screens.W, screens.H
BACK = (28, 22, 16)
PAPER = (240, 228, 200)
VOICE_AT = 0.5               # seconds in, when the narrator starts


def load(name: str) -> pygame.Surface:
    try:
        img = pygame.image.load(str(assets.asset("klondike", "scenes", f"{name}.jpg")))
        return img.convert() if pygame.display.get_surface() else img
    except (pygame.error, FileNotFoundError):
        img = pygame.Surface((int(FRAME[0] * 1.15), int(FRAME[1] * 1.15)))
        img.fill((120, 100, 76))                    # a plain card if a picture is missing
        return img


class CutsceneScreen(screens.Screen):
    def __init__(self, app, scene: Scene, then: Callable[[], None]):
        super().__init__(app)
        self.scene = scene
        self.then = then
        self.pictures = [load(s.picture) for s in scene.shots]
        self.frame = pygame.Rect((W - FRAME[0]) // 2, 58, *FRAME)
        self.t = 0.0
        self.ticks = pygame.time.get_ticks()
        self.spoke = False
        self.done = False
        self.dark = pygame.Surface(FRAME)
        self.dark.fill((0, 0, 0))

    def music(self):
        return sounds.music_for(self.g)

    def layout(self):
        self.buttons = []                          # nothing to click: it plays to the end

    def event(self, e):
        return e.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN)   # (Esc is the app's)

    def update(self):
        now = pygame.time.get_ticks()
        dt, self.ticks = min(0.1, (now - self.ticks) / 1000), now
        if self.app.popups:                        # the Esc menu: wait
            return
        self.advance(dt)

    def advance(self, dt: float) -> None:
        self.t += dt
        if not self.spoke and self.t >= VOICE_AT:
            self.spoke = True
            self.app.audio.say(voices.line(f"scene_{self.scene.key}"))
        if self.t >= self.scene.secs or self.app.fast_scenes:
            self.finish()

    def finish(self) -> None:
        if not self.done:
            self.done = True
            self.then()

    def draw(self, surf):
        surf.fill(BACK)
        f = self.frame
        w.text(surf, self.scene.title, (W // 2, 12), 30, PAPER, bold=True, center=True)
        pygame.draw.rect(surf, (90, 70, 50), f.inflate(16, 16), border_radius=4)
        pygame.draw.rect(surf, (200, 180, 140), f.inflate(6, 6), border_radius=2)
        clip = surf.get_clip()
        surf.set_clip(f)
        for i, progress, alpha in cutscenes.showing(self.scene, self.t):
            img = self.pictures[i]
            fx, fy = cutscenes.view(self.scene.shots[i], progress)
            room_x, room_y = img.get_width() - f.w, img.get_height() - f.h
            area = pygame.Rect(round(fx * room_x), round(fy * room_y), f.w, f.h)
            img.set_alpha(None if alpha >= 1 else int(255 * alpha))
            surf.blit(img, f.topleft, area)
        light = cutscenes.brightness(self.scene, self.t)
        if light < 1:
            self.dark.set_alpha(int(255 * (1 - light)))
            surf.blit(self.dark, f.topleft)
        surf.set_clip(clip)
        w.text(surf, self.scene.words, (f.x + 10, f.bottom + 18), 22, PAPER,
               width=f.w - 20, line_gap=6)
        done = min(1.0, self.t / self.scene.secs)     # how far through: a thin line
        pygame.draw.rect(surf, (70, 56, 40), (f.x, H - 10, f.w, 3))
        pygame.draw.rect(surf, (200, 180, 140), (f.x, H - 10, int(f.w * done), 3))
