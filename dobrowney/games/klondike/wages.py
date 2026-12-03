"""Working for wages in Dawson (#36): a season of jobs, a week at a time (plain Python).

In Dawson's "Work for wages", the party picks a job each week for SEASON_WEEKS weeks:

    shovel    shovel gravel on someone's claim: the best pay, very tiring
    wood      cut firewood for the steamboats and cabins: paid by the cord, tiring
              (stacking it neatly yourself, core/woodpile.py, pays more)
    freight   carry freight from the riverboats to the stores and creeks: paid by the
              load (horses carry more), so the pay jumps about
    cabins    build cabins: better pay with a carpenter in the party
    town      a week of odd jobs in town (a little pay, a little rest, and something to see)
    rest      no pay, but everyone gets their strength back

Dawson is a dear town, so each week's bill (rent, and food once your own runs out) comes
out of the pay (dawson.bill). What's left at the end is what you take home. Each week goes
into the pay book (`Game.work["book"]`), so the player can see where the money went.

Everything is kept in `Game.work` (a plain dict, so it saves with the game).
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import timedelta

from .dawson import Refused, Report, bill, food_price, health, town_sight
from .professions import has
from .state import Game

SEASON_WEEKS = 12
DAYS = 6                         # working days in a week (Sunday off)


@dataclass(frozen=True)
class Job:
    key: str
    name: str                    # on the button
    about: str                   # the pay and the work, for the player
    hurt: tuple[int, int]        # health change for each traveller in a week
    tools: bool = False          # needs the party's tools (an axe, a saw, a hammer)


JOBS: dict[str, Job] = {j.key: j for j in [
    Job("shovel", "Shovel on a claim", "about $15 a day; very tiring", (-9, -4)),
    Job("wood", "Cut firewood", "$10 a cord (about a day's work); tiring", (-6, -2), tools=True),
    Job("freight", "Carry freight", "$12 a load; some weeks more loads than others",
        (-5, -1)),
    Job("cabins", "Build cabins", "about $11 a day ($16 with a carpenter)", (-4, -1),
        tools=True),
    Job("town", "A week in town", "odd jobs: a little pay and a little rest", (3, 7)),
    Job("rest", "Rest", "no pay, but everyone gets stronger", (8, 14)),
]}
SHOVEL_DAY = 15.0                # what most claim owners paid in 1898
CORD = 10.0                      # dollars a cord of firewood
CORDS_A_DAY = 1.0                # what a healthy worker cuts and stacks
LOAD = 12.0                      # dollars a load of freight
LOADS = (4, 7)                   # loads a worker carries in a week
HORSE_LOADS = 3                  # more loads a week for each horse
CABIN_DAY, CARPENTER_DAY = 11.0, 16.0
ODD_JOB_DAY = 4.0


def start(g: Game) -> None:
    g.work = {"week": 1, "price": 1.0, "pay": 0.0, "bills": 0.0, "rent": 0.0, "food": 0.0,
              "book": []}
    g.write("We looked for work in Dawson. There are plenty of jobs, and plenty to pay for.")


def active(g: Game) -> bool:
    return bool(g.work) and not g.over


def workers(g: Game) -> float:
    """How many workers the party has: the weak (under 50) count as half, and the very
    weak (under 30) can't work at all."""
    return sum(1.0 if p.health >= 50 else 0.5 for p in g.living if p.health >= 30)


def price(g: Game) -> float:
    return food_price(g, g.work["price"])


def can_do(g: Game, job: str) -> str:
    if not active(g):
        return "You're not working for wages."
    j = JOBS.get(job)
    if j is None:
        return "There's no such job."
    if j.tools and not g.supplies["tools"]:
        return "You need tools for this job."
    if job not in ("rest", "town") and workers(g) == 0:
        return "Everyone is too weak to work. Rest first."
    return ""


def week(g: Game, job: str, rng: random.Random, stack: float | None = None) -> list[Report]:
    """One week at a job. `stack`: how well the firewood was stacked (0..1, from the
    mini-game; None for the quick way, which is an ordinary week)."""
    why = can_do(g, job)
    if why:
        raise Refused(why)
    w = g.work
    out: list[Report] = []
    pay, text = _pay(g, job, rng, stack, out)
    pay = round(pay, 2)
    g.money = round(g.money + pay, 2)
    cost = price(g)
    b = bill(g, cost)
    w["pay"] = round(w["pay"] + pay, 2)
    w["bills"] = round(w["bills"] + b.total, 2)
    w["rent"] = round(w["rent"] + b.rent, 2)
    w["food"] = round(w["food"] + b.food, 2)
    w["book"].append({"week": w["week"], "job": job, "pay": pay, "bill": b.total})
    out.insert(0, Report(f"Week {w['week']}: {JOBS[job].name.lower()}",
                         f"{text} The week's bill: {b.words(cost)}. You kept "
                         f"${pay - b.total:,.0f}." if pay >= b.total else
                         f"{text} The week's bill: {b.words(cost)}. That's "
                         f"${b.total - pay:,.0f} more than you earned."))
    g.write(f"{text} Our bill: ${b.total:,.0f}.")
    if not b.fed:
        out.append(Report("Hungry", "You couldn't pay for enough food this week. Everyone "
                          "is weak with hunger."))
    g.day += timedelta(days=7)
    died = health(g, *JOBS[job].hurt, rng, b.fed)
    if died:
        out.append(Report("Sad news", "", died=died))
    if job == "town" and g.living:
        sight = town_sight(g, rng)
        if sight:
            out.append(sight)
    elif g.living:
        out += _happenings(g, job, rng)
    w["week"] += 1
    if g.living and w["week"] > SEASON_WEEKS:
        out.append(end_season(g))
    return out


def _pay(g: Game, job: str, rng: random.Random, stack: float | None,
         out: list[Report]) -> tuple[float, str]:
    """The week's pay and what happened."""
    hands = workers(g)
    if job == "shovel":
        pay = SHOVEL_DAY * DAYS * hands * rng.uniform(0.9, 1.1)
        if rng.random() < 0.08:
            pay /= 2
            out.append(Report("Half pay", "The claim you worked on ran out of gold, and the "
                              "owner could only pay half your wages. Even wages aren't "
                              "always safe!"))
            g.write("The claim we shovelled on ran out of gold. Half pay this week.")
        return pay, f"You shovelled gravel on a claim on Bonanza Creek and earned ${pay:,.0f}."
    if job == "wood":
        from dobrowney.core import woodpile
        factor = woodpile.pay_factor(stack) if stack is not None else 1.0
        cords = round(CORDS_A_DAY * DAYS * hands * rng.uniform(0.85, 1.15) * factor, 1)
        pay = cords * CORD
        neat = {True: " Your stack was so neat that the buyer paid for every bit of it.",
                False: " Your stack was loose and gappy, so it measured less."}
        note = "" if stack is None or 0.9 < factor < 1.1 else neat[factor >= 1.1]
        return pay, (f"You cut and stacked {cords:g} cords of firewood for the steamboats and "
                     f"earned ${pay:,.0f}.{note}")
    if job == "freight":
        horses = g.supplies.get("horses", 0)
        loads = round(hands * rng.uniform(*LOADS)) + HORSE_LOADS * horses
        pay = loads * LOAD
        with_horses = f" (your horse{'s' if horses > 1 else ''} helped)" if horses else ""
        return pay, (f"You carried {loads} loads of freight from the riverboats to the "
                     f"stores{with_horses} and earned ${pay:,.0f}.")
    if job == "cabins":
        rate = CARPENTER_DAY if has(g, "carpenter") else CABIN_DAY
        pay = rate * DAYS * hands * rng.uniform(0.9, 1.1)
        who = " With a carpenter leading, people paid extra." if has(g, "carpenter") else ""
        return pay, f"You built a log cabin for a miner and earned ${pay:,.0f}.{who}"
    if job == "town":
        pay = ODD_JOB_DAY * DAYS * hands * rng.uniform(0.8, 1.2)
        return pay, f"You spent a week in town doing odd jobs and earned ${pay:,.0f}."
    return 0.0, "You rested all week: slept, mended clothes, and cooked proper meals."


def _happenings(g: Game, job: str, rng: random.Random) -> list[Report]:
    w = g.work
    r = rng.random()
    if r < 0.08 and job != "rest":
        p = rng.choice(g.living)
        p.health = max(1, p.health - 15)
        how = {"shovel": "hurt their back lifting rocks", "wood": "cut their foot with the axe",
               "freight": "twisted an ankle under a heavy pack",
               "cabins": "hit their thumb with the hammer", "town": "slipped in the mud"}[job]
        g.write(f"{p.name} {how}.")
        return [Report("Ouch!", f"{p.name} {how}. A week of rest would help.")]
    if r < 0.18:
        up = rng.random() < 0.5
        w["price"] = round(min(1.6, max(0.6, w["price"] * (1.3 if up else 0.75))), 2)
        return [Report("News from Dawson", "Food prices went " +
                       ("up: a steamboat is late." if up else
                        "down: a steamboat came in full of food.") +
                       f" Food is ${price(g):.2f} a pound now.")]
    if r < 0.24 and job in ("wood", "freight"):
        bonus = 25 * len(g.living)
        g.money = round(g.money + bonus, 2)
        w["pay"] = round(w["pay"] + bonus, 2)
        w["book"][-1]["pay"] = round(w["book"][-1]["pay"] + bonus, 2)
        who = "A steamboat captain" if job == "wood" else "A storekeeper"
        g.write(f"{who} was so pleased with our work that he paid a ${bonus} bonus.")
        return [Report("A bonus!", f"{who} is so pleased with your work that he pays you a "
                       f"${bonus} bonus!")]
    return []


def end_season(g: Game) -> Report:
    """The season is over: what you earned, what Dawson took, and what you take home."""
    w = g.work
    kept = w["pay"] - w["bills"]
    g.over = "won"
    from .engine import score
    head = (f"The season is over. You earned ${w['pay']:,.0f}, and Dawson's bills took "
            f"${w['bills']:,.0f} (rent ${w['rent']:,.0f}, food ${w['food']:,.0f}). ")
    head += (f"You take home ${kept:,.0f} more than you came with." if kept >= 0 else
             f"The bills were ${-kept:,.0f} more than your pay.")
    g.ending = f"{head} {score(g)['title']}"
    g.write(g.ending)
    if g.flag("kitten"):
        g.write("Someone offered us an ounce of gold for our kitten. No way!")
    return Report("Payday is over", g.ending)


def book_rows(g: Game) -> list[tuple[str, str, str, str]]:
    """The pay book, for the screen: week, job, pay, bill."""
    return [(str(r["week"]), JOBS[r["job"]].name, f"${r['pay']:,.0f}", f"${r['bill']:,.0f}")
            for r in g.work.get("book", [])]
