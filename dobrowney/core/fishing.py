"""The fishing mini-game's rules, for any trail game. Plain Python (no pygame), tested on
its own; core/fish_scene.py draws it.

Seen from the side: the angler on the bank at the left, the water from SURFACE_Y down.
Click where the line should land (and how deep the lure should go); a fish near the lure
may bite: click quickly to set the hook. Then hold the mouse button to reel in and let
go to let the fish run: too much tension snaps the line, too little and the hook slips
out. In winter the river is frozen: fish through a hole in the ice (only the depth).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

VIEW_W, VIEW_H = 1280, 720
SURFACE_Y = 300
BANK_X = 250                    # where the water starts (the angler stands left of it)
ROD_TIP = (236, 196)
WATER = (BANK_X + 30, VIEW_W - 30)
DEPTH = (SURFACE_Y + 40, VIEW_H - 50)
HOLE_X = 560                    # the hole in the ice, in winter
BITE_SECS = 1.3                 # how long you have to set the hook
LAND_SECS = 0.7                 # the lure flying out
REEL_SPEED = 230                # pixels a second
MAX_FISH = 5
SLACK_SECS = 2.0


@dataclass(frozen=True)
class Species:
    key: str
    name: str
    plural: str
    lb: tuple[float, float]      # weight range
    strength: float              # how hard it pulls, 0..1
    depth: tuple[float, float]   # where it swims, 0 = surface .. 1 = bottom
    size: tuple[int, int]        # drawn size at its smallest weight


SPECIES = {s.key: s for s in [
    Species("grayling", "grayling", "grayling", (1, 3), 0.35, (0.05, 0.45), (58, 20)),
    Species("whitefish", "whitefish", "whitefish", (2, 6), 0.40, (0.45, 0.95), (66, 22)),
    Species("trout", "trout", "trout", (2, 15), 0.60, (0.25, 0.75), (70, 22)),
    Species("pike", "pike", "pike", (3, 20), 0.75, (0.05, 0.60), (92, 20)),
    Species("salmon", "salmon", "salmon", (10, 40), 1.00, (0.35, 0.90), (96, 30)),
]}


def depth_y(frac: float) -> float:
    return DEPTH[0] + (DEPTH[1] - DEPTH[0]) * frac


@dataclass
class Fish:
    species: Species
    x: float
    y: float
    vx: float
    lb: float
    interest: float              # how readily it bites
    scared: float = 0.0          # seconds it ignores the lure

    @property
    def scale(self) -> float:
        lo, hi = self.species.lb
        return 1 + 0.9 * (self.lb - lo) / max(hi - lo, 1)


@dataclass
class Setup:
    fish: list[tuple[str, int]]          # (species key, how common)
    land: str = "forest"                 # the shore behind (hunt_scene habitats)
    lake: bool = False
    winter: bool = False                 # frozen: fish through the ice
    carry_lb: int = 300
    seconds: float = 75.0


@dataclass
class Result:
    caught_lb: int
    carried_lb: int
    wasted_lb: int
    bag: dict[str, int] = field(default_factory=dict)

    def words(self) -> str:
        parts = []
        for key, n in self.bag.items():
            s = SPECIES[key]
            parts.append(("a " + s.name) if n == 1 else f"{n} {s.plural}")
        if not parts:
            return "nothing"
        return ", ".join(parts[:-1]) + (" and " if len(parts) > 1 else "") + parts[-1]


class Fishing:
    """ready -> casting -> waiting -> bite -> fighting -> (caught / lost) -> ready ... over"""

    def __init__(self, setup: Setup, rng: random.Random | None = None):
        self.setup = setup
        self.rng = rng or random.Random()
        self.state = "ready"
        self.over = ""                    # "", "time", "stopped"
        self.time_left = setup.seconds
        self.fish: list[Fish] = []
        self.lure = (0.0, 0.0)            # where the lure is now
        self.target = (0.0, 0.0)          # where it will settle
        self.t = 0.0                      # seconds in the current state
        self.hooked: Fish | None = None
        self.distance = 0.0               # line out to the hooked fish
        self.tension = 0.0
        self.slack = 0.0
        self.caught_lb = 0
        self.bag: dict[str, int] = {}
        self.news = ""                    # what just happened, for the screen
        self.last_catch: tuple[str, int] | None = None
        for _ in range(MAX_FISH):
            self.spawn()

    # ---- fish -----------------------------------------------------------------------------
    def spawn(self) -> None:
        if not self.setup.fish:
            return
        keys, weights = zip(*self.setup.fish)
        sp = SPECIES[self.rng.choices(keys, weights)[0]]
        lo, hi = sp.lb
        lb = round(lo + (hi - lo) * self.rng.random() ** 1.6, 1)       # big ones are rare
        y = depth_y(self.rng.uniform(*sp.depth))
        x = self.rng.uniform(*WATER)
        self.fish.append(Fish(sp, x, y, self.rng.choice([-1, 1]) * self.rng.uniform(25, 60),
                              lb, self.rng.uniform(0.5, 1.0)))

    # ---- the player ---------------------------------------------------------------------
    def cast(self, x: float, y: float) -> bool:
        """Cast the line to x on the water, the lure sinking to depth y."""
        if self.over or self.state not in ("ready", "waiting"):
            return False
        if self.setup.winter:
            x = HOLE_X                                         # only down through the hole
        elif not WATER[0] <= x <= WATER[1]:
            return False
        y = min(max(y, DEPTH[0]), DEPTH[1])
        self.target = (x, y)
        self.lure = ROD_TIP
        self.state, self.t, self.news = "casting", 0.0, ""
        return True

    def strike(self) -> bool:
        """Set the hook while a fish is biting."""
        if self.state != "bite" or self.hooked is None:
            return False
        self.state, self.t = "fighting", 0.0
        self.distance = max(60.0, self.hooked.x - BANK_X)
        self.tension, self.slack = 0.35, 0.0
        self.news = f"Hooked a {self.hooked.species.name}! Hold the mouse button to reel in."
        return True

    def stop(self) -> None:
        if not self.over:
            self.over = "stopped"

    # ---- time passing --------------------------------------------------------------------
    def update(self, dt: float, reeling: bool = False) -> None:
        if self.over:
            return
        self.time_left = max(0.0, self.time_left - dt)
        self.t += dt
        self.swim(dt)
        if self.state == "casting":
            k = min(1.0, self.t / LAND_SECS)
            sx, sy = ROD_TIP
            tx = self.target[0]
            self.lure = (sx + (tx - sx) * k, sy + (SURFACE_Y - sy) * k - math.sin(k * math.pi) * 120)
            if k >= 1:
                self.state, self.t = "waiting", 0.0
                self.news = "splash"
        elif self.state == "waiting":
            x, ty = self.target
            ly = self.lure[1] + (ty - self.lure[1]) * min(1.0, dt * 1.5)      # sinking
            self.lure = (x, ly)
            self.look_for_bite(dt)
        elif self.state == "bite":
            self.hooked.x += (self.lure[0] - self.hooked.x) * min(1.0, dt * 6)
            self.hooked.y += (self.lure[1] - self.hooked.y) * min(1.0, dt * 6)
            if self.t > BITE_SECS:                             # too slow: it got away
                self.hooked.scared = 4.0
                self.hooked = None
                self.state, self.t = "waiting", 0.0
                self.news = "It stole the bait! Wait for another bite."
        elif self.state == "fighting":
            self.fight(dt, reeling)
        if self.time_left <= 0 and self.state != "fighting":
            self.over = "time"

    def swim(self, dt: float) -> None:
        for f in self.fish:
            if f is self.hooked:
                continue
            f.scared = max(0.0, f.scared - dt)
            f.x += f.vx * dt
            if not WATER[0] <= f.x <= WATER[1]:
                f.vx = -f.vx
                f.x = min(max(f.x, WATER[0]), WATER[1])
            if self.rng.random() < 0.3 * dt:
                f.vx = self.rng.choice([-1, 1]) * self.rng.uniform(25, 60)
            lo, hi = f.species.depth
            f.y = min(max(f.y + self.rng.uniform(-12, 12) * dt, depth_y(lo)), depth_y(hi))

    def look_for_bite(self, dt: float) -> None:
        if self.t < 0.8:                                       # let it settle first
            return
        lx, ly = self.lure
        for f in self.fish:
            d = math.hypot(f.x - lx, f.y - ly)
            if f.scared or d > 230:
                continue
            if self.rng.random() < f.interest * 0.8 * dt * (1 - d / 230):
                self.hooked, self.state, self.t = f, "bite", 0.0
                self.news = "Bite! Click now!"
                return

    def fight(self, dt: float, reeling: bool) -> None:
        f = self.hooked
        sp = f.species
        # the fish pulls in bursts, harder for strong and big fish
        pull = sp.strength * (0.55 + 0.45 * math.sin(self.t * (2.2 + sp.strength))) \
            * (0.8 + 0.2 * f.scale)
        if reeling:          # small fish forgive holding on; big ones need letting go
            self.distance -= REEL_SPEED * (1 - 0.6 * pull) * dt
            self.tension += (0.8 * pull ** 1.4 + 0.05) * dt
        else:
            self.distance += 55 * pull * dt
            self.tension -= (0.55 - 0.25 * pull) * dt
        self.tension = max(0.0, self.tension)
        self.slack = self.slack + dt if self.tension < 0.08 else 0.0
        f.x = BANK_X + max(0.0, self.distance)
        f.y += (SURFACE_Y + 60 - f.y) * min(1.0, dt * 0.8) if self.distance < 120 else 0
        self.lure = (f.x, f.y)
        if self.tension >= 1.0:
            self.lose("Snap! The line broke. Reel more gently when it pulls hard.")
        elif self.slack > SLACK_SECS:
            self.lose("The line went slack and the hook slipped out. Keep reeling!")
        elif self.distance <= 0:
            self.land()

    def lose(self, why: str) -> None:
        f = self.hooked
        f.scared = 6.0
        f.x = min(WATER[1], f.x + 200)
        self.hooked = None
        self.state, self.t, self.news = "ready", 0.0, why

    def land(self) -> None:
        f = self.hooked
        self.fish.remove(f)
        self.hooked = None
        lb = max(1, round(f.lb))
        self.caught_lb += lb
        self.bag[f.species.key] = self.bag.get(f.species.key, 0) + 1
        self.last_catch = (f.species.key, lb)
        self.state, self.t = "ready", 0.0
        self.news = f"You caught a {f.species.name}: {lb} lb!"
        self.spawn()

    # ---- the end -------------------------------------------------------------------------
    @property
    def too_much(self) -> bool:
        return self.caught_lb > self.setup.carry_lb

    def result(self) -> Result:
        carried = min(self.caught_lb, self.setup.carry_lb)
        return Result(self.caught_lb, carried, self.caught_lb - carried, dict(self.bag))
