"""Things that happen on the way. Each day of travel may bring at most one event.

An event has a chance per day and a condition. Its effect changes the game and
returns what to show. Events with choices set `game.pending` to their key, and the
answer comes back through CHOICES[key].
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable

from . import world

# rivers below the lakes: where the cat boat floats by
YUKON_LEGS = {"bennett", "miles_canyon", "hootalinqua", "five_finger", "fort_selkirk",
              "teslin", "pelly_banks", "stewart_river"}


@dataclass
class Ev:
    key: str
    title: str
    text: str
    lose_day: bool = False
    choices: list[tuple[str, str]] = field(default_factory=list)
    voice: str = ""             # a clip of the quoted words (voices.py)
    portrait: str = ""          # who says them (portraits.py)


@dataclass
class Kind:
    key: str
    chance: float                                  # per day, when the condition holds
    when: Callable[..., bool]                      # (game, activity, leg) -> bool
    apply: Callable[..., Ev]                       # (game, rng) -> Ev


def _someone(g, rng):
    return rng.choice(g.living)


def _storm(g, rng):
    g.write("A storm kept us in our tents all day.")
    return Ev("storm", "Storm!", "Wind and rain (or snow) all day. You can't travel.", True)


def _ankle(g, rng):
    p = _someone(g, rng)
    p.health = max(1, p.health - 15)
    g.write(f"{p.name} twisted an ankle on the rocks.")
    return Ev("ankle", "Ouch!", f"{p.name} twisted an ankle. Resting would help.")


def _sick(g, rng):
    p = _someone(g, rng)
    p.sick = True
    g.write(f"{p.name} is sick with a fever.")
    return Ev("sick", "Sickness", f"{p.name} has a fever. Rest and medicine help.")


def _lost(g, rng):
    g.write("We lost the trail and spent the day finding it again.")
    return Ev("lost", "Lost the trail", "You wander in the wrong direction all day.", True)


def _horse_runs(g, rng):
    g.supplies["horses"] -= 1
    g.write("One of our horses ran off in the night and we never found it.")
    return Ev("horse_runs", "Runaway horse", "A horse ran off in the night.")


def _berries(g, rng):
    lb = rng.randint(10, 30)
    g.supplies["food"] += lb
    g.days_since_fresh = 0
    g.write(f"We found a patch of blueberries and picked {lb} lb!")
    return Ev("berries", "Berries!", f"A hillside covered in blueberries: {lb} lb of fresh food.")


def _fish(g, rng):
    lb = rng.randint(20, 50)
    g.supplies["food"] += lb
    g.days_since_fresh = 0
    g.write(f"The salmon are running! We caught {lb} lb of fish.")
    return Ev("fish", "Salmon!", f"Salmon are swimming up the river. You catch {lb} lb.")


def _leak(g, rng):
    g.write("Our boat sprang a leak. We spent the day fixing it with pine pitch.")
    return Ev("leak", "Leak!", "The boat is leaking. You stop to patch it.", True)


def _sandbar(g, rng):
    g.write("We ran aground on a sandbar and spent the day pushing the boat off.")
    return Ev("sandbar", "Stuck!", "The boat is stuck on a sandbar.", True)


def _mosquitoes(g, rng):
    for p in g.living:
        p.health = max(1, p.health - 3)
    g.write("Clouds of mosquitoes all day. Nobody slept.")
    return Ev("mosquitoes", "Mosquitoes!", "Clouds of mosquitoes bite everyone all day.")


def _stranger(g, rng):
    if rng.random() < 0.5:
        g.supplies["food"] += 40
        g.write("A family going home gave us 40 lb of flour they didn't need.")
        return Ev("stranger", "A kind stranger", "A family heading home gives you 40 lb of flour.")
    g.supplies["medicine"] += 1
    g.write("A doctor on the trail gave us a medicine kit.")
    return Ev("stranger", "A kind stranger", "A travelling doctor gives you a medicine kit.")


def _pickpocket(g, rng):
    lost = round(g.money * 0.1, 2)
    g.flags.append("robbed")
    g.money = round(g.money - lost, 2)
    g.write(f"Someone picked our pocket in the crowd: ${lost:,.2f} gone!")
    return Ev("pickpocket", "Thief!", f"In the crowd someone steals ${lost:,.2f}. "
              "Soapy Smith's gang works this trail.")


def _avalanche(g, rng):
    lost = g.supplies["food"] // 6
    g.supplies["food"] -= lost
    g.write(f"An avalanche roared down the mountain near us. We dug out, but lost {lost:,} lb of food.")
    return Ev("avalanche", "Avalanche!", "Snow slides down the mountain! Everyone gets "
              f"out safely, but {lost:,} lb of food is buried.", True)


def _frostbite(g, rng):
    p = _someone(g, rng)
    p.health = max(1, p.health - 10)
    g.write(f"{p.name}'s fingers are frostbitten. We need warmer clothes.")
    return Ev("frostbite", "Frostbite", f"{p.name} has frostbitten fingers. "
              "Everyone needs a set of warm clothes.")


def _dog(g, rng):
    g.flags.append("dog")
    g.write("A big shaggy dog followed us all day, so we fed it. Now it's ours! "
            "It's good at finding rabbits.")
    return Ev("dog", "A new friend", "A shaggy sled dog follows you and won't leave. "
              "It joins the party, and helps when you hunt!")


def _lights(g, rng):
    g.write("Tonight the northern lights danced green and purple across the whole sky.")
    return Ev("lights", "Northern lights", "Green and purple lights ripple across the "
              "night sky. Everyone stays up to watch.")


def _kitten(g, rng):
    from . import voices
    return Ev("kitten", "A boat full of cats!",
              "A man floats by on a raft piled with crates of cats and kittens. He's taking "
              f"them to Dawson to sell to lonely miners. '{voices.words('kitten')}'",
              choices=[("yes", "Buy a kitten ($5)"), ("no", "No, thank you")],
              voice=voices.line("kitten"), portrait="extra/cat_seller")


def _kitten_answer(g, choice, rng):
    if choice == "yes" and g.money >= 5:
        g.money -= 5
        g.flags.append("kitten")
        g.write("We bought a kitten from the cat man! She's grey and fluffy and sleeps "
                "on the flour sacks.")
        return "A kitten!", "The kitten curls up on the flour sacks and purrs."
    g.flags.append("no_kitten")
    g.write("A man floated by with a raft full of cats, going to sell them in Dawson.")
    return "Goodbye, cats", "The cat raft floats away down the river, meowing."


CHOICES = {"kitten": _kitten_answer}


def _summer(g):
    return g.day.month in (6, 7, 8)


KINDS = [
    Kind("storm", 0.03, lambda g, a, l: a in ("foot", "boat"), _storm),
    Kind("ankle", 0.02, lambda g, a, l: a == "foot", _ankle),
    Kind("sick", 0.015, lambda g, a, l: a in ("foot", "boat", "paid"), _sick),
    Kind("lost", 0.015, lambda g, a, l: a == "foot" and l.mode == world.TRAIL, _lost),
    Kind("horse_runs", 0.01, lambda g, a, l: a == "foot" and g.supplies["horses"] > 0, _horse_runs),
    Kind("berries", 0.03, lambda g, a, l: a == "foot" and g.day.month in (7, 8), _berries),
    Kind("fish", 0.04, lambda g, a, l: a == "boat" and g.day.month in (7, 8, 9), _fish),
    Kind("leak", 0.02, lambda g, a, l: a == "boat", _leak),
    Kind("sandbar", 0.02, lambda g, a, l: l.mode in (world.BOAT, world.RIVERBOAT, world.UPRIVER), _sandbar),
    Kind("mosquitoes", 0.04, lambda g, a, l: a in ("foot", "boat") and _summer(g), _mosquitoes),
    Kind("stranger", 0.01, lambda g, a, l: a in ("foot", "boat"), _stranger),
    Kind("pickpocket", 0.08, lambda g, a, l: l.start in ("skagway", "dyea")
         and g.money > 20 and not g.flag("robbed"), _pickpocket),
    Kind("avalanche", 0.05, lambda g, a, l: l.start == "dyea" and g.day.month in (3, 4), _avalanche),
    Kind("frostbite", 0.05, lambda g, a, l: a == "foot" and world.is_winter(g.day)
         and g.supplies["clothing"] < len(g.living), _frostbite),
    Kind("dog", 0.01, lambda g, a, l: a == "foot" and not g.flag("dog"), _dog),
    Kind("lights", 0.01, lambda g, a, l: g.day.month in (9, 10, 11, 12, 1, 2, 3)
         and a in ("foot", "boat", "camp"), _lights),
    Kind("kitten", 0.08, lambda g, a, l: a == "boat" and l.start in YUKON_LEGS
         and not g.flag("kitten") and not g.flag("no_kitten"), _kitten),
]


def roll(g, rng: random.Random, activity: str, leg) -> Ev | None:
    """At most one event today, picked in random order."""
    kinds = [k for k in KINDS if k.when(g, activity, leg)]
    rng.shuffle(kinds)
    for k in kinds:
        if rng.random() < k.chance:
            return k.apply(g, rng)
    return None
