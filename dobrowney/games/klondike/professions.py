"""Who the travellers are (#31): professions and their perks, age, gender, hometown, and
companions met in towns who can join the party (plain Python, no pygame).

A perk helps the whole party while someone living has that profession; two travellers
with the same profession don't double it. Everyone brings savings (world.MONEY_EACH),
more or less by profession and age.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from . import world


@dataclass(frozen=True)
class Profession:
    key: str
    name: str
    perk: str                    # what it does, for the player
    money: int = 0               # brings this much more (or less) than the usual savings


PROFESSIONS: dict[str, Profession] = {p.key: p for p in [
    Profession("carpenter", "Carpenter", "builds a boat in half the time"),
    Profession("doctor", "Doctor", "sick travellers get better faster, and medicine lasts "
               "twice as long", 100),
    Profession("hunter", "Hunter", "hunting and fishing bring back more food", -50),
    Profession("packer", "Packer", "the party carries more on the trail (fewer trips over "
               "the passes)", -50),
    Profession("cook", "Cook", "the party eats a little less", -50),
    Profession("riverman", "Riverman", "running rapids is much safer", -50),
    Profession("prospector", "Prospector", "test holes tell the truth better, and more "
               "gold comes out of the sluice box"),
    Profession("shopkeeper", "Shopkeeper", "a business in Dawson earns more", 100),
    Profession("banker", "Banker", "brings much more money, but carries less and tires "
               "faster on foot", 400),
    Profession("reporter", "Newspaper reporter", "stories collected are worth more points, "
               "writes about every new place, and has a sharp eye for swindlers"),
]}
AGE_MONEY = {"young": -50, "grown-up": 0, "older": 100}
AGE_NAMES = {"young": "Young", "grown-up": "Grown-up", "older": "Older"}
GENDER_NAMES = {"woman": "Woman", "man": "Man"}
HOMETOWNS = ["Winnipeg", "Toronto", "Montreal", "Halifax", "Victoria", "Regina", "Seattle",
             "San Francisco", "Chicago", "New York", "London, England", "Glasgow, Scotland"]
NAMES = {"woman": ["Ada", "Cora", "Mabel", "Hattie", "Ruth", "Flora", "Lena", "Opal", "Iris",
                   "Josie", "Nell", "Etta"],
         "man": ["Ben", "Walter", "Henry", "Eli", "Frank", "Otto", "Amos", "Jack", "Silas",
                 "Theo", "Hugo", "Ned"]}


def savings(profession: str, age: str) -> float:
    """What one traveller brings."""
    p = PROFESSIONS.get(profession)
    return world.MONEY_EACH + (p.money if p else 0) + AGE_MONEY.get(age, 0)


def start_money(travellers: list[dict]) -> float:
    """The party's money: shared (tent, pots) plus everyone's savings."""
    return world.MONEY_SHARED + sum(savings(t.get("profession", ""), t.get("age", "grown-up"))
                                    for t in travellers)


def has(g, key: str) -> bool:
    """Someone living in the party has this profession (its perk works)."""
    return any(p.profession == key for p in g.living)


def portraits_for(gender: str, age: str) -> list[str]:
    from .portraits import PER_SET
    return [f"party/{gender}-{age}-{n}" for n in range(1, PER_SET + 1)]


def random_traveller(rng: random.Random, taken_names=()) -> dict:
    """'Make one for me': a whole traveller, picked at random."""
    gender = rng.choice(list(GENDER_NAMES))
    age = rng.choice(list(AGE_NAMES))
    names = [n for n in NAMES[gender] if n not in taken_names] or NAMES[gender]
    return {"name": rng.choice(names), "gender": gender, "age": age,
            "profession": rng.choice(list(PROFESSIONS)), "hometown": rng.choice(HOMETOWNS),
            "portrait": rng.choice(portraits_for(gender, age))}


# ---- companions waiting in towns ----------------------------------------------------------
@dataclass(frozen=True)
class Companion:
    key: str
    place: str
    name: str
    gender: str
    age: str
    profession: str
    hometown: str
    portrait: str
    says: str                    # why they'd like to come
    asks: str                    # "money" or "food"
    amount: int                  # dollars or lb


COMPANIONS: dict[str, Companion] = {c.key: c for c in [
    Companion("clara", "regina", "Clara Holt", "woman", "grown-up", "reporter", "Toronto",
              "party/woman-grown-up-3",
              "I'm writing about the gold rush for a Toronto newspaper. Share your food with "
              "me on the way north, and I'll keep my eyes open for you. Nothing gets past a "
              "reporter!", "food", 100),
    Companion("mabel", "vancouver", "Mabel Quinn", "woman", "grown-up", "cook", "Victoria",
              "party/woman-grown-up-2",
              "I cooked in a logging camp for six years. Pay my steamer fare north, and I'll "
              "cook for your whole party all the way to Dawson.", "money", 40),
    Companion("louis", "skagway", "Louis Ferland", "man", "grown-up", "packer", "Montreal",
              "party/man-grown-up-3",
              "I've carried loads over this pass all spring. Share your food with me, and I'll "
              "help carry your outfit to the lakes.", "food", 150),
    Companion("nils", "bennett", "Nils Ostrander", "man", "older", "riverman", "Seattle",
              "party/man-older-1",
              "I worked the logging rivers back home for thirty years. Feed me on the way, and "
              "I'll steer your boat through the rapids.", "food", 150),
    Companion("baptiste", "edmonton", "Baptiste Laroque", "man", "grown-up", "hunter",
              "St. Albert", "party/man-grown-up-1",
              "My family has hunted this country for a long time. Pay me a little, and I'll "
              "keep your pot full of meat on the long trail north.", "money", 60),
    Companion("hattie", "wrangell", "Hattie Burke", "woman", "young", "carpenter", "Portland",
              "party/woman-young-2",
              "My father taught me to build boats. Pay my fare up the river, and I'll build "
              "you a good one when we get there.", "money", 40),
    Companion("dr_price", "ashcroft", "Dr. Ellen Price", "woman", "older", "doctor", "Toronto",
              "party/woman-older-2",
              "Someone has to look after you gold-seekers. Share your food with me and I'll "
              "come along with my medicine bag.", "food", 120),
]}


def companions_at(place: str | None) -> list[Companion]:
    return [c for c in COMPANIONS.values() if c.place == place]


def price(c: Companion) -> str:
    return f"${c.amount}" if c.asks == "money" else f"{c.amount} lb of food"
