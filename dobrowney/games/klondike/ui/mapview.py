"""The journey map: places, routes and the party, drawn on old paper.

Version 0.1 draws everything from the place coordinates; a filtered public-domain
1898 map image will go underneath later.
"""
from __future__ import annotations

import math

import pygame

from .. import world
from ..state import Game
from dobrowney.core import widgets as w

LAT = (48.0, 68.5)
LON = (-147.0, -92.0)

# rough outlines, (lat, lon), for orientation only
COAST = [(48.4, -124.7), (50.0, -127.5), (51.5, -128.0), (53.0, -129.5), (54.5, -130.5),
         (56.0, -132.5), (57.5, -134.0), (58.3, -134.5), (59.0, -135.2), (59.5, -135.4),
         (59.2, -136.5), (59.0, -138.0), (59.8, -140.0), (60.1, -142.0)]
BORDERS = [
    [(49.0, -123.0), (49.0, -94.0)],
    [(54.7, -130.6), (56.0, -130.0), (57.0, -131.8), (58.5, -133.5), (59.6, -135.2),
     (60.0, -137.5), (60.3, -139.0), (60.3, -141.0), (68.5, -141.0)],
]
MODE_STYLE = {   # colour, width, dash length (0 = solid)
    world.TRAIN: ((60, 50, 40), 3, 0),
    world.STEAMER: (w.WATER, 2, 10),
    world.RIVERBOAT: (w.WATER, 3, 0),
    world.BOAT: (w.WATER, 3, 0),
    world.UPRIVER: (w.WATER, 3, 4),
    world.TRAIL: ((140, 90, 50), 2, 6),
    world.PASS: ((140, 90, 50), 3, 3),
}
ALWAYS_LABEL = {"winnipeg", "vancouver", "edmonton", "dawson", "skagway"}


class MapView:
    def __init__(self, rect: pygame.Rect):
        self.rect = pygame.Rect(rect)
        lat0 = math.radians(sum(LAT) / 2)
        span_x = (LON[1] - LON[0]) * math.cos(lat0)
        span_y = LAT[1] - LAT[0]
        self.scale = min((self.rect.w - 40) / span_x, (self.rect.h - 40) / span_y)
        self.cos = math.cos(lat0)
        self.ox = self.rect.x + (self.rect.w - span_x * self.scale) / 2
        self.oy = self.rect.y + (self.rect.h - span_y * self.scale) / 2

    def xy(self, lat: float, lon: float) -> tuple[int, int]:
        return (int(self.ox + (lon - LON[0]) * self.cos * self.scale),
                int(self.oy + (LAT[1] - lat) * self.scale))

    def place_xy(self, key: str) -> tuple[int, int]:
        p = world.PLACES[key]
        return self.xy(p.lat, p.lon)

    def party_xy(self, g: Game) -> tuple[int, int]:
        if g.leg:
            a, b = (self.place_xy(k) for k in g.leg)
            leg = g.current_leg()
            t = g.km_done / leg.km if leg else 0
            return int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t)
        return self.place_xy(g.place or "winnipeg")

    def draw(self, surf: pygame.Surface, g: Game) -> None:
        w.panel(surf, self.rect, w.PAPER)
        clip = surf.get_clip()
        surf.set_clip(self.rect.inflate(-4, -4))
        # sea: everything west of the coast line
        sea = [self.xy(*p) for p in COAST] + [self.xy(60.1, -150), self.xy(40, -150)]
        pygame.draw.polygon(surf, (205, 214, 205), sea)
        pygame.draw.lines(surf, (120, 140, 140), False, [self.xy(*p) for p in COAST], 2)
        for line in BORDERS:
            pts = [self.xy(*p) for p in line]
            for a, b in zip(pts, pts[1:]):
                _dashed(surf, (170, 140, 120), a, b, 1, 5)
        text_y = self.rect.bottom - 26
        w.text(surf, "CANADA", self.xy(55.5, -105), 22, (185, 160, 120), bold=True)
        w.text(surf, "ALASKA", self.xy(64.5, -146.5), 18, (185, 160, 120), bold=True)
        w.text(surf, "Pacific Ocean", self.xy(52.5, -141), 16, (120, 140, 140))
        # routes
        seen = set(g.visited)
        here = g.place
        options = {l.end for l in world.legs_from(here)} if here else set()
        travelled = list(zip(g.visited, g.visited[1:]))
        for leg in world.LEGS:
            color, width, dash = MODE_STYLE[leg.mode]
            known = leg.start in seen
            if not known:
                color = tuple(int(c * 0.35 + 220 * 0.65) for c in color)
            a, b = self.place_xy(leg.start), self.place_xy(leg.end)
            if dash:
                _dashed(surf, color, a, b, width, dash)
            else:
                pygame.draw.line(surf, color, a, b, width)
        for a, b in travelled:
            pygame.draw.line(surf, w.ACCENT, self.place_xy(a), self.place_xy(b), 4)
        if g.leg:
            pygame.draw.line(surf, w.ACCENT, self.place_xy(g.leg[0]), self.party_xy(g), 4)
        # places: dots, then labels by priority, skipping any that would overlap
        for key in world.PLACES:
            r = 5 if key in seen or key in options or key in ALWAYS_LABEL else 3
            pygame.draw.circle(surf, w.INK if key in seen else w.MUTED, self.place_xy(key), r)
        order = ([here] if here else []) + sorted(options) + list(reversed(g.visited)) \
            + sorted(ALWAYS_LABEL)
        taken: list[pygame.Rect] = [pygame.Rect(self.party_xy(g), (0, 0)).inflate(18, 18)]
        done = set()
        for key in order:
            if key in done:
                continue
            done.add(key)
            p = world.PLACES[key]
            x, y = self.place_xy(key)
            f = w.font(14, bold=key == here)
            img = f.render(p.name, True, w.ACCENT if key in options else w.INK)
            for dx in (10, -img.get_width() - 10):
                rect = img.get_rect(topleft=(x + dx, y - img.get_height() // 2))
                if self.rect.contains(rect.inflate(8, 0)) and rect.collidelist(taken) < 0:
                    surf.blit(img, rect)
                    taken.append(rect.inflate(4, 2))
                    break
        # graves: small crosses
        for gr in g.graves:
            gx, gy = self.xy(gr.lat, gr.lon)
            pygame.draw.line(surf, (90, 80, 70), (gx, gy - 7), (gx, gy + 6), 2)
            pygame.draw.line(surf, (90, 80, 70), (gx - 4, gy - 3), (gx + 4, gy - 3), 2)
        # the party
        px, py = self.party_xy(g)
        pygame.draw.circle(surf, (255, 250, 235), (px, py), 9)
        pygame.draw.circle(surf, w.ACCENT, (px, py), 9, 3)
        pygame.draw.circle(surf, w.ACCENT, (px, py), 3)
        self._legend(surf, text_y)
        surf.set_clip(clip)

    def _legend(self, surf, y):
        x = self.rect.x + 14
        for label, mode in (("railway", world.TRAIN), ("steamship", world.STEAMER),
                            ("river", world.BOAT), ("trail", world.TRAIL)):
            color, width, dash = MODE_STYLE[mode]
            a, b = (x, y + 9), (x + 30, y + 9)
            _dashed(surf, color, a, b, width, dash) if dash else pygame.draw.line(surf, color, a, b, width)
            img = w.font(14).render(label, True, w.INK)
            surf.blit(img, (x + 36, y))
            x += 46 + img.get_width()


def _dashed(surf, color, a, b, width, dash):
    dx, dy = b[0] - a[0], b[1] - a[1]
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    n = max(1, int(dist / dash))
    for i in range(0, n, 2):
        s, e = i / n, min(1, (i + 1) / n)
        pygame.draw.line(surf, color, (a[0] + dx * s, a[1] + dy * s), (a[0] + dx * e, a[1] + dy * e), width)
