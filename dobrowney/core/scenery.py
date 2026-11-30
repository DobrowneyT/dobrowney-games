"""Moving scenery for any game: layers that scroll for ever, rain and snow, day and night.

Everything is drawn once into surfaces; a frame only blits them, so it stays light on an
old laptop (no scaling while playing).

    hills = Layer(picture, speed=0.2)      # far things move slowly, near things fast
    hills.draw(surf, rect, y, travelled)   # `travelled`: how far the scene has moved
    sky = Sky(rect); sky.update(dt); sky.draw(surf)          # a slow day and night
    weather = Weather(rect, "snow"); weather.update(dt, wind); weather.draw(surf)
"""
from __future__ import annotations

import math
import random

import pygame


class Layer:
    """A picture repeated side by side for ever. Every other copy is mirrored, so the
    joins always match (no seams)."""

    def __init__(self, img: pygame.Surface, speed: float):
        w, h = img.get_size()
        self.tile = pygame.Surface((w * 2, h), pygame.SRCALPHA)
        self.tile.blit(img, (0, 0))
        self.tile.blit(pygame.transform.flip(img, True, False), (w, 0))
        self.speed = speed

    def draw(self, surf: pygame.Surface, rect: pygame.Rect, y: int, travelled: float) -> None:
        tw = self.tile.get_width()
        x = -int(travelled * self.speed) % tw
        clip = surf.get_clip()
        surf.set_clip(rect)
        for dx in (x - tw, x, x + tw):
            if dx < rect.w and dx + tw > 0:
                surf.blit(self.tile, (rect.x + dx, rect.y + y))
        surf.set_clip(clip)


class Sky:
    """A slow day and night: a night tint fades in and out, with stars when it's dark."""

    CYCLE = 90.0          # seconds for a whole day and night

    def __init__(self, rect: pygame.Rect, seed: int = 5):
        self.rect = pygame.Rect(rect)
        self.t = self.CYCLE * 0.1                     # start in the morning
        rng = random.Random(seed)
        self.stars = [(rng.randrange(self.rect.w), rng.randrange(int(self.rect.h * 0.45)),
                       rng.choice((1, 1, 2))) for _ in range(70)]
        self.veil = pygame.Surface(self.rect.size, pygame.SRCALPHA)

    def update(self, dt: float) -> None:
        self.t = (self.t + dt) % self.CYCLE

    @property
    def night(self) -> float:
        """0 in the middle of the day, 1 in the middle of the night."""
        return max(0.0, -math.cos(self.t / self.CYCLE * 2 * math.pi) * 1.4 - 0.4) / 1.0

    def draw(self, surf: pygame.Surface) -> None:
        n = min(1.0, self.night)
        if n <= 0:
            return
        self.veil.fill((20, 28, 60, int(130 * n)))
        surf.blit(self.veil, self.rect)
        if n > 0.45:
            a = int(255 * min(1, (n - 0.45) * 2))
            for x, y, r in self.stars:
                pygame.draw.circle(surf, (255, 252, 220, a) if a < 255 else (255, 252, 220),
                                   (self.rect.x + x, self.rect.y + y), r)


class Weather:
    """Rain or snow falling across `rect` (or nothing for "clear")."""

    def __init__(self, rect: pygame.Rect, kind: str = "clear", seed: int = 9):
        self.rect = pygame.Rect(rect)
        self.rng = random.Random(seed)
        self.kind = ""
        self.drops: list[list[float]] = []
        self.set(kind)

    def set(self, kind: str) -> None:
        if kind == self.kind:
            return
        self.kind = kind
        n = {"rain": 140, "snow": 110}.get(kind, 0)
        self.drops = [[self.rng.uniform(0, self.rect.w), self.rng.uniform(0, self.rect.h),
                       self.rng.uniform(0.6, 1.2)] for _ in range(n)]

    def update(self, dt: float, wind: float = 0.0) -> None:
        fall = 520 if self.kind == "rain" else 60
        for d in self.drops:
            d[1] += fall * d[2] * dt
            d[0] += (wind * 0.4 - (40 if self.kind == "rain" else 0)) * dt * d[2]
            if self.kind == "snow":
                d[0] += math.sin(d[1] / 30 + d[2] * 9) * 12 * dt
            if d[1] > self.rect.h:
                d[1] -= self.rect.h
                d[0] = self.rng.uniform(0, self.rect.w)
            d[0] %= self.rect.w

    def draw(self, surf: pygame.Surface) -> None:
        x0, y0 = self.rect.topleft
        for x, y, s in self.drops:
            if self.kind == "rain":
                pygame.draw.line(surf, (190, 200, 214), (x0 + x, y0 + y), (x0 + x - 4, y0 + y + 12 * s), 1)
            else:
                pygame.draw.circle(surf, (250, 250, 252), (int(x0 + x), int(y0 + y)), 1 + int(s > 1))
