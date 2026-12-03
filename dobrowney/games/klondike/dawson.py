"""Life in Dawson during the season (plain Python, no pygame): what the three Dawson paths
share (a gold claim, goldfields.py; wages, wages.py; a business).

    Report, Refused        a piece of news for the player; "not allowed now" (str says why)
    eat(g, days)           the party eats from its own food
    health(g, lo, hi, ...) everyone's health after some days of something
    bill(g, price)         the week's bill in town: rent, and food when your own runs out
    town_sight(g, rng)     something to see on a week in town (each once): Swiftwater Bill's
                           eggs, the cat man, the first steamboat, the post office line...
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from . import world
from .professions import has
from .state import FOOD_PER_DAY, Game

HUNGER_PER_DAY = 2
RENT_EACH = 15                  # dollars a week for a bunk in a crowded cabin in town


def dollars(v: float) -> str:
    """Money for the account books: $1,234 or -$56."""
    return f"-${-v:,.0f}" if v < -0.5 else f"${v:,.0f}"


class Refused(Exception):
    """Not allowed now; str() says why."""


@dataclass
class Report:
    title: str
    text: str
    choices: list[tuple[str, str]] | None = None
    died: list[str] | None = None


def food_day(g: Game) -> float:
    """Food the party eats in a day (less with a cook)."""
    return FOOD_PER_DAY[g.rations] * len(g.living) * (0.9 if has(g, "cook") else 1.0)


def eat(g: Game, days: int) -> bool:
    """Eat for `days`; False if the food ran out."""
    need = round(food_day(g) * days)
    if g.supplies["food"] >= need:
        g.supplies["food"] -= need
        return True
    g.supplies["food"] = 0
    return False


def health(g: Game, change_lo: int, change_hi: int, rng: random.Random, fed: bool,
           days: int = 7) -> list[str]:
    """Everyone's health after some days of this; the names of anyone who died."""
    died = []
    for p in g.living:
        change = rng.randint(change_lo, change_hi) - (0 if fed else HUNGER_PER_DAY * days)
        p.health = max(0, min(100, p.health + change))
        if not p.alive:
            died.append(p.name)
    return died


def food_price(g: Game, factor: float = 1.0) -> float:
    """A pound of food in Dawson now (`factor`: the news has moved prices)."""
    from .engine import dawson_food_price
    return round(dawson_food_price(g) * factor, 2)


@dataclass
class Bill:
    rent: float
    food_lb: int                 # food bought this week
    food: float                  # ... and what it cost
    fed: bool                    # False: not enough food or money

    @property
    def total(self) -> float:
        return round(self.rent + self.food, 2)

    def words(self, price: float) -> str:
        bits = [f"rent ${self.rent:,.0f}"]
        if self.food_lb:
            bits.append(f"food ${self.food:,.0f} ({self.food_lb} lb at ${price:.2f})")
        else:
            bits.append("food: you ate your own")
        return ", ".join(bits)


def bill(g: Game, price: float) -> Bill:
    """A week in town: pay the rent, eat your own food, and buy what's missing (if you
    can). Takes the money and the food."""
    rent = min(g.money, RENT_EACH * len(g.living))
    g.money = round(g.money - rent, 2)
    need = round(food_day(g) * 7)
    own = min(need, g.supplies["food"])
    g.supplies["food"] -= own
    lb = int(min(need - own, g.money // price)) if price > 0 else need - own
    cost = round(lb * price, 2)
    g.money = round(g.money - cost, 2)
    return Bill(rent, lb, cost, own + lb >= need)


# ---- a week in town: things to see (each once) -------------------------------------------
@dataclass(frozen=True)
class Sight:
    key: str
    title: str
    text: str
    diary: str
    summer: bool = False         # only while the river is open


SIGHTS = [
    Sight("eggs", "Swiftwater Bill's eggs",
          "Everyone is talking about Swiftwater Bill Gates. He struck it rich on Eldorado "
          "Creek, and today he bought every egg in Dawson, at a dollar each, to impress a "
          "lady who loves eggs. Now nobody else in town can have an egg for breakfast!",
          "Swiftwater Bill bought every egg in Dawson today, to impress a lady. Nobody else "
          "can have one!"),
    Sight("cats", "Cats for sale!",
          "A man is selling cats on Front Street. Miners living alone in cabins pay an ounce "
          "of gold, sixteen dollars, for a cat to keep them company (and to chase the mice "
          "out of the flour).",
          "A man was selling cats in town for an ounce of gold each. Lonely miners love "
          "them."),
    Sight("steamboat", "A steamboat!",
          "Whistles blow and everyone runs to the river: a steamboat is coming in, loaded "
          "with food, tools and letters from home. The whole town cheers!",
          "A steamboat came in today, and the whole town ran down to the river to cheer.",
          summer=True),
    Sight("post", "The post office line",
          "The line at the post office stretches down the street. People wait for hours, "
          "even days, for a letter from home. Some boys earn money standing in line for "
          "other people!",
          "We waited in the long line at the post office, hoping for letters from home."),
    Sight("woodpile", "The Mounties' woodpile",
          "Behind the police barracks is a huge woodpile. Anyone who breaks the law in "
          "Dawson is sent there to cut firewood for the Mounties' stoves. The Mounties call "
          "it the best way to keep the town honest!",
          "Lawbreakers in Dawson have to cut firewood for the Mounties. The woodpile is "
          "enormous!"),
    Sight("mud", "Mud on Front Street",
          "Front Street is a river of mud. Horses sink to their knees, and people walk on "
          "wooden planks laid along the stores. Everything costs a lot, even a bath!",
          "The mud on Front Street is so deep that horses sink to their knees."),
]


def town_sight(g: Game, rng: random.Random) -> Report | None:
    left = [s for s in SIGHTS if not g.flag(f"town:{s.key}")
            and (not s.summer or world.water_open(g.day))]
    if not left:
        return None
    s = rng.choice(left)
    g.flags.append(f"town:{s.key}")
    g.write(s.diary)
    text = s.text
    if s.key == "cats" and g.flag("kitten"):
        text += " Someone offers you an ounce of gold for your kitten. No way!"
    return Report(s.title, text)
