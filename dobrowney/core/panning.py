"""Panning for gold (rules only, no pygame): any game can use it.

A pan of gravel and water, seen from above. Swirling it (turns a second) washes the light
gravel up and over the rim; the heavy gold sinks to the middle and stays, unless the pan
is swirled too hard, when gold slops out too. When the gravel is gone, what's left is the
gold: miners counted it as "cents to the pan".

    pan = Pan(cents=40, rng=random.Random(1))
    pan.step(dt, swirl)           # swirl: turns a second (0 still; GOOD to TOO_FAST is best)
    pan.done, pan.result()        # the cents of gold kept
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

CENTS_PER_FLAKE = 4            # each flake of gold shown is worth this much
MAX_FLAKES = 40
GRAVEL = 140
GOOD = 0.5                     # turns a second: slower than this barely washes anything
TOO_FAST = 1.8                 # faster than this slops gold out of the pan
GRAVEL_SPEED = 0.06            # how fast gravel climbs to the rim, per turn
GOLD_SPEED = 0.35              # how fast gold climbs when swirled too hard, per extra turn
LEFT_WHEN_DONE = 0.05          # done when this share of the gravel is left
TIME_LIMIT = 60.0              # seconds: then it's done anyway


@dataclass
class Bit:
    gold: bool
    r: float                   # 0 the middle, 1 the rim (over 1: washed out)
    angle: float
    weight: float              # some gravel is heavier and slower to go

    @property
    def in_pan(self) -> bool:
        return self.r <= 1.0


class Pan:
    def __init__(self, cents: int, rng: random.Random | None = None):
        rng = rng or random.Random()
        self.cents = max(0, int(cents))
        flakes = min(MAX_FLAKES, round(self.cents / CENTS_PER_FLAKE))
        if self.cents and not flakes:
            flakes = 1                                       # a "colour": one tiny flake
        self.bits = [Bit(False, rng.uniform(0.05, 0.8) ** 0.7, rng.uniform(0, 2 * math.pi),
                         rng.uniform(0.8, 1.25)) for _ in range(GRAVEL)]
        self.bits += [Bit(True, rng.uniform(0.0, 0.6), rng.uniform(0, 2 * math.pi),
                          rng.uniform(0.5, 1.5)) for _ in range(flakes)]   # flakes and nuggets
        self.flakes = flakes
        self.time = 0.0
        self.spilled_gold = 0

    @property
    def gravel_left(self) -> float:
        return sum(1 for b in self.bits if not b.gold and b.in_pan) / GRAVEL

    @property
    def gold_left(self) -> int:
        return sum(1 for b in self.bits if b.gold and b.in_pan)

    @property
    def done(self) -> bool:
        return self.gravel_left <= LEFT_WHEN_DONE or self.time >= TIME_LIMIT

    def step(self, dt: float, swirl: float) -> None:
        """`swirl`: how fast the pan is being swirled, in turns a second (either way)."""
        if self.done:
            return
        self.time += dt
        turns = abs(swirl) * dt
        push = max(0.0, abs(swirl) - GOOD * 0.5)               # a slow swirl does little
        for b in self.bits:
            if not b.in_pan:
                continue
            b.angle += math.copysign(turns * 2 * math.pi, swirl or 1) * (0.6 if b.gold else 1)
            if b.gold:
                extra = max(0.0, abs(swirl) - TOO_FAST)
                b.r += (GOLD_SPEED * extra / b.weight - 0.02 * abs(swirl)) * dt
                b.r = max(0.0, b.r)
                if b.r > 1:
                    self.spilled_gold += 1
            else:
                b.r += GRAVEL_SPEED * push / b.weight * (0.5 + b.r) * dt

    def result(self) -> int:
        """Cents of gold kept (what the miner writes down)."""
        if not self.flakes:
            return 0
        return round(self.cents * self.gold_left / self.flakes)


def quick(cents: int) -> int:
    """For players who skip the mini-game: an experienced hand keeps it all."""
    return max(0, int(cents))
