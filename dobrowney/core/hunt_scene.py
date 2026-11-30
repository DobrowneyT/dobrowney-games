"""The hunting mini-game on screen, for any trail game: a wide landscape for the habitat
and season, animals drawn in code, a crosshair that follows the mouse.

    scene = HuntScene(Setup("forest", winter=False, bullets=20, carry_lb=300),
                      audio, on_done=lambda result: ...)
    scene.step(dt); scene.draw(surf); scene.click(pos)

Move the mouse to the edge of the screen (or press the arrow keys) to look around; click
to shoot. When the hunt ends a summary says what was shot and what could be carried, and
"Back to camp" calls on_done(result). Everything is drawn once at the start (landscape
layers, every animal's walking frames); a frame only blits.
"""
from __future__ import annotations

import math
import random
from typing import Callable

import pygame

from . import widgets as w
from .audio import Audio
from .hunting import (HORIZON, LANES, SPECIES, VIEW_H, VIEW_W, WORLD_W, Animal, Hunt,
                      Result, Setup, Species)

PAN_SPEED = 700         # pixels a second when the mouse is at the edge
EDGE = 90               # how close to the edge starts the looking around
FAR, MID = 0.25, 0.6    # how fast the far hills and the trees move, compared to the ground

# ---- the land ------------------------------------------------------------------------------
LOOK = {   # sky top, sky bottom, far hills, trees, ground, ground detail
    "prairie": ((168, 196, 214), (236, 226, 196), (176, 174, 150), (110, 128, 84),
                (190, 176, 112), (160, 146, 86)),
    "forest": ((160, 188, 206), (230, 224, 200), (150, 160, 160), (58, 88, 62),
               (122, 138, 86), (96, 112, 66)),
    "mountains": ((150, 180, 206), (228, 226, 214), (160, 166, 176), (64, 92, 70),
                  (134, 140, 98), (108, 112, 80)),
    "tundra": ((176, 192, 206), (232, 230, 220), (176, 176, 170), (98, 112, 84),
               (160, 154, 116), (130, 124, 92)),
}
SNOW = (240, 242, 246)


def _snowy(c, amount=0.75):
    return tuple(int(a + (b - a) * amount) for a, b in zip(c, SNOW))


def build_land(habitat: str, winter: bool, seed: int = 7):
    """The far hills, the trees and the ground, each as wide as it needs to be."""
    rng = random.Random(seed)
    sky1, sky2, hills, trees, ground, detail = LOOK[habitat]
    if winter:
        sky1, sky2 = (196, 204, 214), (232, 234, 238)
        ground, detail = _snowy(ground, 0.85), _snowy(detail, 0.6)
    sky = pygame.Surface((VIEW_W, HORIZON + 40))
    for y in range(sky.get_height()):
        t = y / sky.get_height()
        sky.fill(tuple(int(a + (b - a) * t) for a, b in zip(sky1, sky2)), (0, y, VIEW_W, 1))
    # far hills or mountains
    fw = int(VIEW_W + (WORLD_W - VIEW_W) * FAR)
    far = pygame.Surface((fw, HORIZON + 40), pygame.SRCALPHA)
    peaky = habitat in ("mountains", "forest", "tundra")
    pts, x = [(0, HORIZON + 40)], 0
    while x < fw + 120:
        top = HORIZON - (rng.randint(90, 210) if habitat == "mountains" else
                         rng.randint(40, 130) if peaky else rng.randint(10, 45))
        pts.append((x, top))
        x += rng.randint(110, 220) if peaky else rng.randint(200, 360)
    pts.append((fw + 120, HORIZON + 40))
    pygame.draw.polygon(far, hills, pts if peaky else _smooth(pts))
    if peaky:
        for (x0, y0), (x1, y1), (x2, y2) in zip(pts, pts[1:], pts[2:]):
            if y1 < HORIZON - 90 or (winter and y1 < HORIZON - 30):
                cap = 0.28
                pygame.draw.polygon(far, SNOW, [(x1, y1), (x1 + (x0 - x1) * cap, y1 + (y0 - y1) * cap),
                                                (x1 + (x2 - x1) * cap, y1 + (y2 - y1) * cap)])
    # trees
    mw = int(VIEW_W + (WORLD_W - VIEW_W) * MID)
    mid = pygame.Surface((mw, 220), pygame.SRCALPHA)
    tree_color = _snowy(trees, 0.35) if winter else trees
    count = {"prairie": 16, "forest": 120, "mountains": 80, "tundra": 30}[habitat]
    for _ in range(count):
        tx = rng.randint(0, mw)
        if habitat == "prairie":                            # bushes and the odd poplar
            r = rng.randint(14, 30)
            pygame.draw.ellipse(mid, tree_color, (tx - r, 190 - r, 2 * r, r + 10))
            continue
        h = rng.randint(60, 150) if habitat != "tundra" else rng.randint(30, 70)
        base = 200 + rng.randint(-8, 8)
        for k in range(3):
            top = base - h + k * h // 4
            half = h // 6 + k * h // 10
            c = tuple(min(255, v + k * 8) for v in tree_color)
            pygame.draw.polygon(mid, c, [(tx, top), (tx - half, top + h // 2), (tx + half, top + h // 2)])
            if winter:
                pygame.draw.polygon(mid, SNOW, [(tx, top), (tx - half // 3, top + h // 7),
                                                (tx + half // 3, top + h // 7)])
    # the ground
    gnd = pygame.Surface((WORLD_W, VIEW_H - HORIZON))
    for y in range(gnd.get_height()):
        t = y / gnd.get_height()
        gnd.fill(tuple(int(c * (0.92 + 0.12 * t)) for c in ground), (0, y, WORLD_W, 1))
    for _ in range(900):                                    # tufts, stones, drifts
        gx, gy = rng.randint(0, WORLD_W), rng.randint(10, gnd.get_height())
        size = 2 + gy // 40
        if winter:
            pygame.draw.ellipse(gnd, _snowy(detail, 0.4), (gx, gy, size * 4, size))
        elif rng.random() < 0.8:
            for k in (-1, 0, 1):
                pygame.draw.line(gnd, detail, (gx, gy), (gx + k * size, gy - size * 2), 1)
        else:
            pygame.draw.ellipse(gnd, (150, 144, 130), (gx, gy, size * 3, size * 2))
    return sky, far, mid, gnd


def _smooth(pts):
    out = [pts[0]]
    for (x0, y0), (x1, y1) in zip(pts[1:-1], pts[2:-1]):
        for i in range(8):
            t = i / 8
            s = (1 - math.cos(t * math.pi)) / 2
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * s))
    return out + pts[-2:]


# ---- the animals (drawn in code, facing right) ---------------------------------------------
COLORS = {
    "rabbit": ((150, 126, 100), (236, 230, 220)), "squirrel": ((150, 92, 56), (200, 150, 110)),
    "grouse": ((120, 100, 76), (176, 150, 120)), "fox": ((196, 98, 44), (244, 236, 222)),
    "deer": ((150, 104, 66), (226, 210, 186)), "caribou": ((128, 112, 96), (232, 226, 214)),
    "moose": ((76, 56, 40), (120, 96, 72)), "bison": ((88, 62, 42), (60, 42, 28)),
    "bear": ((52, 40, 32), (90, 72, 58)), "cougar": ((196, 156, 104), (236, 220, 196)),
    "horse": ((120, 84, 56), (160, 120, 86)), "dog": ((96, 84, 72), (206, 196, 176)),
}
WINTER_COLORS = {"rabbit": ((236, 236, 232), (250, 250, 250)),     # snowshoe hares turn white
                 "grouse": ((228, 228, 222), (246, 246, 242))}     # and ptarmigan too


# shapes of the four-legged animals, as fractions of their box (x, y, width, height)
QUAD = {
    "deer": dict(body=(0.14, 0.36, 0.62, 0.32), legs=(0.24, 0.32, 0.60, 0.68), leg_top=0.6,
                 leg_w=0.045, neck=[(0.62, 0.44), (0.70, 0.38), (0.84, 0.16), (0.90, 0.22), (0.76, 0.50)],
                 head=(0.76, 0.12, 0.20, 0.15)),
    "caribou": dict(body=(0.12, 0.38, 0.64, 0.32), legs=(0.22, 0.30, 0.60, 0.68), leg_top=0.62,
                    leg_w=0.05, neck=[(0.60, 0.46), (0.68, 0.40), (0.82, 0.22), (0.88, 0.28), (0.74, 0.52)],
                    head=(0.74, 0.18, 0.20, 0.15)),
    "moose": dict(body=(0.10, 0.30, 0.70, 0.38), hump=(0.48, 0.24, 0.30, 0.24),
                  legs=(0.20, 0.28, 0.62, 0.70), leg_top=0.6, leg_w=0.05,
                  neck=[(0.66, 0.34), (0.74, 0.30), (0.84, 0.24), (0.86, 0.36), (0.74, 0.48)],
                  head=(0.76, 0.20, 0.18, 0.16)),
    "bison": dict(body=(0.08, 0.30, 0.74, 0.44), hump=(0.44, 0.14, 0.40, 0.52),
                  legs=(0.18, 0.28, 0.62, 0.72), leg_top=0.7, leg_w=0.06, head=(0.74, 0.40, 0.22, 0.30)),
    "bear": dict(body=(0.08, 0.30, 0.74, 0.46), legs=(0.18, 0.28, 0.62, 0.72), leg_top=0.66,
                 leg_w=0.08, head=(0.72, 0.24, 0.24, 0.28)),
    "cougar": dict(body=(0.16, 0.36, 0.60, 0.30), legs=(0.24, 0.32, 0.62, 0.70), leg_top=0.6,
                   leg_w=0.05, head=(0.72, 0.26, 0.18, 0.26)),
    "fox": dict(body=(0.26, 0.40, 0.48, 0.30), legs=(0.32, 0.38, 0.62, 0.68), leg_top=0.62,
                leg_w=0.05, tail=(0.0, 0.36, 0.32, 0.24), head=(0.68, 0.28, 0.24, 0.26)),
    # not hunted, but walking with the party in the travel scenes
    "horse": dict(body=(0.14, 0.34, 0.64, 0.32), legs=(0.22, 0.30, 0.62, 0.70), leg_top=0.6,
                  leg_w=0.05, tail=(0.02, 0.34, 0.16, 0.34),
                  neck=[(0.62, 0.42), (0.70, 0.36), (0.86, 0.12), (0.92, 0.20), (0.76, 0.50)],
                  head=(0.78, 0.08, 0.22, 0.16)),
    "dog": dict(body=(0.22, 0.38, 0.52, 0.30), legs=(0.30, 0.36, 0.62, 0.68), leg_top=0.6,
                leg_w=0.06, tail=(0.06, 0.30, 0.20, 0.14), head=(0.68, 0.24, 0.26, 0.28)),
}


def draw_animal(sp: Species, frame: int, scale: float, winter: bool) -> pygame.Surface:
    w_, h_ = sp.size
    W, H = max(4, int(w_ * scale)), max(4, int(h_ * scale))
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    body, light = (WINTER_COLORS if winter and sp.key in WINTER_COLORS else COLORS)[sp.key]
    dark = tuple(int(c * 0.6) for c in body)
    swing = math.sin(frame * math.pi / 2)
    lw = max(1, int(3 * scale))

    def E(x, y, ww, hh, c=body):
        pygame.draw.ellipse(s, c, (x * W, y * H, ww * W, hh * H))

    def leg(x, y0, length, phase):
        dx = swing * 0.05 * (1 if phase else -1)
        pygame.draw.line(s, dark, (x * W, y0 * H), ((x + dx) * W, (y0 + length) * H), lw)

    k = sp.key
    if k == "rabbit":
        hop = abs(swing) * 0.12
        E(0.15, 0.40 - hop, 0.62, 0.45)
        E(0.62, 0.25 - hop, 0.30, 0.30)
        E(0.66, -0.05 - hop, 0.09, 0.38); E(0.76, -0.02 - hop, 0.09, 0.36)
        E(0.05, 0.45 - hop, 0.16, 0.16, light)
        E(0.20, 0.78 - hop, 0.30, 0.18, dark)
    elif k == "squirrel":
        E(0.30, 0.42, 0.45, 0.40)
        E(0.66, 0.30, 0.26, 0.28)
        pygame.draw.arc(s, body, (0.0, 0.0, W * 0.45, H * 0.95), 0.6, 4.0, max(2, int(9 * scale)))
        leg(0.40, 0.75, 0.22, 0); leg(0.62, 0.75, 0.22, 1)
    elif k == "grouse":
        E(0.10, 0.30, 0.70, 0.52)
        E(0.62, 0.12, 0.28, 0.30)
        pygame.draw.polygon(s, dark, [(0.85 * W, 0.24 * H), (W, 0.30 * H), (0.85 * W, 0.34 * H)])
        E(0.0, 0.25, 0.25, 0.35, dark)
        leg(0.40, 0.80, 0.20, 0); leg(0.55, 0.80, 0.20, 1)
    else:                                            # four legs
        antler = (214, 196, 156)
        L = QUAD[k]
        lw = max(2, int(W * L["leg_w"]))
        for i, x in enumerate(L["legs"]):
            dx = swing * 0.04 * (1 if i % 2 else -1)
            pygame.draw.line(s, dark, (x * W, L["leg_top"] * H), ((x + dx) * W, 0.98 * H), lw)
        if "tail" in L:
            E(*L["tail"])
            if k == "fox":
                E(L["tail"][0], L["tail"][1] + 0.04, 0.08, 0.12, light)
        if k == "cougar":
            pygame.draw.arc(s, body, (0.0, 0.30 * H, 0.36 * W, 0.60 * H), 1.7, 3.6, max(2, lw))
        E(*L["body"])
        if "hump" in L:
            E(*L["hump"], dark)
        if "neck" in L:
            pygame.draw.polygon(s, body, [(x * W, y * H) for x, y in L["neck"]])
        if k == "caribou":
            E(0.66, 0.22, 0.14, 0.24, light)        # the pale neck
        hx, hy, hw, hh = L["head"]
        E(hx, hy, hw, hh, dark if k == "bison" else body)
        if k == "moose":
            E(hx + hw - 0.04, hy + 0.06, 0.10, 0.10)          # the long nose
            E(0.56, 0.02, 0.22, 0.10, antler); E(0.80, 0.0, 0.18, 0.10, antler)
            pygame.draw.line(s, antler, (0.74 * W, 0.10 * H), (0.84 * W, hy * H + 2), lw // 2 + 1)
        if k in ("deer", "caribou"):
            big = 1.5 if k == "caribou" else 1.0
            aw = max(1, lw // 2)
            for side in (-1, 1):
                bx, by = (hx + hw * 0.45 + side * 0.03) * W, (hy + 0.02) * H
                tip = (bx + side * 0.10 * W * big, (hy - 0.20 * big) * H)
                pygame.draw.line(s, antler, (bx, by), tip, aw)
                pygame.draw.line(s, antler, ((bx + tip[0]) / 2, (by + tip[1]) / 2),
                                 ((bx + tip[0]) / 2 + 0.05 * W, (hy - 0.12 * big) * H), aw)
        if k == "bison":
            pygame.draw.line(s, light, ((hx + 0.04) * W, (hy + 0.04) * H), ((hx + 0.02) * W, (hy - 0.04) * H), lw // 2 + 1)
        if k in ("bear", "cougar"):
            E(hx + 0.02, hy - 0.05, 0.07, 0.10); E(hx + hw - 0.09, hy - 0.05, 0.07, 0.10)
        if k == "fox":
            for ex in (hx + 0.03, hx + hw - 0.09):
                pygame.draw.polygon(s, body, [(ex * W, hy * H + 2), ((ex + 0.03) * W, (hy - 0.14) * H),
                                              ((ex + 0.07) * W, hy * H + 2)])
            E(hx + hw * 0.55, hy + hh * 0.5, hw * 0.45, hh * 0.35, light)
        if k == "deer":
            E(0.08, 0.36, 0.08, 0.12, light)        # the white tail
        eye = (hx + hw * 0.7) * W, (hy + hh * 0.35) * H
        pygame.draw.circle(s, (30, 24, 20), eye, max(1, int(2 * scale)))
    return s


# ---- the scene --------------------------------------------------------------------------------
class HuntScene:
    def __init__(self, setup: Setup, audio: Audio | None, on_done: Callable[[Result], None],
                 rng: random.Random | None = None, place: str = ""):
        self.hunt = Hunt(setup, rng)
        self.audio = audio
        self.on_done = on_done
        self.place = place
        self.view_x = (WORLD_W - VIEW_W) / 2
        self.keys = 0                           # -1 / +1 while an arrow key is held
        self.sky, self.far, self.mid, self.ground = build_land(setup.habitat, setup.winter)
        self.frames: dict[tuple, pygame.Surface] = {}
        for key, _ in self.hunt.choices:
            sp = SPECIES[key]
            for lane, (_, scale) in enumerate(LANES):
                for f in range(4):
                    img = draw_animal(sp, f, scale, setup.winter)
                    self.frames[(key, lane, f, 1)] = img
                    self.frames[(key, lane, f, -1)] = pygame.transform.flip(img, True, False)
        self.floaters: list[list] = []          # [text, world x, y, age]
        self.puffs: list[list] = []             # [world x, y, age]
        self.mouse = (VIEW_W // 2, VIEW_H // 2)
        self.done_button = w.Button((VIEW_W // 2 - 130, 520, 260, 54), "Back to camp",
                                    self.finish, size=22, key="hunt:done")
        self.stop_button = w.Button((VIEW_W - 230, VIEW_H - 64, 210, 46), "Back to camp",
                                    self.hunt.stop, size=19, key="hunt:stop")

    @property
    def buttons(self) -> list[w.Button]:
        return [self.done_button] if self.hunt.over else [self.stop_button]

    def finish(self) -> None:
        self.on_done(self.hunt.result())

    # ---- input ---------------------------------------------------------------------------
    def to_world(self, pos) -> tuple[float, float]:
        return pos[0] + self.view_x, pos[1]

    def click(self, pos) -> bool:
        """A click on the landscape is a shot (buttons are the caller's)."""
        if self.hunt.over or any(b.rect.collidepoint(pos) for b in self.buttons):
            return False
        if self.hunt.bullets <= 0:
            return True
        wx, wy = self.to_world(pos)
        shot = self.hunt.shoot(wx, wy)
        if self.audio:
            self.audio.play("shot", 0.8)
        if shot.down:
            self.floaters.append([f"+{shot.lb} lb", wx, wy - 30, 0.0])
        elif not shot.animal:
            self.puffs.append([wx, max(wy, HORIZON + 10), 0.0])
        return True

    def key(self, e: pygame.event.Event) -> None:
        if e.type in (pygame.KEYDOWN, pygame.KEYUP) and e.key in (pygame.K_LEFT, pygame.K_RIGHT,
                                                                   pygame.K_a, pygame.K_d):
            d = -1 if e.key in (pygame.K_LEFT, pygame.K_a) else 1
            self.keys = d if e.type == pygame.KEYDOWN else 0

    # ---- time ------------------------------------------------------------------------------
    def step(self, dt: float, mouse=None) -> None:
        dt = min(dt, 0.1)
        if mouse is not None:
            self.mouse = mouse
        if not self.hunt.over:
            pan = self.keys
            if self.mouse[0] < EDGE and self.mouse[1] > 80:
                pan = -1
            elif self.mouse[0] > VIEW_W - EDGE and self.mouse[1] > 80:
                pan = 1
            self.view_x = max(0.0, min(WORLD_W - VIEW_W, self.view_x + pan * PAN_SPEED * dt))
        self.hunt.update(dt, self.view_x)
        for f in self.floaters:
            f[3] += dt
            f[2] -= 30 * dt
        self.floaters = [f for f in self.floaters if f[3] < 1.5]
        for p in self.puffs:
            p[2] += dt
        self.puffs = [p for p in self.puffs if p[2] < 0.6]

    # ---- drawing ----------------------------------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        vx = self.view_x
        surf.blit(self.sky, (0, 0))
        surf.blit(self.far, (0, 0), (int(vx * FAR), 0, VIEW_W, self.far.get_height()))
        surf.blit(self.mid, (0, HORIZON - 190), (int(vx * MID), 0, VIEW_W, self.mid.get_height()))
        surf.blit(self.ground, (0, HORIZON), (int(vx), 0, VIEW_W, self.ground.get_height()))
        for a in sorted(self.hunt.animals, key=lambda a: (a.ground, a.charge)):
            self.draw_animal(surf, a)
        for x, y, age in self.puffs:
            r = int(6 + 30 * age)
            dust = pygame.Surface((2 * r, r), pygame.SRCALPHA)
            pygame.draw.ellipse(dust, (200, 190, 170, int(160 * (1 - age / 0.6))), dust.get_rect())
            surf.blit(dust, (x - vx - r, y - r // 2))
        for text, x, y, age in self.floaters:
            img = w.font(26, bold=True).render(text, True, w.GOOD)
            img.set_alpha(int(255 * min(1, 1.5 - age)))
            surf.blit(img, (x - vx - img.get_width() // 2, y))
        self.draw_hud(surf)
        if self.hunt.over:
            self.draw_summary(surf)
        else:
            self.draw_crosshair(surf)

    def draw_animal(self, surf: pygame.Surface, a: Animal) -> None:
        f = int(a.step * 4) % 4
        img = self.frames.get((a.species.key, a.lane, f, a.direction))
        if img is None:
            return
        if a.charge:                                         # coming at you: bigger
            img = pygame.transform.scale(img, (int(img.get_width() * a.scale / LANES[a.lane][1]),
                                               int(img.get_height() * a.scale / LANES[a.lane][1])))
        if a.down:
            img = pygame.transform.rotate(img, 90 * a.direction)
            img.set_alpha(int(255 * max(0, 1 - a.down / 1.2)))
        x, y, ww, hh = a.box()
        surf.blit(img, (a.x - self.view_x - img.get_width() / 2, a.ground - img.get_height()))

    def draw_crosshair(self, surf: pygame.Surface) -> None:
        x, y = self.mouse
        if any(b.rect.collidepoint(self.mouse) for b in self.buttons) or y < 80:
            return                                           # a normal pointer over buttons
        for c, wd in (((255, 248, 230), 4), ((60, 40, 24), 2)):
            pygame.draw.circle(surf, c, (x, y), 16, wd)
            pygame.draw.line(surf, c, (x - 24, y), (x - 8, y), wd)
            pygame.draw.line(surf, c, (x + 8, y), (x + 24, y), wd)
            pygame.draw.line(surf, c, (x, y - 24), (x, y - 8), wd)
            pygame.draw.line(surf, c, (x, y + 8), (x, y + 24), wd)

    def draw_hud(self, surf: pygame.Surface) -> None:
        h = self.hunt
        bar = pygame.Surface((VIEW_W, 70), pygame.SRCALPHA)
        bar.fill((246, 236, 212, 225))
        surf.blit(bar, (0, 0))
        pygame.draw.line(surf, w.EDGE, (0, 70), (VIEW_W, 70), 2)
        w.text(surf, f"Hunting{' near ' + self.place if self.place else ''}", (20, 10), 22, bold=True)
        w.text(surf, f"Bullets: {h.bullets}", (20, 40), 18)
        for i in range(min(h.bullets, 30)):
            pygame.draw.rect(surf, (170, 130, 60), (130 + i * 9, 44, 5, 16), border_radius=2)
        # time left
        w.text(surf, "Time", (470, 12), 16, w.MUTED)
        r = pygame.Rect(470, 36, 240, 16)
        pygame.draw.rect(surf, w.PAPER, r)
        part = h.time_left / h.setup.seconds
        pygame.draw.rect(surf, w.GOOD if part > 0.25 else w.BAD, (r.x, r.y, int(r.w * part), r.h))
        pygame.draw.rect(surf, w.EDGE, r, 1)
        # meat
        color = w.BAD if h.too_much else w.INK
        w.text(surf, f"Meat: {h.shot_lb} lb", (760, 10), 20, color, bold=True)
        w.text(surf, f"Your party can carry {h.setup.carry_lb} lb back to camp.", (760, 40),
               16, w.MUTED)
        if h.too_much and not h.over:
            w.text(surf, "That's more than you can carry! The rest would go to waste.",
                   (VIEW_W // 2, 84), 20, w.BAD, bold=True, center=True)
        if not h.over:
            tip = "Move the mouse to the edge (or press the arrow keys) to look around. Click to shoot."
            img = w.font(16).render(tip, True, w.INK)
            back = pygame.Surface((img.get_width() + 20, img.get_height() + 10), pygame.SRCALPHA)
            back.fill((246, 236, 212, 200))
            surf.blit(back, (14, VIEW_H - 52))
            surf.blit(img, (24, VIEW_H - 47))
            self.stop_button.draw(surf, self.mouse)

    def summary_text(self) -> tuple[str, str]:
        r = self.hunt.result()
        if r.fright:
            title = f"A {SPECIES[r.fright].name} ran at you!"
            first = "You ran back to camp as fast as you could, and dropped half of the meat. "
        else:
            title = {"time": "The sun is going down", "bullets": "Out of bullets",
                     "stopped": "Back to camp"}.get(self.hunt.over, "Back to camp")
            first = ""
        text = first + (f"You got {r.words()}: {r.shot_lb} lb of meat. " if r.shot_lb else
                        "You didn't get anything this time. ")
        if r.shot_lb:
            text += f"You carried {r.carried_lb} lb back to camp."
        if r.wasted_lb and not r.fright:
            text += (f" {r.wasted_lb} lb was too much to carry and had to be left behind. "
                     "Good hunters only take what they can use.")
        return title, text

    def draw_summary(self, surf: pygame.Surface) -> None:
        shade = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
        shade.fill((40, 30, 20, 110))
        surf.blit(shade, (0, 0))
        box = pygame.Rect(VIEW_W // 2 - 360, 170, 720, 430)
        w.panel(surf, box, (250, 242, 220))
        title, text = self.summary_text()
        w.text(surf, title, (box.centerx, box.y + 26), 30, w.ACCENT, bold=True, center=True)
        w.text(surf, text, (box.x + 40, box.y + 90), 21, width=box.w - 80, line_gap=8)
        self.done_button.draw(surf, self.mouse)
