"""A simple robot player: follows a list of places, buys a sensible outfit and makes
safe choices. Used by the tests and to check the game's balance:

    python3 -m dobrowney.games.klondike.autoplay            # every route, 200 games each
"""
from __future__ import annotations

import random
import sys
from dataclasses import dataclass

from . import business, engine, goldfields, professions, state, wages, world
from .state import Game, new_game

RAILWAY = ["brandon", "regina", "medicine_hat", "calgary"]     # every route starts by train
ROUTE_PLANS = {
    "white_pass": RAILWAY + ["ashcroft", "vancouver", "skagway", "white_pass", "bennett",
                             "miles_canyon", "hootalinqua", "five_finger", "fort_selkirk",
                             "dawson"],
    "chilkoot": RAILWAY + ["ashcroft", "vancouver", "dyea", "chilkoot", "bennett",
                           "miles_canyon", "hootalinqua", "five_finger", "fort_selkirk",
                           "dawson"],
    "stikine": RAILWAY + ["ashcroft", "vancouver", "wrangell", "telegraph_creek", "teslin",
                          "hootalinqua", "five_finger", "fort_selkirk", "dawson"],
    "ashcroft": RAILWAY + ["ashcroft", "quesnel", "hazelton", "telegraph_creek", "teslin",
                           "hootalinqua", "five_finger", "fort_selkirk", "dawson"],
    "mackenzie": RAILWAY + ["edmonton", "athabasca_landing", "fort_smith", "fort_simpson",
                            "fort_mcpherson", "wind_river", "stewart_river", "dawson"],
    "overland": RAILWAY + ["edmonton", "peace_river", "fort_st_john", "fort_nelson",
                           "pelly_banks", "fort_selkirk", "dawson"],
}

OUTFITS = {   # units bought in Winnipeg
    "white_pass": {"food": 3500, "clothing": 3, "tools": 1, "medicine": 2, "horses": 5},
    "chilkoot": {"food": 3500, "clothing": 3, "tools": 1, "medicine": 2},
    "stikine": {"food": 3500, "clothing": 3, "tools": 1, "medicine": 2},
    "ashcroft": {"food": 3500, "clothing": 3, "tools": 1, "medicine": 2, "horses": 4},
    "mackenzie": {"food": 3500, "clothing": 3, "tools": 1, "medicine": 2},
    "overland": {"food": 3000, "clothing": 3, "tools": 1, "medicine": 2, "horses": 5},
}


@dataclass
class Result:
    over: str
    reached: str
    day: str
    score: int
    deaths: int


NAMES = ["Ada", "Ben", "Cora", "Dan", "Eve"]


def outfit_for(route: str, party: int) -> dict:
    """OUTFITS are for 3 travellers; food, clothes and horses grow with the party."""
    out = dict(OUTFITS[route])
    out["food"] = int(round(out["food"] * party / 3, -1))
    out["clothing"] = party
    out["medicine"] = max(1, round(out["medicine"] * party / 3))
    if "horses" in out:
        out["horses"] = max(1, round(out["horses"] * party / 3))
    return out


def play(route: str, seed: int, plan: str = "wages", packers: bool = True,
         outfit: dict | None = None, max_steps: int = 5000, party: int = 3,
         prospect: int = 12, jobs: list[str] | None = None, shop: str = "bakery",
         careless: bool = False) -> Game:
    rng = random.Random(seed)
    g = new_game(NAMES[:party], details=[{"profession": j} for j in jobs] if jobs else None)
    engine.checkout(g, outfit or outfit_for(route, party))
    stops = ["winnipeg"] + ROUTE_PLANS[route]
    for _ in range(max_steps):
        if g.over:
            return g
        if g.pending:
            answer = {"rapids": "portage", "mounties": "buy" if any(
                c == "buy" for c, _ in _last_choices(g)) else "back", "frozen": "camp",
                      "dawson": plan, "kitten": "yes", "claim_offer": "keep",
                      "conman": "no", "guide": "good",
                      "business": shop}[g.pending]
            engine.choose(g, answer, rng)
            continue
        if goldfields.active(g):
            mine_step(g, rng, tests=prospect)
            continue
        if wages.active(g):
            wages_step(g, rng)
            continue
        if business.active(g):
            business_step(g, rng, careless)
            continue
        weak = any(p.health < 40 or p.sick for p in g.living)
        acts = {a.key: a for a in engine.actions(g)}
        if g.supplies["food"] < 7 * 3.2 * len(g.living) and "hunt" in acts and (
                not world.water_open(g.day) or g.supplies["food"] < 50):
            engine.do(g, "hunt", rng)
            continue
        if weak and "rest" in acts and rng.random() < 0.7:
            engine.do(g, "rest", rng)
            continue
        if g.leg:
            engine.travel_day(g, rng)
            continue
        # at a place
        if g.place in ("skagway", "dyea"):
            up = next(d.leg for d in engine.departures(g) if d.leg.mode == world.PASS)
            short = engine.food_for_climb(g, up) + 100 - g.supplies["food"]
            if short > 0:
                engine.checkout(g, {"food": min(short + 100, int(g.money / engine.prices(g)["food"]))})
        acts = {a.key: a for a in engine.actions(g)}
        if packers and "packers" in acts and acts["packers"].ok:
            engine.do(g, "packers", rng)
            continue
        if g.supplies["food"] < 300 * len(g.living) and "shop" in acts:
            n = int(min(600 * len(g.living), g.money * 0.5 / engine.prices(g)["food"]))
            if n > 0:
                engine.checkout(g, {"food": n})
        nxt = stops[stops.index(g.place) + 1]
        dep = next((d for d in engine.departures(g) if d.leg.end == nxt), None)
        if dep is None:
            raise RuntimeError(f"no way from {g.place} to {nxt}")
        if not dep.ok:
            if "ice" in dep.why:
                engine.do(g, "camp", rng)
            elif "boat" in dep.why:
                engine.do(g, "build" if "build" in acts and acts["build"].ok else "buy_boat", rng)
            else:
                raise RuntimeError(f"stuck at {g.place}: {dep.why}")
            continue
        engine.depart(g, nxt)
    raise RuntimeError("game did not end")


def mine_step(g: Game, rng: random.Random, tests: int = 12) -> None:
    """The careful miner: test `tests` claims (benches first: the newcomers' secret),
    stake the best one each, work the best; build a sluice, dig, wash when the dump is big."""
    gf = goldfields
    m = g.mine
    if not gf.season_on(g):
        tried = list(m["tests"])
        if g.supplies["food"] < 3 * len(g.living) * state.FOOD_PER_DAY[g.rations] * 7 \
                and not gf.can_food_trip(g):
            engine.mine_do(g, "food", None, rng)
            return
        if any(p.health < 35 for p in g.living) and len(tried) >= 3:
            tests = len(tried)                       # weak: get on with it
        if len(tried) < max(tests, 1):
            order = sorted(gf.open_claims(), key=lambda c: (not gf.CLAIMS[c].bench, rng.random()))
            cid = next(c for c in order if c not in tried)
            sample, _ = engine.mine_test(g, cid, rng)
            gf.record(g, cid, sample)
            return
        best = sorted(tried, key=lambda c: -gf.best_known(g, c))
        for cid in best[:len(g.living)]:
            if not gf.staked_by(g, cid) and not gf.can_stake(g, cid):
                engine.mine_do(g, "stake", cid, rng)
                return
        mine = next((c for c in best if gf.staked_by(g, c)), None)
        engine.mine_do(g, "start" if mine else "wages", mine, rng)
        return
    known = gf.best_known(g, m["working"]) or 0
    m["helpers"] = min(gf.MAX_HELPERS, int(g.money // 600)) if known >= 20 else 0
    weekly = gf.workers(g) * state.FOOD_PER_DAY[g.rations] * 7
    left = gf.SEASON_WEEKS - m["week"] + 1
    can = lambda a: not gf.can_do(g, a)       # noqa: E731
    if g.supplies["food"] < 2 * weekly and can("town"):
        act = "town"
    elif any(p.health < 50 for p in g.living):
        act = "rest"
    elif can("sluice") and world.water_open(g.day):
        act = "sluice"
    elif can("wash") and (m["dump"] >= gf.workers(g) * gf.WASH_YARDS * 0.8 or left <= 1):
        act = "wash"
    elif not m["sluice"] and can("sluice") and left <= 2:
        act = "sluice"
    else:
        act = "dig"
    engine.mine_do(g, act, None, rng)


def wages_step(g: Game, rng: random.Random) -> None:
    """The careful worker: rest when anyone is tired, build cabins with a carpenter,
    shovel when everyone is strong, otherwise cut firewood (or carry freight)."""
    can = lambda j: not wages.can_do(g, j)    # noqa: E731
    if any(p.health < 50 for p in g.living):
        job = "rest"
    elif professions.has(g, "carpenter") and can("cabins"):
        job = "cabins"
    elif all(p.health >= 70 for p in g.living):
        job = "shovel"
    else:
        job = "wood" if can("wood") else "freight"
    engine.wage_week(g, job, rng)


def business_step(g: Game, rng: random.Random, careless: bool = False) -> None:
    """The careful shopkeeper: rest when anyone is tired; keep stock for two weeks' sales
    (a store buys from the boats); set the price from last week's customers. The careless
    one charges double and never buys more."""
    s, k = g.shop, business.kind(g)
    if careless:
        business.set_price(g, business.fair_price(g) * 2)
        engine.business_week(g, "open" if not business.can_open(g) else "rest", rng)
        return
    if any(p.health < 50 for p in g.living) or business.workers(g) == 0:
        engine.business_week(g, "rest", rng)
        return
    # the price: work out how many would come at the usual price (from last week), and
    # charge what brings just as many as we can serve, or, if no more stock can be had (a
    # store when the boats stop), just enough for the stock to last the season
    fair = business.fair_price(g)
    last = s["book"][-1] if s["book"] else None
    if last and last["wanted"]:
        at_fair = last["wanted"] * (last.get("price", s["price"]) / fair) ** business.ELASTICITY
    else:
        at_fair = k.demand * (business.SHOPKEEPER if professions.has(g, "shopkeeper") else 1)
    target = business.capacity(g)
    if k.key == "store" and not business.boats_till_the_end(g):
        target = min(target, business.in_stock(g) / (business.SEASON_WEEKS - s["week"] + 1))
    business.set_price(g, fair * min(3.0, max(0.7, (at_fair / max(1.0, target)) ** 0.5)))
    want = 2 * business.capacity(g) if k.key != "store" else 3 * k.demand
    while k.stock and business.in_stock(g) < want and not business.can_buy(g) \
            and g.money - business.lot_price(g) > (150 if business.in_stock(g) else 0):
        engine.business_buy(g)
    if business.can_open(g):                       # nothing to sell, and no way to get any
        engine.business_give_up(g)
        return
    engine.business_week(g, "open", rng)


def _last_choices(g: Game) -> list[tuple[str, str]]:
    short = world.FOOD_FOR_THE_MOUNTIES * len(g.living) - g.supplies["food"]
    return [("buy", "")] if g.money >= short * engine.SUMMIT_FOOD_PRICE else []


def summary(g: Game) -> Result:
    return Result(g.over or "", g.visited[-1], g.day.isoformat(), engine.score(g)["total"],
                  sum(1 for p in g.party if not p.alive))


def main(argv: list[str]) -> None:
    """[games per route] [party size]"""
    n = int(argv[0]) if argv else 200
    party = int(argv[1]) if len(argv) > 1 else 3
    print(f"party of {party}")
    for route in ROUTE_PLANS:
        res = [summary(play(route, s, party=party)) for s in range(n)]
        won = [r for r in res if r.over == "won"]
        days = sorted(r.day for r in won)
        print(f"{route:11} won {len(won):3}/{n}  deaths/game {sum(r.deaths for r in res) / n:.2f}  "
              f"arrive {days[0] if days else '-'} .. {days[len(days) // 2] if days else '-'} "
              f".. {days[-1] if days else '-'}  avg score {sum(r.score for r in res) // n}")


if __name__ == "__main__":
    main(sys.argv[1:])
