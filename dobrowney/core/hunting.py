"""The hunting mini-game's rules, for any trail game. Plain Python (no pygame), so it is
tested on its own; core/hunt_scene.py draws it and turns clicks into shoot().

A wide landscape (WORLD_W pixels, the screen shows VIEW_W of it at a time) with animals
walking across at three distances. The hunter has a few bullets and a minute. What the
party can carry back is limited, so shooting more than that only wastes it. A bear or a
cougar may run at the hunter: that ends the hunt with a fright, nothing worse.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

WORLD_W, VIEW_W, VIEW_H = 3840, 1280, 720
HORIZON = 330
LANES = [(390, 0.55), (480, 0.8), (600, 1.1)]      # ground line (y) and size, far to near
MAX_ANIMALS = 6
CHARGE_SECS = 3.0
STARTLE_RADIUS = 320


@dataclass(frozen=True)
class Species:
    key: str
    name: str
    plural: str
    meat: tuple[int, int]   # lb of meat: no two animals are the same size
    speed: float            # pixels a second at full size
    size: tuple[int, int]   # width, height at full size
    hits: int = 1           # bullets it takes
    big: bool = False
    dangerous: bool = False
    sleeps_in_winter: bool = False


SPECIES = {s.key: s for s in [
    Species("rabbit", "rabbit", "rabbits", (2, 4), 230, (44, 34)),
    Species("squirrel", "squirrel", "squirrels", (1, 2), 190, (34, 28)),
    Species("grouse", "grouse", "grouse", (1, 3), 150, (38, 32)),
    Species("fox", "fox", "foxes", (3, 7), 210, (66, 38)),
    Species("deer", "deer", "deer", (70, 130), 150, (130, 112), big=True),
    Species("caribou", "caribou", "caribou", (110, 190), 130, (142, 120), big=True),
    Species("moose", "moose", "moose", (300, 500), 80, (184, 160), hits=2, big=True),
    Species("bison", "bison", "bison", (450, 750), 65, (196, 134), hits=3, big=True),
    Species("bear", "bear", "bears", (180, 320), 75, (150, 100), hits=2, big=True, dangerous=True,
            sleeps_in_winter=True),
    Species("cougar", "cougar", "cougars", (60, 100), 160, (140, 70), big=True, dangerous=True),
]}

# what lives where (and how often you see it)
HABITATS = {
    "prairie": [("rabbit", 6), ("grouse", 5), ("fox", 2), ("deer", 4), ("bison", 1)],
    "forest": [("rabbit", 5), ("squirrel", 4), ("grouse", 4), ("fox", 2), ("deer", 3),
               ("moose", 2), ("bear", 1)],
    "mountains": [("rabbit", 4), ("grouse", 4), ("squirrel", 2), ("deer", 4), ("bear", 1),
                  ("cougar", 1)],
    "tundra": [("rabbit", 5), ("grouse", 4), ("fox", 3), ("caribou", 5), ("bear", 1)],
}


def wildlife(habitat: str, winter: bool) -> list[tuple[str, int]]:
    return [(k, n) for k, n in HABITATS[habitat]
            if not (winter and SPECIES[k].sleeps_in_winter)]


@dataclass
class Animal:
    species: Species
    x: float                    # world x of the middle of its feet
    lane: int
    direction: int              # +1 walking right, -1 left
    hp: int
    startled: bool = False
    down: float = 0.0           # seconds since it fell (0 = still up)
    charge: float = 0.0         # seconds it has been running at the hunter
    step: float = 0.0           # walking cycle, for the legs

    @property
    def scale(self) -> float:
        grow = 1 + 1.2 * min(1.0, self.charge / CHARGE_SECS) if self.charge else 1
        return LANES[self.lane][1] * grow

    @property
    def ground(self) -> float:
        return LANES[self.lane][0] + (40 * min(1.0, self.charge / CHARGE_SECS) if self.charge else 0)

    def box(self) -> tuple[float, float, float, float]:
        """x, y, w, h in world pixels."""
        w, h = self.species.size
        w, h = w * self.scale, h * self.scale
        return self.x - w / 2, self.ground - h, w, h

    def hit(self, wx: float, wy: float) -> bool:
        x, y, w, h = self.box()
        return x <= wx <= x + w and y <= wy <= y + h


@dataclass
class Setup:
    habitat: str
    winter: bool = False
    bullets: int = 20
    carry_lb: int = 300         # what the party can carry back to camp
    seconds: float = 60.0


@dataclass
class Shot:
    animal: Animal | None = None
    down: bool = False
    lb: int = 0


@dataclass
class Result:
    shot_lb: int
    carried_lb: int
    wasted_lb: int
    bag: dict[str, int] = field(default_factory=dict)       # species key -> how many
    bullets_used: int = 0
    fright: str = ""            # the species that scared the hunter off, if any

    def words(self) -> str:
        """'2 rabbits and a deer'"""
        parts = []
        for key, n in self.bag.items():
            s = SPECIES[key]
            if n == 1:
                parts.append(("an " if s.name[0] in "aeiou" else "a ") + s.name)
            else:
                parts.append(f"{n} {s.plural}")
        if not parts:
            return "nothing"
        return ", ".join(parts[:-1]) + (" and " if len(parts) > 1 else "") + parts[-1]


class Hunt:
    def __init__(self, setup: Setup, rng: random.Random | None = None):
        self.setup = setup
        self.rng = rng or random.Random()
        self.animals: list[Animal] = []
        self.bullets = setup.bullets
        self.time_left = setup.seconds
        self.shot_lb = 0
        self.bag: dict[str, int] = {}
        self.over = ""              # "", "time", "bullets", "fright", "stopped"
        self.fright = ""
        self.next_spawn = 0.5
        self.choices = wildlife(setup.habitat, setup.winter)

    # ---- time passing -----------------------------------------------------------------
    def update(self, dt: float, view_x: float) -> None:
        if self.over:
            return
        self.time_left = max(0.0, self.time_left - dt)
        self.next_spawn -= dt
        if self.next_spawn <= 0:
            self.spawn(view_x)
            self.next_spawn = self.rng.uniform(1.2, 2.8) * (1.6 if self.setup.winter else 1)
        for a in list(self.animals):
            if a.down:
                a.down += dt
                if a.down > 1.2:
                    self.animals.remove(a)
                continue
            if a.charge:
                a.charge += dt
                a.step += dt * 3
                if a.charge >= CHARGE_SECS:
                    self.fright, self.over = a.species.key, "fright"
                    return
                continue
            speed = a.species.speed * LANES[a.lane][1] * (2.2 if a.startled else 1)
            a.x += a.direction * speed * dt
            a.step += dt * (2.5 if a.startled else 1.5)
            if a.species.dangerous and not a.startled and view_x < a.x < view_x + VIEW_W \
                    and self.rng.random() < 0.12 * dt:
                a.charge = 0.001
            if a.x < -300 or a.x > WORLD_W + 300:
                self.animals.remove(a)
        if self.time_left <= 0:
            self.over = "time"

    def spawn(self, view_x: float) -> None:
        if sum(1 for a in self.animals if not a.down) >= MAX_ANIMALS or not self.choices:
            return
        keys, weights = zip(*self.choices)
        sp = SPECIES[self.rng.choices(keys, weights)[0]]
        lane = self.rng.choice([1, 2] if sp.big else [0, 1, 2])
        # just out of sight, walking into view (or anywhere off-screen in the wide land)
        if self.rng.random() < 0.7:
            left = self.rng.random() < 0.5
            x = view_x - 120 if left else view_x + VIEW_W + 120
            direction = 1 if left else -1
        else:
            x = self.rng.uniform(0, WORLD_W)
            if view_x - 150 < x < view_x + VIEW_W + 150:
                x = (x + VIEW_W + 400) % WORLD_W
            direction = self.rng.choice([-1, 1])
        self.animals.append(Animal(sp, max(-200, min(WORLD_W + 200, x)), lane, direction, sp.hits))

    # ---- the player ----------------------------------------------------------------------
    def shoot(self, wx: float, wy: float) -> Shot:
        if self.over or self.bullets <= 0:
            return Shot()
        self.bullets -= 1
        shot = Shot()
        # the nearest animal in front gets the bullet
        for a in sorted((a for a in self.animals if not a.down),
                        key=lambda a: (a.ground, a.charge), reverse=True):
            if a.hit(wx, wy):
                a.hp -= 1
                shot.animal = a
                if a.hp <= 0:
                    a.down = 0.001
                    a.charge = 0
                    shot.down, shot.lb = True, self.rng.randint(*a.species.meat)
                    self.shot_lb += shot.lb
                    self.bag[a.species.key] = self.bag.get(a.species.key, 0) + 1
                break
        for a in self.animals:                  # the bang scares animals nearby
            if not a.down and not a.charge and abs(a.x - wx) < STARTLE_RADIUS:
                a.startled = True
                a.direction = 1 if a.x >= wx else -1
        if self.bullets <= 0 and not self.over:
            self.over = "bullets"
        return shot

    def stop(self) -> None:
        if not self.over:
            self.over = "stopped"

    @property
    def too_much(self) -> bool:
        return self.shot_lb > self.setup.carry_lb

    def result(self) -> Result:
        carried = min(self.shot_lb, self.setup.carry_lb)
        if self.fright:
            carried //= 2               # they hurried back with what they could grab
        return Result(self.shot_lb, carried, self.shot_lb - carried, dict(self.bag),
                      self.setup.bullets - self.bullets, self.fright)
