"""Running the rapids (rules only, no pygame): any game with a river can use it.

Seen from above, the river flows down the screen and carries the boat along; the player
steers left and right between rocks, whirlpools and standing waves, and away from the
banks. Each knock is a hit; too many and the boat is wrecked.

    run = Run(Setup("Miles Canyon", "canyon", seed=4))
    run.step(dt, steer=-1..1)  or  run.step(dt, target_x=mouse_x)
    run.done, run.result()
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

VIEW_W, VIEW_H = 1280, 720
BOAT_Y = 560                     # where the boat sits on the screen
BOAT_R = 22                      # the boat, for knocks
STEER_SPEED = 300.0              # px a second sideways, at most
HIT_PAUSE = 1.2                  # seconds after a knock before another counts
WHIRL_PULL = 140.0


@dataclass(frozen=True)
class Setup:
    name: str
    kind: str                    # "canyon" (Miles Canyon and White Horse) or "fingers"
    seed: int = 1
    hits_allowed: int = 4        # this many knocks wreck the boat
    steer: float = 1.0           # a riverman steers better
    length: float = 6400.0       # px of river
    speed: float = 180.0         # px a second the river carries the boat


@dataclass
class Hazard:
    kind: str                    # "rock", "pillar", "wave", "whirl"
    d: float                     # how far down the river
    x: float                     # across (screen x)
    r: float


@dataclass
class Result:
    hits: int
    wrecked: bool

    @property
    def clean(self) -> bool:
        return self.hits == 0


@dataclass
class Run:
    setup: Setup
    travelled: float = 0.0
    x: float = VIEW_W / 2
    vx: float = 0.0
    hits: int = 0
    pause: float = 0.0           # after a knock
    spin: float = 0.0            # in a whirlpool
    time: float = 0.0
    hazards: list[Hazard] = field(default_factory=list)
    knocks: list[tuple[float, float]] = field(default_factory=list)   # where (for splashes)

    def __post_init__(self):
        self.hazards = course(self.setup)
        self.x = self.centre(0)

    # ---- the river's shape -----------------------------------------------------------------
    def centre(self, d: float) -> float:
        return centre(self.setup, d)

    def half(self, d: float) -> float:
        return half_width(self.setup, d)

    @property
    def done(self) -> bool:
        return self.wrecked or self.travelled >= self.setup.length

    @property
    def wrecked(self) -> bool:
        return self.hits >= self.setup.hits_allowed

    @property
    def progress(self) -> float:
        return min(1.0, self.travelled / self.setup.length)

    def result(self) -> Result:
        return Result(self.hits, self.wrecked)

    def screen_y(self, d: float) -> float:
        return BOAT_Y - (d - self.travelled)

    def step(self, dt: float, steer: float | None = None, target_x: float | None = None) -> None:
        if self.done:
            return
        self.time += dt
        top = STEER_SPEED * self.setup.steer
        if steer is not None and steer:
            want = max(-1.0, min(1.0, steer)) * top
        elif target_x is not None:
            want = max(-top, min(top, (target_x - self.x) * 4))
        else:
            want = 0.0
        k = min(1.0, dt * 6 * self.setup.steer)
        self.vx += (want - self.vx) * k
        d = self.travelled
        slow = 1.0
        for h in self.hazards:                       # whirlpools pull the boat in
            if h.kind == "whirl" and abs(h.d - d) < h.r and abs(h.x - self.x) < h.r * 1.4:
                self.vx += (h.x - self.x) / h.r * WHIRL_PULL * dt * 4
                self.spin += dt * 3
                slow = 0.6
        self.x += self.vx * dt
        self.travelled += self.setup.speed * slow * dt
        self.pause = max(0.0, self.pause - dt)
        self.check_knocks()

    def check_knocks(self) -> None:
        d = self.travelled
        c, hw = self.centre(d), self.half(d)
        if self.x - BOAT_R < c - hw:                  # the banks
            self.x = c - hw + BOAT_R
            self.vx = abs(self.vx) * 0.5
            self.knock()
        elif self.x + BOAT_R > c + hw:
            self.x = c + hw - BOAT_R
            self.vx = -abs(self.vx) * 0.5
            self.knock()
        for h in self.hazards:
            if h.kind == "whirl" or abs(h.d - d) > h.r + BOAT_R:
                continue
            if math.hypot(h.x - self.x, h.d - d) < h.r + BOAT_R * 0.8:
                push = 1 if self.x >= h.x else -1
                self.vx = push * STEER_SPEED * 0.6
                self.x += push * 6
                self.knock()

    def knock(self) -> None:
        if self.pause > 0 or self.done:
            return
        self.hits += 1
        self.pause = HIT_PAUSE
        self.knocks.append((self.x, self.travelled))


# ---- the course ------------------------------------------------------------------------------
def centre(s: Setup, d: float) -> float:
    """The river winds gently (fixed for a setup)."""
    ph = (s.seed % 7) * 0.9
    return VIEW_W / 2 + 120 * math.sin(d / 900 + ph) + 50 * math.sin(d / 370 + ph * 2)


def half_width(s: Setup, d: float) -> float:
    k = d / s.length
    if s.kind == "canyon":                            # between the canyon's walls, then wider
        out = _smooth((k - 0.4) / 0.1)                # on to White Horse
        return (150 + 25 * math.sin(d / 300)) * (1 - out) + (230 + 40 * math.sin(d / 500)) * out
    spread = _smooth((k - 0.44) / 0.08) * (1 - _smooth((k - 0.64) / 0.16))
    return 250 + 30 * math.sin(d / 400) * (1 - spread) + 110 * spread   # the Fingers: wide


def _smooth(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def fingers_at(s: Setup) -> float:
    return s.length * 0.58


def safe_channel(s: Setup) -> tuple[float, float]:
    """At Five Finger Rapids, the one safe channel (the right-hand one): its x from and to."""
    d = fingers_at(s)
    c, hw = centre(s, d), half_width(s, d)
    return c + hw * 0.6 + 40, c + hw


def course(s: Setup) -> list[Hazard]:
    rng = random.Random(s.seed)
    out: list[Hazard] = []
    d = 700.0                                          # a calm start
    end = s.length - 300
    fd = fingers_at(s)
    while d < end:
        k = d / s.length
        if s.kind == "fingers" and fd - 500 < d < fd + 600:
            d += 60
            continue
        c, hw = centre(s, d), half_width(s, d)
        if s.kind == "canyon" and 0.32 < k < 0.4 and not any(h.kind == "whirl" for h in out):
            out.append(Hazard("whirl", d, c + rng.uniform(-30, 30), 70))
            d += 380
            continue
        kind = "wave" if (s.kind == "canyon" and k > 0.6 and rng.random() < 0.55) else "rock"
        r = rng.uniform(18, 32) if kind == "rock" else rng.uniform(26, 36)
        x = c + rng.uniform(-hw + r + 10, hw - r - 10)
        out.append(Hazard(kind, d, x, r))
        if hw > 200 and rng.random() < 0.35:            # a second one, leaving a wide gap
            side = -1 if x > c else 1
            x2 = x + side * rng.uniform(2 * BOAT_R + r * 2 + 70, hw)
            if abs(x2 - c) < hw - r - 10:
                out.append(Hazard("rock", d + rng.uniform(-30, 30), x2, r))
        gap = 230 if k < 0.2 else 190
        d += rng.uniform(gap, gap + 140) / (1.15 if k > 0.6 else 1.0)
    if s.kind == "fingers":                            # four rock islands, five channels
        c, hw = centre(s, fd), half_width(s, fd)
        for f in (-0.6, -0.2, 0.2, 0.6):
            out.append(Hazard("pillar", fd, c + f * hw, 46))
        for f in (-0.8, -0.4, 0.0, 0.4):               # rough water in all but the right one
            out.append(Hazard("wave", fd + 90, c + f * hw, 40))
    out.sort(key=lambda h: h.d)
    return out
