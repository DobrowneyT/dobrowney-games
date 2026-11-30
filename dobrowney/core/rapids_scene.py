"""Running the rapids, drawn and played (core/rapids.py has the rules): any game can use it.

Steer with the left and right arrow keys, or move the mouse: the boat follows it.

    scene = RapidsScene(Run(setup), audio, on_done)
    scene.step(dt, mouse); scene.key(e); scene.draw(surf); scene.buttons; scene.click(pos)
"""
from __future__ import annotations

import math
import random
from typing import Callable

import pygame

from . import widgets as w
from .rapids import BOAT_Y, VIEW_H, VIEW_W, Result, Run, fingers_at

W, H = VIEW_W, VIEW_H
WATER = (60, 104, 118)
WATER_LIGHT = (150, 190, 196)
FOAM = (236, 242, 244)
BANK = {"canyon": (96, 88, 80), "fingers": (84, 104, 66)}
CLIFF = (64, 58, 52)
ROCK = (110, 104, 98)
BOAT = (132, 92, 54)
COATS = [(120, 60, 50), (60, 80, 110), (90, 100, 60), (110, 90, 60), (80, 60, 90)]


def boat_picture(people: int, angle: float) -> pygame.Surface:
    s = pygame.Surface((64, 104), pygame.SRCALPHA)
    pygame.draw.polygon(s, BOAT, [(32, 2), (56, 30), (54, 92), (10, 92), (8, 30)])
    pygame.draw.polygon(s, (90, 62, 36), [(32, 2), (56, 30), (54, 92), (10, 92), (8, 30)], 3)
    for i in range(min(people, 4)):
        y = 34 + i * 15
        pygame.draw.line(s, (170, 140, 96), (2, y + 4), (62, y + 4), 3)       # oars
        pygame.draw.circle(s, COATS[i % len(COATS)], (32, y + 4), 8)
        pygame.draw.circle(s, (222, 184, 150), (32, y + 2), 4)
    return pygame.transform.rotate(s, angle)


class RapidsScene:
    def __init__(self, run: Run, audio, on_done: Callable[[Result], None], people: int = 3,
                 hint: str = "", sound_knock: str | None = None):
        self.run = run
        self.audio = audio
        self.on_done = on_done
        self.hint = hint
        self.sound_knock = sound_knock
        self.keys: set[int] = set()
        self.use_mouse = False
        self.last_mouse = None
        self.boats = {a: boat_picture(people, a) for a in range(-15, 16, 5)}   # drawn once
        rng = random.Random(run.setup.seed)
        self.streaks = [(rng.uniform(-1, 1), rng.uniform(0, H), rng.randint(14, 40))
                        for _ in range(70)]
        self.splashes: list[list[float]] = []
        self.seen_knocks = 0
        self.done_button = w.Button((W // 2 - 150, 470, 300, 54), "On down the river",
                                    self.finish, size=22, key="rapids:done")

    @property
    def buttons(self) -> list[w.Button]:
        return [self.done_button] if self.run.done else []

    def finish(self) -> None:
        self.on_done(self.run.result())

    def click(self, pos) -> bool:
        return not any(b.rect.collidepoint(pos) for b in self.buttons)

    def key(self, e: pygame.event.Event) -> None:
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.keys.add(e.key)
            self.use_mouse = False
        elif e.type == pygame.KEYUP:
            self.keys.discard(e.key)

    def step(self, dt: float, mouse=None) -> None:
        if mouse is not None and mouse != self.last_mouse:
            if self.last_mouse is not None:
                self.use_mouse = True                  # the mouse moved: follow it
            self.last_mouse = mouse
        steer = (1 if pygame.K_RIGHT in self.keys else 0) - (1 if pygame.K_LEFT in self.keys else 0)
        if steer:
            self.run.step(dt, steer=steer)
        elif self.use_mouse and mouse is not None:
            self.run.step(dt, target_x=mouse[0])
        else:
            self.run.step(dt)
        while self.seen_knocks < len(self.run.knocks):
            x, _ = self.run.knocks[self.seen_knocks]
            self.seen_knocks += 1
            self.splashes += [[x, BOAT_Y, math.cos(a) * 160, math.sin(a) * 160 - 60, 0.6]
                              for a in [i * 0.6 for i in range(10)]]
            if self.audio and self.sound_knock:
                self.audio.play(self.sound_knock)
        for p in self.splashes:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
        self.splashes = [p for p in self.splashes if p[4] > 0]

    # ---- drawing ----------------------------------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        run = self.run
        kind = run.setup.kind
        surf.fill(BANK[kind])
        left, right = [], []
        for y in range(-40, H + 41, 20):
            d = run.travelled + (BOAT_Y - y)
            c, hw = run.centre(d), run.half(d)
            left.append((c - hw, y))
            right.append((c + hw, y))
        pygame.draw.polygon(surf, WATER, left + right[::-1])
        edge = CLIFF if kind == "canyon" else (60, 80, 50)
        pygame.draw.lines(surf, edge, False, left, 8)
        pygame.draw.lines(surf, edge, False, right, 8)
        if kind == "fingers":
            for x, y in left[::3] + right[::3]:              # trees on the banks
                off = -26 if (x, y) in left else 26
                pygame.draw.circle(surf, (52, 76, 46), (int(x + off), int(y)), 14)
        for fx, sy, ln in self.streaks:                       # the current, flowing past
            y = (sy + run.travelled * 1.1) % (H + 60) - 30
            d = run.travelled + (BOAT_Y - y)
            x = run.centre(d) + fx * (run.half(d) - 20)
            pygame.draw.line(surf, WATER_LIGHT, (x, y), (x, y + ln), 2)
        for h in run.hazards:
            y = run.screen_y(h.d)
            if -80 < y < H + 80:
                self.draw_hazard(surf, h, y)
        angle = int(max(-15, min(15, -run.vx / 20)) // 5 * 5)
        boat = self.boats[max(-15, min(15, angle))]
        if run.pause > 0 and int(run.pause * 10) % 2:
            boat = boat.copy()
            boat.set_alpha(120)                               # flashing after a knock
        surf.blit(boat, (run.x - boat.get_width() // 2, BOAT_Y - boat.get_height() // 2))
        for x, y, _, _, life in self.splashes:
            pygame.draw.circle(surf, FOAM, (int(x), int(y)), 3 + int(life * 6))
        self.draw_top(surf)

    def draw_hazard(self, surf, h, y):
        x, r = int(h.x), int(h.r)
        y = int(y)
        if h.kind in ("rock", "pillar"):
            pygame.draw.arc(surf, FOAM, (x - r - 6, y - r + 4, 2 * r + 12, 2 * r + 12),
                            math.pi + 0.2, 2 * math.pi - 0.2, 4)   # foam where the water hits
            pygame.draw.circle(surf, ROCK, (x, y), r)
            pygame.draw.circle(surf, (84, 80, 74), (x + r // 4, y + r // 4), r * 2 // 3)
            if h.kind == "pillar":
                pygame.draw.circle(surf, (56, 84, 48), (x - 4, y - 6), r - 12)  # trees on top
        elif h.kind == "wave":
            for k in range(3):                                # a standing wave
                pygame.draw.arc(surf, FOAM, (x - r, y - r // 2 - k * 8, 2 * r, r),
                                math.pi + 0.3, 2 * math.pi - 0.3, 3)
        else:                                                  # a whirlpool
            spin = self.run.time * 4
            for k in range(4):
                rr = r - k * 15
                if rr > 6:
                    pygame.draw.arc(surf, WATER_LIGHT, (x - rr, y - rr // 2, 2 * rr, rr),
                                    spin + k, spin + k + 3.5, 2)

    def draw_top(self, surf):
        run = self.run
        bar = pygame.Rect(0, 0, W, 64)
        shade = pygame.Surface(bar.size, pygame.SRCALPHA)
        shade.fill((30, 24, 18, 150))
        surf.blit(shade, bar)
        w.text(surf, run.setup.name, (20, 8), 26, (250, 242, 220), bold=True)
        left = run.setup.hits_allowed - run.hits
        w.text(surf, "Boat:", (20, 38), 16, (250, 242, 220))
        for i in range(run.setup.hits_allowed):
            colour = (200, 150, 90) if i < left else (90, 70, 56)
            pygame.draw.rect(surf, colour, (72 + i * 22, 40, 18, 14), border_radius=3)
        p = pygame.Rect(W - 320, 24, 290, 14)                   # how far through
        pygame.draw.rect(surf, (90, 80, 70), p, border_radius=6)
        pygame.draw.rect(surf, (150, 200, 210), (p.x, p.y, int(p.w * run.progress), p.h),
                         border_radius=6)
        hint = pygame.Rect(W // 2 - 300, H - 40, 600, 30)
        shade2 = pygame.Surface(hint.size, pygame.SRCALPHA)
        shade2.fill((30, 24, 18, 140))
        surf.blit(shade2, hint)
        w.text(surf, "Steer with the mouse or the arrow keys. Miss the rocks!",
               (W // 2, H - 36), 18, (250, 242, 220), center=True)
        if run.setup.kind == "fingers" and -1400 < run.travelled - fingers_at(run.setup) < 0:
            w.text(surf, "Keep right! Only the right-hand channel is safe.", (W // 2, 90), 26,
                   (255, 230, 120), bold=True, center=True)
        elif self.hint and run.travelled < 500:
            w.text(surf, self.hint, (W // 2, 90), 22, (255, 230, 120), bold=True, center=True)
        if run.done:
            panel = pygame.Rect(W // 2 - 300, 330, 600, 210)
            w.panel(surf, panel, (250, 242, 220))
            if run.wrecked:
                title, text = "Wrecked!", "The boat breaks up on the rocks!"
            elif run.hits:
                title = "Through, with some bumps"
                text = f"The boat hit something {run.hits} time{'s' if run.hits > 1 else ''}."
            else:
                title, text = "Whoosh!", "Not a scratch. What a ride!"
            w.text(surf, title, (W // 2, 350), 32, w.ACCENT, bold=True, center=True)
            w.text(surf, text, (W // 2, 400), 20, center=True)
