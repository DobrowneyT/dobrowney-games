"""Panning for gold, drawn and played (core/panning.py has the rules): any game can use it.

Hold the mouse button and move it round and round the pan (or hold the left or right
arrow key) to swirl. The meter shows the speed: too slow washes nothing, too fast slops
the gold out. When the gravel is gone, the gold is counted.

    scene = PanScene(Pan(cents, rng), audio, on_done, place="No. 20 above, Bonanza Creek")
    scene.step(dt, mouse, pressed); scene.draw(surf); scene.buttons; scene.click(pos)
"""
from __future__ import annotations

import math
import random
from typing import Callable

import pygame

from . import widgets as w
from .panning import GOOD, TOO_FAST, Pan

W, H = 1280, 720
CENTRE = (640, 350)
RADIUS = 230
KEY_SWIRL = (GOOD + TOO_FAST) / 2          # holding an arrow key: a steady, good swirl
METER = pygame.Rect(390, 628, 500, 22)
METER_MAX = 3.0


def verdict(cents: int) -> str:
    if cents >= 100:
        return "Rich! Miners dream of pans like this."
    if cents >= 50:
        return "Good pay!"
    if cents >= 20:
        return "Fair: it might pay."
    if cents >= 5:
        return "Poor: hardly worth working."
    return "Nothing much: just a colour." if cents else "Nothing at all."


class PanScene:
    def __init__(self, pan: Pan, audio, on_done: Callable[[int], None], place: str = "",
                 done_label: str = "Back to the claim", done_sound: str | None = None):
        self.pan = pan
        self.audio = audio
        self.on_done = on_done
        self.place = place
        self.done_sound = done_sound
        self.swirl = 0.0                 # turns a second (+ one way, - the other)
        self.last_angle: float | None = None
        self.keys: set[int] = set()
        self.t = 0.0
        self.sounded = False
        self.done_button = w.Button((W // 2 - 140, 560, 280, 54), done_label, self.finish,
                                    size=22, key="pan:done")
        self.back = self.make_back()

    @property
    def buttons(self) -> list[w.Button]:
        return [self.done_button] if self.pan.done else []

    def finish(self) -> None:
        self.on_done(self.pan.result())

    def click(self, pos) -> bool:
        """True: the scene used the click (False on a button: the app clicks it)."""
        return not any(b.rect.collidepoint(pos) for b in self.buttons)

    def key(self, e: pygame.event.Event) -> None:
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.keys.add(e.key)
        elif e.type == pygame.KEYUP:
            self.keys.discard(e.key)

    def step(self, dt: float, mouse=(0, 0), pressed: bool = False) -> None:
        self.t += dt
        if self.pan.done:
            if not self.sounded and self.audio and self.done_sound and self.pan.result():
                self.audio.play(self.done_sound)
            self.sounded = True
            return
        target = 0.0
        if self.keys:
            target = KEY_SWIRL * (1 if pygame.K_RIGHT in self.keys else -1)
            self.last_angle = None
        elif pressed:
            dx, dy = mouse[0] - CENTRE[0], mouse[1] - CENTRE[1]
            if math.hypot(dx, dy) > 25:
                a = math.atan2(dy, dx)
                if self.last_angle is not None and dt > 0:
                    d = (a - self.last_angle + math.pi) % (2 * math.pi) - math.pi
                    target = d / (2 * math.pi) / dt
                self.last_angle = a
        else:
            self.last_angle = None
        k = min(1.0, dt * 6)                               # smooth the hand's wobbles
        self.swirl += (target - self.swirl) * k
        self.pan.step(dt, self.swirl)

    # ---- drawing ----------------------------------------------------------------------------
    def make_back(self) -> pygame.Surface:
        s = pygame.Surface((W, H))
        for y in range(H):                                 # a gravel bar by the creek
            t = y / H
            s.fill((int(116 + 30 * t), int(104 + 22 * t), int(86 + 12 * t)), (0, y, W, 1))
        rng = random.Random(3)
        for _ in range(500):
            x, y, r = rng.randrange(W), rng.randrange(H), rng.randint(2, 7)
            c = rng.randint(80, 150)
            pygame.draw.circle(s, (c, c - 8, c - 20), (x, y), r)
        cx, cy = CENTRE
        pygame.draw.circle(s, (40, 36, 34), (cx + 8, cy + 12), RADIUS + 26)        # shadow
        pygame.draw.circle(s, (92, 84, 76), CENTRE, RADIUS + 22)                   # the rim
        pygame.draw.circle(s, (120, 110, 100), CENTRE, RADIUS + 22, 4)
        pygame.draw.circle(s, (66, 60, 56), CENTRE, RADIUS)                        # the bottom
        pygame.draw.circle(s, (74, 68, 62), CENTRE, RADIUS - 70, 2)
        return s

    def draw(self, surf: pygame.Surface) -> None:
        surf.blit(self.back, (0, 0))
        cx, cy = CENTRE
        spin = self.t * self.swirl * 2 * math.pi
        for b in self.pan.bits:
            if not b.in_pan or b.gold:
                continue
            x = cx + math.cos(b.angle) * b.r * (RADIUS - 6)
            y = cy + math.sin(b.angle) * b.r * (RADIUS - 6)
            c = int(110 + 60 * (b.weight - 0.8))
            pygame.draw.circle(surf, (c, c - 10, c - 26), (int(x), int(y)), 3 + int(b.weight * 2))
        for b in self.pan.bits:                                       # gold on top: it sinks
            if b.gold and b.in_pan:
                x = cx + math.cos(b.angle) * b.r * (RADIUS - 6)
                y = cy + math.sin(b.angle) * b.r * (RADIUS - 6)
                pygame.draw.circle(surf, (246, 204, 64), (int(x), int(y)), 3 + int(b.weight))
                pygame.draw.circle(surf, (255, 246, 190), (int(x) - 1, int(y) - 1), 1)
        for k in range(3):                                            # the water swirling
            a = spin + k * 2.1
            r = RADIUS - 30 - k * 50
            rect = pygame.Rect(cx - r, cy - r, 2 * r, 2 * r)
            pygame.draw.arc(surf, (170, 190, 200), rect, a, a + 1.2, 2)
        w.text(surf, "Panning for gold" + (f": {self.place}" if self.place else ""),
               (W // 2, 14), 26, (250, 242, 220), bold=True, center=True)
        if self.pan.done:
            cents = self.pan.result()
            panel = pygame.Rect(W // 2 - 300, 470, 600, 160)
            w.panel(surf, panel, (250, 242, 220))
            w.text(surf, f"{cents} cents to the pan", (W // 2, 486), 30, w.ACCENT, bold=True,
                   center=True)
            w.text(surf, verdict(cents), (W // 2, 526), 20, center=True)
            return
        left = round(self.pan.gravel_left * 100)
        w.text(surf, f"Gravel left in the pan: {left}%", (W // 2, 52), 20, (250, 242, 220),
               center=True)
        w.text(surf, "Hold the mouse button and move it round and round the pan "
               "(or hold the left or right arrow key).", (W // 2, 596), 18, (250, 242, 220),
               center=True)
        self.draw_meter(surf)

    def draw_meter(self, surf: pygame.Surface) -> None:
        m = METER
        def x_at(v):
            return m.x + int(m.w * min(v, METER_MAX) / METER_MAX)
        pygame.draw.rect(surf, (90, 90, 90), (m.x, m.y, x_at(GOOD) - m.x, m.h))
        pygame.draw.rect(surf, (80, 150, 80), (x_at(GOOD), m.y, x_at(TOO_FAST) - x_at(GOOD), m.h))
        pygame.draw.rect(surf, (180, 70, 60), (x_at(TOO_FAST), m.y, m.right - x_at(TOO_FAST), m.h))
        pygame.draw.rect(surf, (30, 26, 22), m, 2)
        x = x_at(abs(self.swirl))
        pygame.draw.polygon(surf, (250, 242, 220), [(x, m.y - 2), (x - 8, m.y - 14), (x + 8, m.y - 14)])
        for label, v in (("too slow", GOOD / 2), ("good", (GOOD + TOO_FAST) / 2),
                         ("too fast!", (TOO_FAST + METER_MAX) / 2)):
            w.text(surf, label, (x_at(v), m.bottom + 4), 16, (250, 242, 220), center=True)
