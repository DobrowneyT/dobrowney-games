"""Which picture goes with whom (plain Python). The pictures are old photographs (made by
tools/make_klondike_portraits.py) in assets/klondike/portraits/<name>.jpg.

    people/<person key>    everyone you meet (people.py)
    extra/<speaker>        others who speak in pop-ups (the cat man, the con man)
    party/<gender>-<age>-<n>   to choose from for your own travellers
"""
from __future__ import annotations

from .people import PEOPLE

GENDERS = ("woman", "man")
AGES = ("young", "grown-up", "older")
PER_SET = 3
PARTY = [f"party/{g}-{a}-{n}" for g in GENDERS for a in AGES for n in range(1, PER_SET + 1)]
EXTRA = {"cat_seller": "extra/cat_seller", "conman": "extra/conman"}
SPEAKERS = {"mountie": "people/mountie_wp", **EXTRA}


def person(key: str) -> str:
    return f"people/{key}"


def everyone() -> list[str]:
    return [person(k) for k in PEOPLE] + list(EXTRA.values()) + PARTY


def default_party(n: int) -> list[str]:
    """A mix to start with (grown-ups, women and men in turn); the player can change them."""
    order = [p for p in PARTY if "grown-up" in p]
    mixed = [p for pair in zip(order[:PER_SET], order[PER_SET:]) for p in pair]
    return [mixed[i % len(mixed)] for i in range(n)]


def parts(pic: str) -> tuple[str, str, int]:
    """'party/woman-grown-up-2' -> ('woman', 'grown-up', 2)."""
    gender, rest = pic.removeprefix("party/").split("-", 1)
    age, n = rest.rsplit("-", 1)
    return gender, age, int(n)


def in_set(gender: str, age: str, n: int = 1) -> str:
    return f"party/{gender}-{age}-{(n - 1) % PER_SET + 1}"


def step_in_set(current: str, by: int) -> str:
    """The next picture of the same gender and age."""
    gender, age, n = parts(current)
    return in_set(gender, age, n + by)


def step(current: str, by: int) -> str:
    i = PARTY.index(current) if current in PARTY else 0
    return PARTY[(i + by) % len(PARTY)]
