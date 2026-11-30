"""The map's close-ups: which part of the country to show, and where a place falls on
the screen. Plain Python (no pygame): the journey screen and the map-building tool
(tools/make_klondike_maps.py) both use it, so the old map images and the routes drawn
on top of them always line up.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from . import world
from .state import Game


@dataclass(frozen=True)
class Region:
    key: str
    name: str
    lat: tuple[float, float]        # south, north
    lon: tuple[float, float]        # west, east

    def contains(self, lat: float, lon: float) -> bool:
        return self.lat[0] <= lat <= self.lat[1] and self.lon[0] <= lon <= self.lon[1]

    @property
    def area(self) -> float:
        mid = math.radians(sum(self.lat) / 2)
        return (self.lat[1] - self.lat[0]) * (self.lon[1] - self.lon[0]) * math.cos(mid)


WHOLE = Region("whole", "The whole journey", (48.0, 68.5), (-147.0, -92.0))
REGIONS = [
    Region("prairie", "The prairies and the railway", (49.0, 59.5), (-125.0, -95.0)),
    Region("coast", "British Columbia and the coast", (48.5, 61.0), (-137.5, -119.5)),
    Region("yukon", "The passes and the Yukon River", (59.0, 64.6), (-141.0, -130.0)),
    Region("north", "The Mackenzie River and the far north", (53.3, 68.5), (-142.0, -109.0)),
    Region("overland", "The overland trail", (53.3, 64.5), (-140.0, -111.0)),
]
BY_KEY = {r.key: r for r in [WHOLE] + REGIONS}

MAP_SIZE = (768, 688)           # the map's place on the journey screen
MARGIN = 20


class Projection:
    """lat/lon <-> pixels for one region, in a box of `size` pixels (0,0 at the top left).
    Longitude is squeezed by the cosine of the middle latitude, so shapes look right."""

    def __init__(self, region: Region, size: tuple[int, int] = MAP_SIZE):
        self.region = region
        lat0 = math.radians(sum(region.lat) / 2)
        self.cos = math.cos(lat0)
        span_x = (region.lon[1] - region.lon[0]) * self.cos
        span_y = region.lat[1] - region.lat[0]
        self.scale = min((size[0] - 2 * MARGIN) / span_x, (size[1] - 2 * MARGIN) / span_y)
        self.ox = (size[0] - span_x * self.scale) / 2
        self.oy = (size[1] - span_y * self.scale) / 2

    def xy(self, lat: float, lon: float) -> tuple[float, float]:
        return (self.ox + (lon - self.region.lon[0]) * self.cos * self.scale,
                self.oy + (self.region.lat[1] - lat) * self.scale)

    def latlon(self, x: float, y: float) -> tuple[float, float]:
        return (self.region.lat[1] - (y - self.oy) / self.scale,
                self.region.lon[0] + (x - self.ox) / (self.cos * self.scale))


def points_of_interest(g: Game) -> list[tuple[float, float]]:
    """Where the party is, and everywhere it could go next."""
    keys = list(g.leg) if g.leg else [g.place or "winnipeg"]
    if g.place:
        keys += [leg.end for leg in world.legs_from(g.place)]
    return [(world.PLACES[k].lat, world.PLACES[k].lon) for k in keys]


def region_for(g: Game) -> Region:
    """The smallest close-up that shows the party and its next stops (else the whole map)."""
    pts = points_of_interest(g)
    fits = [r for r in REGIONS if all(r.contains(*p) for p in pts)]
    return min(fits, key=lambda r: r.area) if fits else WHOLE
