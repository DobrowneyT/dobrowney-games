"""The busy hour: serving customers at a counter (rules only, no pygame): any game can use it.

Customers come to the counter, one to a spot, each wanting one of the goods on the shelf.
The player picks a good; it goes to the customer who has waited longest for that good. A
customer who waits too long gives up and leaves. Picking something nobody wants is a
mistake (no harm done, but it counts against a perfect hour).

    counter = Counter(["bread", "pie", "buns"], random.Random(1))
    counter.step(dt)              # the clock, customers coming and giving up
    counter.serve("pie")          # the customer served (None: nobody wanted it)
    counter.done, counter.score() # 0..1: served out of those who came
    sales_factor(counter.score()) # what that does to the week's sales (1.0: ordinary)
"""
from __future__ import annotations

import random
from dataclasses import dataclass

SPOTS = 4
TIME_LIMIT = 60.0               # seconds
ARRIVE = (1.4, 3.0)             # seconds between customers
PATIENCE = (7.0, 11.0)          # how long a customer waits
MISTAKE = 0.03                  # each wrong pick takes this off the score


@dataclass
class Customer:
    spot: int
    want: str
    patience: float
    look: int                   # how they look (the scene picks a hat, a coat colour...)
    waited: float = 0.0

    @property
    def left(self) -> float:
        """How much patience is left, 1 (just came) to 0 (giving up)."""
        return max(0.0, 1 - self.waited / self.patience)


class Counter:
    def __init__(self, goods: list[str], rng: random.Random | None = None, spots: int = SPOTS,
                 time_limit: float = TIME_LIMIT, patience: tuple[float, float] = PATIENCE):
        self.goods = list(goods)
        self.rng = rng or random.Random()
        self.spots = spots
        self.time_limit = time_limit
        self.patience = patience
        self.customers: list[Customer] = []
        self.time = 0.0
        self.next_in = 0.5
        self.served = 0
        self.lost = 0
        self.mistakes = 0
        self.events: list[tuple[str, Customer]] = []   # ("came" | "served" | "left", who)

    @property
    def done(self) -> bool:
        return self.time >= self.time_limit

    @property
    def time_left(self) -> float:
        return max(0.0, self.time_limit - self.time)

    def free_spots(self) -> list[int]:
        taken = {c.spot for c in self.customers}
        return [s for s in range(self.spots) if s not in taken]

    def step(self, dt: float) -> None:
        if self.done:
            return
        self.time = min(self.time_limit, self.time + dt)
        for c in list(self.customers):
            c.waited += dt
            if c.waited >= c.patience:
                self.customers.remove(c)
                self.lost += 1
                self.events.append(("left", c))
        self.next_in -= dt
        free = self.free_spots()
        if self.next_in <= 0 and free and not self.done:
            c = Customer(self.rng.choice(free), self.rng.choice(self.goods),
                         self.rng.uniform(*self.patience), self.rng.randrange(1000))
            self.customers.append(c)
            self.events.append(("came", c))
            self.next_in = self.rng.uniform(*ARRIVE)

    def serve(self, good: str) -> Customer | None:
        if self.done:
            return None
        wanting = [c for c in self.customers if c.want == good]
        if not wanting:
            self.mistakes += 1
            return None
        c = max(wanting, key=lambda c: c.waited)
        self.customers.remove(c)
        self.served += 1
        self.events.append(("served", c))
        return c

    def score(self) -> float:
        """Served out of everyone who came and was served or gave up (the ones still
        waiting at the end don't count), less a little for each mistake."""
        seen = self.served + self.lost
        if not seen:
            return 0.0
        return round(max(0.0, self.served / seen - MISTAKE * self.mistakes), 3)


def sales_factor(score: float) -> float:
    """A perfect busy hour brings 25% more sales than an ordinary week; a poor one less."""
    return round(0.75 + 0.5 * max(0.0, min(1.0, score)), 3)


def verdict(score: float) -> str:
    if score >= 0.9:
        return "Wonderful service! Everyone will tell their friends."
    if score >= 0.7:
        return "Good service: most customers went away happy."
    if score >= 0.45:
        return "Some customers gave up waiting."
    return "Lots of customers gave up and went somewhere else."
