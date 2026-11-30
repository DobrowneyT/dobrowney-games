"""The moving picture of the journey, shown where the map is while the party travels:
the train on the prairie, the steamer up the coast, the sternwheeler, the party rowing,
walking with packs and horses, climbing a pass, or snowed in at a cabin with smoke.

Drawn in code, once (core/scenery.py scrolls the layers); a frame only blits. It moves
when the party moves (the same moment the travel sounds play).
"""
from __future__ import annotations

import math
import random

import pygame

from .. import engine, world
from ..state import Game
from dobrowney.core import widgets as w
from dobrowney.core.hunt_scene import build_land, draw_animal
from dobrowney.core.hunting import HORIZON, Species
from dobrowney.core.scenery import Layer, Sky, Weather

WATER_Y = 380
SPEED = {"train": 260, "steamer": 120, "riverboat": 90, "rowing": 60, "walk": 45,
         "climb": 24, "cabin": 0}
COATS = [(120, 60, 50), (60, 80, 110), (90, 100, 60), (110, 90, 60), (80, 60, 90)]
SKIN = (222, 184, 150)
INK = (46, 36, 30)


def scene_kind(g: Game) -> str | None:
    """Which picture fits now (None: show the map)."""
    if g.over:
        return None
    leg = g.current_leg()
    if leg is None:
        legs = world.legs_from(g.place or "")
        if legs and all(engine.mode_now(g, l) is None for l in legs):
            return "cabin"                            # every way on is iced in: waiting
        return None
    mode = engine.mode_now(g, leg) or leg.mode
    return {world.TRAIN: "train", world.STEAMER: "steamer", world.RIVERBOAT: "riverboat",
            world.BOAT: "rowing", world.UPRIVER: "rowing", world.PASS: "climb",
            world.TRAIL: "walk"}[mode]


# ---- the sprites ---------------------------------------------------------------------------
def person(frame: int, coat, pack: bool = True) -> pygame.Surface:
    s = pygame.Surface((40, 78), pygame.SRCALPHA)
    swing = math.sin(frame * math.pi / 2) * 7
    for dx in (swing, -swing):                                  # legs
        pygame.draw.line(s, INK, (20, 46), (20 + dx, 74), 5)
    if pack:
        pygame.draw.rect(s, (120, 104, 80), (4, 22, 13, 24), border_radius=3)
    pygame.draw.rect(s, coat, (13, 22, 16, 28), border_radius=5)
    pygame.draw.line(s, coat, (24, 28), (28 - swing * 0.5, 44), 4)   # an arm swinging
    pygame.draw.circle(s, SKIN, (22, 14), 7)
    pygame.draw.ellipse(s, INK, (12, 4, 21, 7))                       # a hat
    pygame.draw.rect(s, INK, (16, 0, 12, 7), border_radius=2)
    return s


def train(frame: int) -> pygame.Surface:
    s = pygame.Surface((600, 160), pygame.SRCALPHA)
    for i, x in enumerate((20, 190)):                                 # two coaches
        pygame.draw.rect(s, (110, 60, 44), (x, 52, 160, 70), border_radius=6)
        pygame.draw.rect(s, (70, 40, 30), (x - 4, 46, 168, 10), border_radius=4)
        for k in range(5):
            pygame.draw.rect(s, (238, 214, 150), (x + 10 + k * 30, 66, 18, 22), border_radius=3)
        for wx in (x + 30, x + 130):
            wheel(s, wx, 128, 15, frame)
    pygame.draw.rect(s, (40, 40, 44), (362, 86, 70, 36))             # the tender
    pygame.draw.rect(s, (30, 30, 32), (360, 80, 74, 10))
    for wx in (380, 414):
        wheel(s, wx, 128, 14, frame)
    pygame.draw.rect(s, (36, 36, 40), (440, 70, 64, 56), border_radius=4)   # the cab
    pygame.draw.rect(s, (238, 214, 150), (452, 78, 22, 20))
    pygame.draw.rect(s, (20, 20, 22), (434, 62, 76, 10))
    pygame.draw.rect(s, (46, 46, 50), (500, 84, 84, 40), border_radius=18)  # the boiler
    pygame.draw.rect(s, (24, 24, 26), (548, 52, 16, 36))                    # the stack
    pygame.draw.rect(s, (24, 24, 26), (542, 44, 28, 12), border_radius=3)
    pygame.draw.circle(s, (170, 140, 60), (526, 82), 8)                     # the bell
    pygame.draw.polygon(s, (120, 40, 34), [(584, 104), (600, 136), (570, 136)])  # cowcatcher
    for wx in (470, 520, 560):
        wheel(s, wx, 126, 18 if wx == 520 else 14, frame)
    return s


def wheel(s, x, y, r, frame):
    pygame.draw.circle(s, (30, 30, 30), (x, y), r)
    pygame.draw.circle(s, (120, 110, 96), (x, y), r - 4, 2)
    a = frame * math.pi / 4
    for k in range(4):
        ang = a + k * math.pi / 4
        pygame.draw.line(s, (120, 110, 96), (x - math.cos(ang) * (r - 4), y - math.sin(ang) * (r - 4)),
                         (x + math.cos(ang) * (r - 4), y + math.sin(ang) * (r - 4)), 2)


def steamer(frame: int) -> pygame.Surface:
    s = pygame.Surface((420, 190), pygame.SRCALPHA)
    pygame.draw.polygon(s, (40, 36, 38), [(10, 120), (410, 120), (380, 170), (40, 170)])
    pygame.draw.line(s, (150, 40, 34), (24, 150), (396, 150), 5)
    pygame.draw.rect(s, (236, 232, 220), (80, 92, 250, 30))
    pygame.draw.rect(s, (236, 232, 220), (130, 70, 150, 24))
    for k in range(9):
        pygame.draw.circle(s, (60, 70, 80), (96 + k * 26, 106), 4)
    for x in (170, 230):                                              # two funnels
        pygame.draw.rect(s, (30, 30, 30), (x, 20, 22, 52))
        pygame.draw.rect(s, (170, 50, 40), (x, 30, 22, 10))
    pygame.draw.line(s, INK, (60, 120), (60, 30), 3)                  # masts
    pygame.draw.line(s, INK, (360, 120), (360, 40), 3)
    return s


def riverboat(frame: int) -> pygame.Surface:
    s = pygame.Surface((360, 200), pygame.SRCALPHA)
    pygame.draw.rect(s, (236, 232, 222), (70, 120, 270, 34))
    pygame.draw.rect(s, (236, 232, 222), (100, 86, 200, 32))
    pygame.draw.rect(s, (236, 232, 222), (210, 62, 60, 24))           # the pilot house
    pygame.draw.rect(s, (40, 40, 40), (180, 8, 16, 80))               # the tall stack
    for k in range(8):
        pygame.draw.rect(s, (60, 70, 80), (110 + k * 24, 94, 12, 14))
    pygame.draw.polygon(s, (90, 70, 56), [(60, 152), (345, 152), (330, 164), (70, 164)])
    cx, cy = 46, 140                                                    # the paddle wheel
    pygame.draw.circle(s, (150, 50, 40), (cx, cy), 38, 4)
    for k in range(8):
        a = frame * math.pi / 8 + k * math.pi / 4
        pygame.draw.line(s, (150, 50, 40), (cx, cy), (cx + math.cos(a) * 38, cy + math.sin(a) * 38), 5)
    return s


def rowboat(frame: int, n: int) -> pygame.Surface:
    s = pygame.Surface((300, 120), pygame.SRCALPHA)
    pygame.draw.polygon(s, (120, 86, 52), [(10, 70), (290, 64), (262, 100), (36, 100)])
    pygame.draw.line(s, (90, 64, 40), (24, 80), (276, 76), 3)
    for i in range(min(n, 5)):
        x = 60 + i * 46
        body = pygame.Rect(x - 8, 40, 18, 30)
        pygame.draw.rect(s, COATS[i % len(COATS)], body, border_radius=5)
        pygame.draw.circle(s, SKIN, (x + 1, 32), 7)
        pygame.draw.ellipse(s, INK, (x - 9, 22, 21, 7))
        a = (0.5 if frame % 2 else -0.3)                               # pulling on the oars
        pygame.draw.line(s, (150, 120, 80), (x, 58), (x - 30 * math.cos(a), 100 + 14 * math.sin(a)), 4)
    return s


def cabin(lit: bool) -> pygame.Surface:
    s = pygame.Surface((300, 240), pygame.SRCALPHA)
    for k in range(9):                                                 # the log walls
        pygame.draw.rect(s, (110, 80, 52) if k % 2 else (96, 70, 46), (30, 120 + k * 12, 240, 12),
                         border_radius=6)
    pygame.draw.polygon(s, (246, 246, 250), [(10, 124), (150, 50), (290, 124)])    # snow roof
    pygame.draw.polygon(s, (120, 90, 60), [(20, 126), (150, 60), (280, 126)], 3)
    pygame.draw.rect(s, (80, 70, 66), (200, 40, 24, 60))                           # chimney
    pygame.draw.rect(s, (60, 46, 34), (130, 160, 40, 70))                          # door
    pygame.draw.rect(s, (250, 214, 120) if lit else (90, 100, 110), (60, 150, 40, 32))
    pygame.draw.rect(s, (60, 46, 34), (60, 150, 40, 32), 3)
    pygame.draw.rect(s, (130, 110, 90), (196, 196, 70, 30))                        # firewood
    return s


# where smoke comes out: x from the middle of the scene, y from its top
SMOKE = {"train": [(256, 422)], "steamer": [(-29, 268), (31, 268)], "riverboat": [(8, 226)],
         "cabin": [(62, 340)]}
LAND_Y = 520                    # where the feet, wheels and cabin stand


def slope_y(x: float, w: int) -> float:
    """How far up the pass is at `x` (0 at the left edge)."""
    return x * 210 / w - 36


HORSE = Species("horse", "horse", "horses", (0, 0), 0, (150, 120))
DOG = Species("dog", "dog", "dogs", (0, 0), 0, (70, 46))


# ---- the scene -------------------------------------------------------------------------------
class TravelScene:
    def __init__(self, rect: pygame.Rect):
        self.rect = pygame.Rect(rect)
        self.sky = Sky(self.rect)
        self.weather = Weather(self.rect)
        self.travelled = 0.0
        self.speed = 0.0
        self.frame_t = 0.0
        self.key = None
        self.puffs: list[list[float]] = []
        self.puff_cache: dict[tuple[int, int], pygame.Surface] = {}
        self.rng = random.Random(4)

    # -- built once per kind of scene
    def build(self, g: Game, kind: str) -> None:
        habitat = engine.hunt_habitat(g)
        winter = world.is_winter(g.day)
        self.kind, self.winter = kind, winter
        sky, far, mid, ground = build_land(habitat if kind != "steamer" else "mountains", winter,
                                           seed=len(kind))
        self.sky_img = sky
        self.far = Layer(far, 0.12)
        self.mid = Layer(mid, 0.35)
        self.ground = Layer(ground, 1.0)
        self.water = Layer(self.make_water(winter), 1.0) if kind in ("steamer", "riverboat", "rowing") else None
        n = max(1, len(g.living))
        if kind == "train":
            self.sprites = [train(f) for f in range(4)]
        elif kind == "steamer":                     # rocking gently: a few tilts, drawn once
            ship = steamer(0)
            self.sprites = [pygame.transform.rotate(ship, a) for a in (-1.5, -0.75, 0, 0.75, 1.5)]
        elif kind == "riverboat":
            self.sprites = [riverboat(f) for f in range(4)]
        elif kind == "rowing":
            self.sprites = [rowboat(f, n) for f in range(2)]
        elif kind == "cabin":
            self.sprites = [cabin(False), cabin(True)]
        else:
            self.walkers = [[person(f, COATS[i % len(COATS)]) for f in range(4)] for i in range(n)]
            self.horses = [[draw_animal(HORSE, f, 0.8, winter) for f in range(4)]
                           for _ in range(min(3, g.supplies["horses"]))]
            self.dog = [draw_animal(DOG, f, 0.9, winter) for f in range(4)] if g.flag("dog") else []

    def make_water(self, winter: bool) -> pygame.Surface:
        h = self.rect.h - WATER_Y
        s = pygame.Surface((self.rect.w, h), pygame.SRCALPHA)
        top, bottom = ((150, 176, 186), (70, 100, 116)) if not winter else ((210, 222, 230), (160, 180, 196))
        for y in range(h):
            k = y / h
            s.fill(tuple(int(a + (b - a) * k) for a, b in zip(top, bottom)), (0, y, self.rect.w, 1))
        rng = random.Random(8)
        for _ in range(90):
            y = rng.randint(4, h - 4)
            x = rng.randint(0, self.rect.w)
            ln = rng.randint(10, 40 + y // 3)
            pygame.draw.line(s, (196, 214, 222), (x, y), (x + ln, y), 1 + (y > h * 0.6))
        return s

    def prepare(self, g: Game) -> str:
        """Build the pictures again if the scene has changed (a new kind, season, party)."""
        kind = scene_kind(g) or "walk"
        key = (kind, engine.hunt_habitat(g), world.is_winter(g.day), len(g.living),
               min(3, g.supplies["horses"]), g.flag("dog"))
        if key != self.key:
            self.key = key
            self.build(g, kind)
        return kind

    # -- every frame
    def update(self, g: Game, dt: float, moving: bool) -> None:
        kind = self.prepare(g)
        target = SPEED[kind] if moving else 0.0
        self.speed += (target - self.speed) * min(1.0, dt * 2.5)         # ease in and out
        self.travelled += self.speed * dt
        self.frame_t += dt * (self.speed / max(SPEED[kind], 1)) * 6
        self.sky.update(dt)
        self.weather.set(g.weather if kind != "cabin" else "snow")
        self.weather.update(dt, wind=-self.speed)
        self.smoke(dt)

    def smoke(self, dt: float) -> None:
        stacks = SMOKE.get(self.kind)                        # chimney tops, where the sprites stand
        if stacks and (self.speed > 5 or self.kind == "cabin") and self.rng.random() < dt * 8:
            x, y = self.rng.choice(stacks)
            self.puffs.append([self.rect.w / 2 + x, y, 6.0, 0.0])
        for p in self.puffs:
            p[0] -= (self.speed * 0.6 + 12) * dt
            p[1] -= 26 * dt
            p[2] += 9 * dt
            p[3] += dt
        self.puffs = [p for p in self.puffs if p[3] < 3.5]

    def puff(self, rad: int, fade: int) -> pygame.Surface:
        """A round puff of smoke, drawn once for each size and shade."""
        img = self.puff_cache.get((rad, fade))
        if img is None:
            img = pygame.Surface((rad * 2, rad * 2), pygame.SRCALPHA)
            pygame.draw.circle(img, (200, 200, 204, 15 * fade), (rad, rad), rad)
            self.puff_cache[(rad, fade)] = img
        return img

    def draw(self, surf: pygame.Surface, g: Game) -> None:
        self.prepare(g)
        r = self.rect
        clip = surf.get_clip()
        surf.set_clip(r)
        surf.blit(self.sky_img, r.topleft, (0, 0, r.w, self.sky_img.get_height()))
        f = int(self.frame_t) % 4
        if self.kind in ("steamer", "riverboat", "rowing"):
            self.draw_water_scene(surf, f)
        else:
            self.draw_land_scene(surf, f)
        for x, y, rad, age in self.puffs:
            puff = self.puff(int(rad), int(10 * (1 - age / 3.5)))
            surf.blit(puff, (r.x + x - rad, r.y + y - rad))
        self.weather.draw(surf)
        self.sky.draw(surf)
        surf.set_clip(clip)
        pygame.draw.rect(surf, w.EDGE, r, 2, border_radius=6)

    def draw_land_scene(self, surf, f):
        r = self.rect
        self.far.draw(surf, r, 0, self.travelled)
        self.mid.draw(surf, r, HORIZON - 190, self.travelled)
        self.ground.draw(surf, r, HORIZON, self.travelled)
        base = r.y + LAND_Y
        if self.kind == "train":
            for y, c in ((base + 10, (90, 80, 70)), (base + 2, (70, 60, 50))):
                pygame.draw.line(surf, c, (r.x, y), (r.right, y), 4)
            off = -int(self.travelled) % 40
            for x in range(r.x - 40 + off, r.right, 40):              # the ties slide by
                pygame.draw.rect(surf, (96, 76, 56), (x, base + 12, 26, 6))
            img = self.sprites[f]
            surf.blit(img, (r.centerx - img.get_width() // 2, base - img.get_height() + 20))
        elif self.kind == "cabin":
            img = self.sprites[1 if self.sky.night > 0.3 else 0]
            surf.blit(img, (r.centerx - img.get_width() // 2, base - img.get_height() + 20))
        else:
            if self.kind == "climb":                                   # a steep pass
                pygame.draw.polygon(surf, (236, 236, 240) if self.winter else (150, 140, 120),
                                    [(r.x, base + 40), (r.right, base - 170), (r.right, r.bottom), (r.x, r.bottom)])
            climb = self.kind == "climb"
            x = r.centerx + 120                                         # the leader's left edge
            for i, frames in enumerate(self.walkers):
                img = frames[(f + i) % 4]
                y = base - img.get_height() + 10
                if climb:
                    y -= slope_y(x + img.get_width() / 2 - r.x, r.w)
                surf.blit(img, (x, y))
                x -= 58
            x -= 40
            for frames in self.horses + ([self.dog] if self.dog else []):
                img = frames[f]
                x -= img.get_width()
                y = base - img.get_height() + 12
                if climb:
                    y -= slope_y(x + img.get_width() / 2 - r.x, r.w)
                surf.blit(img, (x, y))
                x -= 10

    def draw_water_scene(self, surf, f):
        r = self.rect
        if self.kind == "steamer":
            self.far.draw(surf, r, WATER_Y - 370 + 20, self.travelled * 0.5)
        else:
            self.far.draw(surf, r, WATER_Y - 370, self.travelled)
            self.mid.draw(surf, r, WATER_Y - 205, self.travelled)
        self.water.draw(surf, r, WATER_Y, self.travelled * 1.4)
        bob = math.sin(self.frame_t * 0.7) * 3
        if self.kind == "steamer":
            tilt = math.sin(self.frame_t * 0.5) if self.speed > 5 else 0.0
            img = self.sprites[2 + round(tilt * 2)]
        else:
            img = self.sprites[f % len(self.sprites)]
        y = r.y + WATER_Y + {"steamer": 60, "riverboat": 40, "rowing": 80}[self.kind] - img.get_height()
        surf.blit(img, (r.centerx - img.get_width() // 2, y + bob))
