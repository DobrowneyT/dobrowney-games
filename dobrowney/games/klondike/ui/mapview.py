"""The journey map: places, routes and the party, drawn over an 1897 map.

The map shows a close-up of the part of the country the party is in (regions.py), on a
pre-made picture of the old maps for that region (assets/klondike/maps/, made by
tools/make_klondike_maps.py), or the whole journey. Without the pictures it falls back
to a simple drawn map.
"""
from __future__ import annotations

import math

import pygame

from .. import regions, world
from ..state import Game
from dobrowney.core import assets
from dobrowney.core import widgets as w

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


# shared by every MapView (a new one comes with each journey screen): load once
_pictures: dict[str, pygame.Surface | None] = {}
_labels: dict[tuple, pygame.Surface] = {}


class MapView:
    def __init__(self, rect: pygame.Rect):
        self.rect = pygame.Rect(rect)
        self.whole = False                  # the whole journey instead of a close-up
        self.show(regions.WHOLE)

    def show(self, region: regions.Region) -> None:
        self.region = region
        self.proj = regions.Projection(region, self.rect.size)

    def xy(self, lat: float, lon: float) -> tuple[int, int]:
        x, y = self.proj.xy(lat, lon)
        return int(self.rect.x + x), int(self.rect.y + y)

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

    def picture(self, key: str) -> pygame.Surface | None:
        if key not in _pictures:
            try:
                img = pygame.image.load(str(assets.asset("klondike", "maps", f"{key}.jpg")))
                _pictures[key] = img.convert() if pygame.display.get_surface() else img
            except (pygame.error, FileNotFoundError):
                _pictures[key] = None
        return _pictures[key]

    def label(self, text: str, bold: bool, color) -> pygame.Surface:
        """Text with a paper-coloured edge, so it reads on top of the old map."""
        key = (text, bold, color, w.text_size())
        if key not in _labels:
            f = w.font(14, bold)
            img, edge = f.render(text, True, color), f.render(text, True, (246, 236, 212))
            out = pygame.Surface((img.get_width() + 4, img.get_height() + 4), pygame.SRCALPHA)
            for dx in (0, 2, 4):
                for dy in (0, 2, 4):
                    out.blit(edge, (dx, dy))
            out.blit(img, (2, 2))
            _labels[key] = out
        return _labels[key]

    def in_view(self, key: str) -> bool:
        return self.rect.collidepoint(self.place_xy(key))

    def draw(self, surf: pygame.Surface, g: Game) -> None:
        region = regions.WHOLE if self.whole else regions.region_for(g)
        if region is not self.region:
            self.show(region)
        clip = surf.get_clip()
        pic = self.picture(region.key)
        if pic:
            surf.blit(pic, self.rect)
        else:
            self._drawn_background(surf)
        surf.set_clip(self.rect.inflate(-4, -4))
        # routes
        seen = set(g.visited)
        here = g.place
        options = {l.end for l in world.legs_from(here)} if here else set()
        travelled = list(zip(g.visited, g.visited[1:]))
        for leg in world.LEGS:
            color, width, dash = MODE_STYLE[leg.mode]
            known = leg.start in seen
            if not known:
                color = tuple(int(c * 0.45 + 220 * 0.55) for c in color)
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
        if not self.whole:                  # close-ups have room to name everything
            order += sorted(k for k in world.PLACES if self.in_view(k))
        taken: list[pygame.Rect] = [pygame.Rect(self.party_xy(g), (0, 0)).inflate(18, 18)]
        done = set()
        for key in order:
            if key in done:
                continue
            done.add(key)
            x, y = self.place_xy(key)
            img = self.label(world.PLACES[key].name, key == here,
                             w.ACCENT if key in options else w.INK)
            for dx in (11, -img.get_width() - 11):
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
        self._caption(surf, region.name)
        self._legend(surf, self.rect.bottom - 30)
        surf.set_clip(clip)
        pygame.draw.rect(surf, w.EDGE, self.rect, 2, border_radius=6)

    def _drawn_background(self, surf: pygame.Surface) -> None:
        w.panel(surf, self.rect, w.PAPER)
        surf.set_clip(self.rect.inflate(-4, -4))
        sea = [self.xy(*p) for p in COAST] + [self.xy(60.1, -150), self.xy(40, -150)]
        pygame.draw.polygon(surf, (205, 214, 205), sea)
        pygame.draw.lines(surf, (120, 140, 140), False, [self.xy(*p) for p in COAST], 2)
        for line in BORDERS:
            pts = [self.xy(*p) for p in line]
            for a, b in zip(pts, pts[1:]):
                _dashed(surf, (170, 140, 120), a, b, 1, 5)

    def _caption(self, surf, text):
        img = w.font(16, True).render(text, True, w.INK)
        box = pygame.Rect(self.rect.x + 10, self.rect.y + 10, img.get_width() + 20,
                          img.get_height() + 8)
        _paper_box(surf, box)
        surf.blit(img, (box.x + 10, box.y + 4))

    def _legend(self, surf, y):
        items = (("railway", world.TRAIN), ("steamship", world.STEAMER),
                 ("river", world.BOAT), ("trail", world.TRAIL))
        imgs = [w.font(14).render(label, True, w.INK) for label, _ in items]
        width = sum(46 + i.get_width() for i in imgs) + 8
        _paper_box(surf, pygame.Rect(self.rect.x + 8, y - 4, width, imgs[0].get_height() + 8))
        x = self.rect.x + 14
        for (label, mode), img in zip(items, imgs):
            color, wd, dash = MODE_STYLE[mode]
            a, b = (x, y + 9), (x + 30, y + 9)
            _dashed(surf, color, a, b, wd, dash) if dash else pygame.draw.line(surf, color, a, b, wd)
            surf.blit(img, (x + 36, y))
            x += 46 + img.get_width()


def _paper_box(surf, rect):
    box = pygame.Surface(rect.size, pygame.SRCALPHA)
    box.fill((246, 236, 212, 215))
    surf.blit(box, rect)
    pygame.draw.rect(surf, w.EDGE, rect, 1, border_radius=4)


def _dashed(surf, color, a, b, width, dash):
    dx, dy = b[0] - a[0], b[1] - a[1]
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    n = max(1, int(dist / dash))
    for i in range(0, n, 2):
        s, e = i / n, min(1, (i + 1) / n)
        pygame.draw.line(surf, color, (a[0] + dx * s, a[1] + dy * s), (a[0] + dx * e, a[1] + dy * e), width)
