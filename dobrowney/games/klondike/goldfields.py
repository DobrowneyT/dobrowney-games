"""Staking and working a gold claim on the Klondike creeks (plain Python, no pygame).

After Dawson, "Work a gold claim" opens the creeks: Bonanza, Eldorado, Bear, Hunker,
Sulphur and Dominion, cut into numbered claims ("No. 12 above Discovery") as they really
were. By the time the party arrives most of the creek claims are staked; still open are
the claims far up the creeks and the benches (claims on the hillsides beside them), which
most newcomers ignored and some of which were rich.

1. Prospecting: dig a test hole on an open claim (a day) and pan the gravel: "cents to
   the pan" (5 cents is poor, 50 good, a dollar rich). One pan can mislead; neighbours'
   ground is a clue (the gold lies in hidden pay streaks: a seeded map per game).
2. Staking: record a claim at the Gold Commissioner's office in Dawson ($15, two days).
   One claim per traveller.
3. The season: SEASON_WEEKS weeks on one claim, a choice each week: dig gravel onto the
   dump, build a sluice box, wash the dump for gold, go to town for food, or rest.
   Hire helpers (wages each week). Things happen. At the end the gold is weighed.

Everything is kept in `Game.mine` (a plain dict, so it saves with the game).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from datetime import timedelta

from . import world
from .professions import has
from .state import FOOD_PER_DAY, Game

SEASON_WEEKS = 12
STAKE_FEE = 15
STAKE_DAYS = 2                  # to the Gold Commissioner's office in Dawson and back
SLUICE_COST = 100               # lumber was dear in Dawson
DIG_YARDS = 10                  # cubic yards of gravel a healthy miner digs in a week
WASH_YARDS = 60                 # ... and washes through a sluice box in a week
HAND_PAN_SHARE = 0.25           # gravel left without a sluice: panned by hand, slowly
GOLD_PRICE = 16.0               # dollars an ounce in 1898
TOWN_WEEKS_OF_FOOD = 4          # "go to town" buys this much food
MAX_HELPERS = 3
SALE_PER_CENT = 30              # what buyers pay for a claim, per cent to the pan

# ---- the creeks ----------------------------------------------------------------------
# Map coordinates: a 760 x 680 sheet, north at the top, Dawson at the top left.


@dataclass(frozen=True)
class Creek:
    key: str
    name: str
    path: tuple[tuple[float, float], ...]   # from its mouth to its head
    numbers: tuple[int, ...]                # claim numbers from the mouth up: -3 is "3 below"
    discovery: bool                         # numbered from a Discovery claim ("12 above")
    staked_to: int                          # claims numbered up to this are taken
    richness: float                         # typical cents to the pan in its pay streak
    benches: tuple[int, ...] = ()           # claim numbers with bench claims beside them
    bench_richness: float = 6.0


def _numbers(lo: int, hi: int, discovery: bool) -> tuple[int, ...]:
    return tuple(n for n in range(lo, hi + 1) if discovery or n != 0)


CREEKS: dict[str, Creek] = {c.key: c for c in [
    Creek("bonanza", "Bonanza Creek",
          ((118, 86), (150, 170), (196, 250), (238, 318), (296, 388), (356, 458), (418, 540)),
          _numbers(-10, 24, True), True, 15, 5.0, (4, 6, 8, 10, 12), 11.0),
    Creek("eldorado", "Eldorado Creek",
          ((302, 390), (334, 374), (376, 376), (414, 396), (440, 426), (452, 462)),
          _numbers(1, 14, False), False, 14, 60.0, (2, 4, 6), 11.0),
    Creek("bear", "Bear Creek",
          ((300, 94), (308, 160), (322, 220), (338, 272)),
          _numbers(1, 12, False), False, 6, 3.5),
    Creek("hunker", "Hunker Creek",
          ((560, 90), (580, 170), (586, 260), (560, 350), (520, 440), (468, 528)),
          _numbers(-8, 20, True), True, 10, 5.0, (3, 5), 5.0),
    Creek("sulphur", "Sulphur Creek",
          ((206, 670), (262, 662), (312, 646), (352, 624), (390, 602), (420, 584), (442, 566)),
          _numbers(-4, 14, True), True, 6, 5.5),
    Creek("dominion", "Dominion Creek",
          ((748, 664), (668, 640), (590, 612), (514, 576), (470, 556)),
          _numbers(-6, 18, True), True, 8, 5.0),
]}
DAWSON = (52, 64)
DOME = (448, 548)               # King Solomon Dome: the creeks begin around it
KLONDIKE_RIVER = ((52, 64), (118, 86), (210, 96), (300, 94), (420, 84), (560, 90), (756, 112))
YUKON_RIVER = ((20, 0), (40, 64), (30, 200), (16, 680))
INDIAN_RIVER = ((16, 674), (206, 670), (480, 678), (748, 664), (760, 662))

# the first claims on the creeks, by the people who really staked them (August 1896)
REAL_OWNERS = {"bonanza:0": "George Carmack", "bonanza:1": "Skookum Jim",
               "bonanza:-2": "Dawson Charlie", "hunker:0": "Andrew Hunker"}
FIRST = ["Ole", "Pat", "Swede", "Big Alex", "Frank", "Louis", "Tom", "Belle", "Jules", "Nels",
         "Harry", "Kate", "Joe", "Antoine", "Bill", "Annie", "Sam", "Emil", "Charlie", "Ida"]
LAST = ["Larsen", "O'Brien", "Gustafson", "Mackay", "Dubois", "Morin", "Lippy", "Hansen",
        "Stander", "Leduc", "Murphy", "Berry", "Kerr", "Pelletier", "Nolan", "Olsen",
        "Fraser", "McGregor", "Lamont", "Duval"]


def number_name(creek: Creek, n: int) -> str:
    if not creek.discovery:
        return f"No. {n}"
    if n == 0:
        return "Discovery"
    return f"No. {abs(n)} {'above' if n > 0 else 'below'}"


@dataclass(frozen=True)
class Claim:
    id: str                     # "bonanza:12", "bonanza:-3", bench: "bonanza:12:L"
    creek: str
    number: int
    side: str                   # "" on the creek, "L" or "R": a bench on the hillside
    x: float
    y: float

    @property
    def bench(self) -> bool:
        return bool(self.side)

    def name(self) -> str:
        c = CREEKS[self.creek]
        n = number_name(c, self.number)
        if self.bench:
            side = "left" if self.side == "L" else "right"
            return f"Bench claim ({side} hillside) by {n}, {c.name}"
        return f"{n}, {c.name}" + (" Discovery claim" if n == "Discovery" else "")

    def short(self) -> str:
        c = CREEKS[self.creek]
        n = number_name(c, self.number)
        return f"{'bench by ' if self.bench else ''}{n} {c.name.split()[0]}"


def _along(path, k: float) -> tuple[float, float, float, float]:
    """The point k (0..1) of the way along a path, and the direction there."""
    segs = [(a, b, math.dist(a, b)) for a, b in zip(path, path[1:])]
    total = sum(s for _, _, s in segs)
    d = k * total
    for a, b, s in segs:
        if d <= s or (a, b, s) == segs[-1]:
            t = min(1.0, d / s)
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (b[0] - a[0]) / s, (b[1] - a[1]) / s
        d -= s
    raise AssertionError


def _build_claims() -> dict[str, Claim]:
    out = {}
    for c in CREEKS.values():
        n = len(c.numbers)
        for i, num in enumerate(c.numbers):
            x, y, dx, dy = _along(c.path, (i + 0.5) / n)
            out[f"{c.key}:{num}"] = Claim(f"{c.key}:{num}", c.key, num, "", x, y)
            if num in c.benches:
                for side, sign in (("L", 1), ("R", -1)):    # left/right looking downstream
                    bx, by = x + dy * 16 * sign, y - dx * 16 * sign
                    cid = f"{c.key}:{num}:{side}"
                    out[cid] = Claim(cid, c.key, num, side, bx, by)
    return out


CLAIMS: dict[str, Claim] = _build_claims()


def owned_by_others(cid: str) -> bool:
    cl = CLAIMS[cid]
    return not cl.bench and cl.number <= CREEKS[cl.creek].staked_to


def open_claims() -> list[str]:
    return [cid for cid in CLAIMS if not owned_by_others(cid)]


def neighbours(cid: str) -> list[str]:
    """The claims next to this one on the same creek (and the creek claim by a bench)."""
    cl = CLAIMS[cid]
    nums = CREEKS[cl.creek].numbers
    i = nums.index(cl.number)
    out = [f"{cl.creek}:{nums[j]}" for j in (i - 1, i + 1) if 0 <= j < len(nums)]
    if cl.bench:
        out = [f"{cl.creek}:{cl.number}"] + [f"{o}:{cl.side}" for o in out if f"{o}:{cl.side}" in CLAIMS]
    return out


# ---- the hidden gold --------------------------------------------------------------------
_values: dict[int, dict[str, int]] = {}


def values(seed: int) -> dict[str, int]:
    """How rich every claim is (cents to the pan): the game's secret, the same for a seed.
    Along a creek the richness changes gently (a pay streak), with the odd rich pocket."""
    if seed not in _values:
        rng = random.Random(seed)
        out: dict[str, int] = {}
        for c in CREEKS.values():
            for side, mean in (("", c.richness), ("L", c.bench_richness), ("R", c.bench_richness)):
                walk = rng.gauss(0, 0.5)
                for num in c.numbers:
                    walk = walk * 0.75 + rng.gauss(0, 0.45)            # smooth: neighbours alike
                    cid = f"{c.key}:{num}" + (f":{side}" if side else "")
                    if cid not in CLAIMS:
                        continue
                    v = mean * math.exp(walk)
                    if rng.random() < 0.06:
                        v *= 4                                         # a rich pocket
                    out[cid] = max(1, round(v))
        _values[seed] = out
    return _values[seed]


def worth(seed: int, cid: str) -> int:
    return values(seed)[cid]


def rumour(cents: int) -> str:
    """What people say about a claim that's being worked."""
    if cents >= 60:
        return "it's paying very well"
    if cents >= 25:
        return "it pays well"
    if cents >= 10:
        return "it pays a little"
    return "it hardly pays"


def owner(seed: int, cid: str) -> str:
    if cid in REAL_OWNERS:
        return REAL_OWNERS[cid]
    rng = random.Random(f"{seed}:{cid}")
    return f"{rng.choice(FIRST)} {rng.choice(LAST)}"


# ---- the state of things (in Game.mine) ------------------------------------------------------
def start(g: Game, rng: random.Random) -> None:
    g.mine = {"seed": rng.randrange(1_000_000), "tests": {}, "staked": {}, "working": None,
              "week": 0, "dump": 0.0, "sluice": False, "helpers": 0, "gold": 0.0,
              "price": 1.0, "sold": 0.0, "log": []}


def active(g: Game) -> bool:
    return bool(g.mine) and not g.over


def season_on(g: Game) -> bool:
    return active(g) and g.mine["working"] is not None


def tests(g: Game, cid: str) -> list[int]:
    return g.mine["tests"].get(cid, [])


def best_known(g: Game, cid: str) -> float | None:
    t = tests(g, cid)
    return sum(t) / len(t) if t else None


def staked_by(g: Game, cid: str) -> str | None:
    """Who in the party staked it (or None)."""
    return g.mine["staked"].get(cid)


def free_stakers(g: Game) -> list[str]:
    taken = set(g.mine["staked"].values())
    return [p.name for p in g.living if p.name not in taken]


class Refused(Exception):
    """Not allowed now; str() says why."""


@dataclass
class Report:
    title: str
    text: str
    choices: list[tuple[str, str]] | None = None
    died: list[str] | None = None


def _food_day(g: Game) -> float:
    """Food the party eats in a day (less with a cook)."""
    return FOOD_PER_DAY[g.rations] * len(g.living) * (0.9 if has(g, "cook") else 1.0)


def _eat(g: Game, days: int) -> bool:
    """Eat for `days`; False if the food ran out."""
    need = round(_food_day(g) * days)
    if g.supplies["food"] >= need:
        g.supplies["food"] -= need
        return True
    g.supplies["food"] = 0
    return False


HUNGER_PER_DAY = 2


def _health(g: Game, change_lo: int, change_hi: int, rng: random.Random, fed: bool,
            days: int = 7) -> list[str]:
    """Everyone's health after some days of this; the names of anyone who died."""
    died = []
    for p in g.living:
        change = rng.randint(change_lo, change_hi) - (0 if fed else HUNGER_PER_DAY * days)
        p.health = max(0, min(100, p.health + change))
        if not p.alive:
            died.append(p.name)
    return died


def can_test(g: Game, cid: str) -> str:
    """Why a test hole can't be dug here ('' if it can)."""
    if season_on(g):
        return "The season has started: you're working your claim now."
    if owned_by_others(cid):
        return "Someone else owns this claim."
    if not g.supplies["tools"]:
        return "You need tools to dig."
    return ""


def dig_test(g: Game, cid: str, rng: random.Random) -> tuple[int, list[str]]:
    """A day digging a test hole: what one pan of its gravel holds (cents), and anyone who
    died. Record what the player found with `record` (panning carefully finds it all)."""
    why = can_test(g, cid)
    if why:
        raise Refused(why)
    fed = _eat(g, 1)
    g.day += timedelta(days=1)
    died = _health(g, -2, 1, rng, fed, days=1)
    spread = 0.25 if has(g, "prospector") else 0.5                   # one pan can mislead
    sample = worth(g.mine["seed"], cid) * rng.uniform(1 - spread, 1 + spread)
    return max(0, round(sample)), died


def record(g: Game, cid: str, cents: int) -> None:
    g.mine["tests"].setdefault(cid, []).append(int(cents))
    g.write(f"We dug a test hole on {CLAIMS[cid].name()} and panned {cents} cents to the pan.")


def can_stake(g: Game, cid: str) -> str:
    if season_on(g):
        return "The season has started."
    if owned_by_others(cid):
        return "Someone else owns this claim."
    if staked_by(g, cid):
        return f"{staked_by(g, cid)} staked this claim."
    if not free_stakers(g):
        return "Everyone in the party has staked a claim (one each)."
    if g.money < STAKE_FEE:
        return f"Recording a claim costs ${STAKE_FEE}."
    return ""


def stake(g: Game, cid: str, rng: random.Random) -> Report:
    why = can_stake(g, cid)
    if why:
        raise Refused(why)
    who = free_stakers(g)[0]
    g.money = round(g.money - STAKE_FEE, 2)
    fed = _eat(g, STAKE_DAYS)
    g.day += timedelta(days=STAKE_DAYS)
    died = _health(g, -1, 1, rng, fed, days=STAKE_DAYS)
    g.mine["staked"][cid] = who
    name = CLAIMS[cid].name()
    g.write(f"{who} walked to Dawson and recorded {name} at the Gold Commissioner's office "
            f"for ${STAKE_FEE}. It's ours!")
    return Report("Staked!", f"{who} hammers in the corner posts and walks to Dawson to "
                  f"record the claim (${STAKE_FEE}). {name} is yours!", died=died)


FOOD_TRIP_DAYS = 2


def can_food_trip(g: Game) -> str:
    if season_on(g):
        return "Go to town as one of your weeks."
    if g.money < _town_price(g):
        return "You have no money for food."
    return ""


def food_trip(g: Game, rng: random.Random) -> Report:
    """While prospecting: walk to Dawson and back for food (two days)."""
    why = can_food_trip(g)
    if why:
        raise Refused(why)
    text = _buy_food(g)
    fed = _eat(g, FOOD_TRIP_DAYS)
    g.day += timedelta(days=FOOD_TRIP_DAYS)
    died = _health(g, -1, 2, rng, fed, days=FOOD_TRIP_DAYS)
    return Report("To town", text, died=died)


def _buy_food(g: Game) -> str:
    price = _town_price(g)
    want = round(_food_day(g) * 7 * TOWN_WEEKS_OF_FOOD)
    lb = int(min(want, g.money // price))
    cost = round(lb * price, 2)
    g.money = round(g.money - cost, 2)
    g.supplies["food"] += lb
    text = (f"You walked to Dawson and bought {lb:,} lb of food at ${price:.2f} a pound "
            f"(${cost:,.0f}).")
    g.write(text)
    return text


def can_start(g: Game, cid: str) -> str:
    if season_on(g):
        return "The season has already started."
    if not staked_by(g, cid):
        return "Stake this claim first."
    return ""


def start_season(g: Game, cid: str) -> Report:
    why = can_start(g, cid)
    if why:
        raise Refused(why)
    g.mine["working"] = cid
    g.mine["week"] = 1
    g.write(f"We started work on {CLAIMS[cid].name()}.")
    frozen = not world.water_open(g.day)
    return Report("To work!", f"You will work {CLAIMS[cid].name()} for {SEASON_WEEKS} weeks. "
                  "Dig gravel onto your dump, build a sluice box, and wash the gravel to "
                  "get the gold out." + (" The creek is frozen now: dig all winter, and wash "
                                        "the gravel in the spring clean-up." if frozen else ""))


# ---- the season, a week at a time ---------------------------------------------------------
WEEK_ACTIONS = ("dig", "sluice", "wash", "town", "rest")


def workers(g: Game) -> float:
    """How much digging the party does: healthy people count fully, weak ones less."""
    return sum(p.health / 100 for p in g.living if p.health >= 30) + g.mine["helpers"]


def wages(g: Game) -> float:
    from .engine import WAGE_PER_DAY
    return WAGE_PER_DAY * 6 * g.mine["helpers"]


def can_do(g: Game, action: str) -> str:
    m = g.mine
    if not season_on(g):
        return "Start work on a claim first."
    if action in ("dig", "sluice", "wash") and not g.supplies["tools"]:
        return "You need tools."
    if action == "sluice":
        if m["sluice"]:
            return "You already have a sluice box."
        if g.money < SLUICE_COST:
            return f"The lumber costs ${SLUICE_COST}."
    if action == "wash":
        if not m["sluice"]:
            return "Build a sluice box first."
        if not world.water_open(g.day):
            return "The creek is frozen: wash the gravel in the spring clean-up."
        if m["dump"] < 1:
            return "Your dump is empty: dig some gravel first."
    if action == "town" and g.money < 1:
        return "You have no money for food."
    return ""


def week(g: Game, action: str, rng: random.Random) -> list[Report]:
    """One week of work on the claim."""
    why = can_do(g, action)
    if why:
        raise Refused(why)
    m = g.mine
    cid = m["working"]
    out: list[Report] = []
    pay = wages(g)
    if pay > g.money:
        m["helpers"] = 0
        out.append(Report("The helpers leave", "You couldn't pay their wages, so your "
                          "helpers went to work for someone else."))
        pay = 0
    g.money = round(g.money - pay, 2)
    cents = worth(m["seed"], cid)
    winter = world.is_winter(g.day)
    if action == "dig":
        yards = round(workers(g) * DIG_YARDS * (0.7 if winter else 1.0) * rng.uniform(0.85, 1.15))
        m["dump"] += yards
        note = " (in the frozen ground, with fires to thaw it)" if winter else ""
        text = f"You dug {yards} cubic yards of gravel onto your dump{note}."
        out.append(Report("A week of digging", text))
        if rng.random() < 0.07:
            nugget = max(150, cents * 15)
            m["gold"] += nugget
            out.append(Report("A rich pocket!", f"Your shovel turns up nuggets as big as "
                              f"beans: {nugget / GOLD_PRICE:.1f} ounces of gold (${nugget:,.0f})!"))
            g.write("We found a pocket of nuggets!")
        g.write(text)
        hurt = (-8, -3)
    elif action == "sluice":
        g.money = round(g.money - SLUICE_COST, 2)
        m["sluice"] = True
        text = (f"You bought lumber (${SLUICE_COST}) and built a sluice box: a long wooden "
                "trough. Water rushes through it, washing the gravel away, and the heavy gold "
                "sinks and catches behind wooden bars called riffles.")
        out.append(Report("A sluice box", text))
        g.write("We built a sluice box.")
        hurt = (-4, -1)
    elif action == "wash":
        yards = min(m["dump"], workers(g) * WASH_YARDS)
        share = 1.0
        if rng.random() < 0.12:
            share = 0.6
            out.append(Report("A board split", "A board of the sluice box split, and you "
                              "lost two days mending it."))
        yards = round(yards * share)
        m["dump"] = max(0.0, m["dump"] - yards)
        gold = round(yards * cents * rng.uniform(0.85, 1.15), 2)
        if has(g, "prospector"):
            gold = round(gold * 1.1, 2)                  # cleaner riffles, less gold lost
        m["gold"] += gold
        text = (f"You washed {yards} cubic yards of gravel and cleaned up "
                f"{gold / GOLD_PRICE:.1f} ounces of gold dust (${gold:,.0f}).")
        out.append(Report("Clean-up!", text))
        g.write(text)
        hurt = (-6, -2)
    elif action == "town":
        out.append(Report("To town", _buy_food(g)))
        hurt = (-1, 2)
    else:
        text = "You rested all week: mended clothes, slept, and cooked proper meals."
        out.append(Report("A week of rest", text))
        hurt = (8, 14)
    fed = _eat(g, 7)
    if not fed:
        out.append(Report("Out of food", "You ran out of food this week. Everyone is weak "
                          "with hunger: go to town for food!"))
    g.day += timedelta(days=7)
    died = _health(g, *hurt, rng, fed)
    if died:
        out.append(Report("Sad news", "", died=died))
    out += _happenings(g, action, rng)
    m["week"] += 1
    if not g.living:
        return out
    if m["week"] > SEASON_WEEKS and not g.pending:
        out.append(end_season(g, rng))
    return out


def _town_price(g: Game) -> float:
    from .engine import dawson_food_price
    return round(dawson_food_price(g) * g.mine["price"], 2)


def _happenings(g: Game, action: str, rng: random.Random) -> list[Report]:
    m = g.mine
    r = rng.random()
    if r < 0.06 and world.water_open(g.day) and m["dump"] > 20:
        lost = round(m["dump"] * 0.3)
        m["dump"] -= lost
        g.write("The creek flooded and washed away part of our dump.")
        return [Report("Flood!", f"Heavy rain! The creek floods and washes away {lost} cubic "
                       "yards of your dump.")]
    if r < 0.12:
        p = rng.choice(g.living)
        p.health = max(1, p.health - 20)
        g.write(f"{p.name} hurt their back lifting rocks.")
        return [Report("Ouch!", f"{p.name} hurt their back lifting rocks. A week of rest "
                       "would help.")]
    if r < 0.20:
        up = rng.random() < 0.5
        m["price"] = round(min(1.6, max(0.6, m["price"] * (1.3 if up else 0.75))), 2)
        return [Report("News from Dawson", "Food prices in Dawson went " +
                       ("up: a steamer is late." if up else "down: a steamer came in full of food."))]
    if r < 0.26 and m["week"] < SEASON_WEEKS:
        offer = sale_price(g, m["working"], at_week=m["week"])
        g.pending = "claim_offer"
        m["offer"] = offer
        return [Report("An offer", f"A man from Seattle offers you ${offer:,} for your claim. "
                       "If you sell, your season is over (the gravel on your dump goes with "
                       "the claim).", [("keep", "Keep the claim"), ("sell", f"Sell it for ${offer:,}")])]
    return []


def sale_price(g: Game, cid: str, at_week: int = 0) -> int:
    """What a buyer pays: more for ground known to be rich, less late in the season."""
    known = best_known(g, cid)
    if known is None:
        known = worth(g.mine["seed"], cid) * 0.5 if cid == g.mine["working"] else 3
    if cid == g.mine["working"]:
        known = max(known, worth(g.mine["seed"], cid) * 0.8)      # buyers saw it worked
    left = 1 - at_week / (SEASON_WEEKS + 4)
    return max(50, int(round(SALE_PER_CENT * known * left, -1)))


def answer_offer(g: Game, choice: str, rng: random.Random) -> list[Report]:
    m = g.mine
    offer = m.pop("offer", 0)
    if choice == "sell":
        m["sold"] += offer
        m["dump"] = 0.0
        g.write(f"We sold our claim for ${offer:,}.")
        return [end_season(g, rng, sold=True)]
    g.write("Someone wanted to buy our claim. We said no!")
    out = [Report("No sale", "You keep the claim and go back to work.")]
    if m["week"] > SEASON_WEEKS:
        out.append(end_season(g, rng))
    return out


def end_season(g: Game, rng: random.Random, sold: bool = False) -> Report:
    """The gold is weighed and the game ends."""
    m = g.mine
    cents = worth(m["seed"], m["working"])
    lines = []
    if m["dump"] >= 1:
        if m["sluice"]:
            gold = round(m["dump"] * cents, 2)
            when = "when the creek thawed in the spring" if not world.water_open(g.day) else "at the end"
            lines.append(f"You washed the last {m['dump']:.0f} cubic yards of your dump {when} "
                         f"(${gold:,.0f}).")
        else:
            gold = round(m["dump"] * cents * HAND_PAN_SHARE, 2)
            lines.append(f"With no sluice box, you could only pan a little of your dump by hand "
                         f"(${gold:,.0f}).")
        m["gold"] += gold
        m["dump"] = 0.0
    others = [cid for cid in m["staked"] if cid != m["working"]]
    if others:
        sale = sum(sale_price(g, cid) for cid in others)
        m["sold"] += sale
        lines.append(f"You sold your other claim{'s' if len(others) > 1 else ''} for ${sale:,}.")
    g.gold = round(m["gold"], 2)
    g.money = round(g.money + m["sold"], 2)
    oz = m["gold"] / GOLD_PRICE
    g.over = "won"
    from .engine import score
    s = score(g)
    head = ("You sold your claim. " if sold else "The season is over. ") + \
        f"Your gold dust weighs {oz:,.1f} ounces: ${m['gold']:,.0f}."
    g.ending = " ".join([head] + lines + [s["title"]])
    g.write(g.ending)
    if g.flag("kitten"):
        g.write("Someone offered us an ounce of gold for our kitten. No way!")
    return Report("The gold is weighed", g.ending)
