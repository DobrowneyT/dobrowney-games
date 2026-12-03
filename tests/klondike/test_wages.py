"""Working for wages in Dawson (#36): jobs, the weekly bill, the pay book, the season."""
import random
from datetime import date

import pytest

from dobrowney.games.klondike import autoplay, dawson, engine, wages
from dobrowney.games.klondike.state import Game, new_game


def in_dawson(day=date(1898, 7, 1), food=3000, money=100.0, tools=1, n=3, jobs=None):
    g = new_game([f"P{i}" for i in range(n)],
                 details=[{"profession": j} for j in jobs] if jobs else None)
    g.place, g.day, g.money = "dawson", day, money
    g.supplies.update(food=food, tools=tools)
    g.pending = "dawson"
    engine.choose(g, "wages", random.Random(1))
    return g


class Calm(random.Random):
    """Nothing unexpected happens (random() is never small)."""
    def random(self):
        return 0.99


def test_choosing_wages_in_dawson_starts_a_season():
    g = new_game(["A", "B", "C"])
    g.place, g.pending = "dawson", "dawson"
    msgs = engine.choose(g, "wages", random.Random(1))
    assert wages.active(g) and not g.over and g.work["week"] == 1
    assert msgs[0].title == "Work for wages" and "rent" in msgs[0].text


def test_a_week_of_work_pays_and_the_bill_comes_out():
    g = in_dawson()
    msgs = engine.wage_week(g, "shovel", Calm(1))
    w = g.work
    assert w["week"] == 2 and g.day == date(1898, 7, 8)
    assert 15 * 6 * 3 * 0.9 <= w["pay"] <= 15 * 6 * 3 * 1.1
    assert w["bills"] == dawson.RENT_EACH * 3 and w["food"] == 0        # their own food
    assert g.money == pytest.approx(100 + w["pay"] - w["bills"])
    assert w["book"] == [{"week": 1, "job": "shovel", "pay": w["pay"], "bill": w["bills"]}]
    assert "bill" in msgs[0].text and "You kept" in msgs[0].text


def test_when_your_own_food_runs_out_you_buy_it_at_dawsons_prices():
    g = in_dawson(food=0, day=date(1898, 6, 1))            # before the boats: $1 a pound
    engine.wage_week(g, "shovel", Calm(1))
    w = g.work
    lb = round(3.2 * 3 * 7)
    assert w["food"] == pytest.approx(lb * 1.0)
    assert w["bills"] == pytest.approx(dawson.RENT_EACH * 3 + lb)
    later = in_dawson(food=0, day=date(1898, 8, 1))         # after the boats: cheaper
    engine.wage_week(later, "shovel", Calm(1))
    assert later.work["food"] < w["food"] / 3


def test_no_money_for_food_means_hunger():
    g = in_dawson(food=0, money=0)
    msgs = engine.wage_week(g, "rest", Calm(1))
    assert "Hungry" in [m.title for m in msgs]
    assert all(p.health < 100 for p in g.living)


def test_each_job_pays_and_tires_differently():
    pay, hurt = {}, {}
    for job in ("shovel", "wood", "freight", "cabins", "town", "rest"):
        g = in_dawson()
        engine.wage_week(g, job, Calm(3))
        pay[job] = g.work["pay"]
        hurt[job] = 100 - sum(p.health for p in g.living) / 3
    assert pay["shovel"] > pay["cabins"] > pay["town"] > pay["rest"] == 0
    assert pay["wood"] > pay["town"] and pay["freight"] > pay["town"]
    assert hurt["shovel"] > hurt["wood"] > hurt["cabins"] > 0 >= hurt["rest"]


def test_a_carpenter_earns_more_building_cabins():
    plain, carp = in_dawson(), in_dawson(jobs=["carpenter", "", ""])
    engine.wage_week(plain, "cabins", Calm(2))
    engine.wage_week(carp, "cabins", Calm(2))
    assert carp.work["pay"] > plain.work["pay"] * 1.3


def test_horses_carry_more_freight():
    plain, horses = in_dawson(), in_dawson()
    horses.supplies["horses"] = 2
    engine.wage_week(plain, "freight", Calm(2))
    engine.wage_week(horses, "freight", Calm(2))
    assert horses.work["pay"] == plain.work["pay"] + 2 * wages.HORSE_LOADS * wages.LOAD


def test_a_neat_woodpile_pays_more_than_a_gappy_one():
    pays = {}
    for stack in (None, 0.2, 1.0):
        g = in_dawson()
        engine.wage_week(g, "wood", Calm(5), stack=stack)
        pays[stack] = g.work["pay"]
    assert pays[0.2] < pays[None] < pays[1.0]


def test_some_jobs_need_tools_and_the_weak_cant_work():
    g = in_dawson(tools=0)
    assert "tools" in wages.can_do(g, "wood") and "tools" in wages.can_do(g, "cabins")
    assert wages.can_do(g, "shovel") == "" and wages.can_do(g, "freight") == ""
    with pytest.raises(engine.Refused):
        engine.wage_week(g, "wood", Calm(1))
    for p in g.living:
        p.health = 20
    assert "weak" in wages.can_do(g, "shovel") and wages.can_do(g, "rest") == ""


def test_the_weak_earn_less():
    strong, weak = in_dawson(), in_dawson()
    for p in weak.living:
        p.health = 40
    engine.wage_week(strong, "shovel", Calm(1))
    engine.wage_week(weak, "shovel", Calm(1))
    assert weak.work["pay"] == pytest.approx(strong.work["pay"] / 2, rel=0.01)


def test_a_week_in_town_shows_a_sight_once():
    g = in_dawson()
    seen = []
    for _ in range(len(dawson.SIGHTS)):
        msgs = engine.wage_week(g, "town", random.Random(len(seen)))
        seen += [m.title for m in msgs[1:] if m.title != "Payday is over"]
    assert len(set(seen)) == len(seen) == len(dawson.SIGHTS)
    assert "Swiftwater Bill's eggs" in seen and "Cats for sale!" in seen


def test_no_steamboat_while_the_river_is_frozen():
    g = in_dawson(day=date(1898, 1, 10))
    for s in dawson.SIGHTS:
        if not s.summer:
            g.flags.append(f"town:{s.key}")
    assert dawson.town_sight(g, random.Random(1)) is None


def test_twelve_weeks_then_payday_is_over():
    g = in_dawson()
    for _ in range(wages.SEASON_WEEKS):
        msgs = engine.wage_week(g, "cabins", Calm(1))
    assert g.over == "won" and not wages.active(g)
    end = msgs[-1]
    assert end.title == "Payday is over" and "take home" in end.text
    assert f"${g.work['pay']:,.0f}" in g.ending and f"${g.work['bills']:,.0f}" in g.ending
    assert len(wages.book_rows(g)) == wages.SEASON_WEEKS
    with pytest.raises(engine.Refused):
        engine.wage_week(g, "rest", Calm(1))


def test_happenings_bonus_and_prices():
    seen = set()
    for seed in range(200):
        g = in_dawson()
        msgs = engine.wage_week(g, "wood", random.Random(seed))
        titles = {m.title for m in msgs}
        seen |= titles
        if "A bonus!" in titles:
            assert g.work["book"][0]["pay"] == g.work["pay"]
    assert {"A bonus!", "News from Dawson", "Ouch!", "Half pay"} - seen == {"Half pay"}


def test_saved_and_loaded_mid_season():
    g = in_dawson()
    engine.wage_week(g, "shovel", Calm(1))
    g2 = Game.from_json(g.to_json())
    assert g2.work == g.work and wages.active(g2)


def test_a_death_while_working_leaves_a_grave_in_dawson():
    g = in_dawson(food=0, money=0)
    g.party[0].health = 5
    msgs = engine.wage_week(g, "shovel", Calm(1))
    grave = next(m for m in msgs if m.grave is not None)
    assert g.graves[grave.grave].where == "Dawson City"


def test_no_deadline_once_working():
    from dobrowney.games.klondike import world
    g = in_dawson()
    g.day = world.latest_date()
    engine.wage_week(g, "rest", Calm(1))
    assert not g.over


def test_giving_up_on_a_claim_starts_the_wage_season():
    from dobrowney.games.klondike import goldfields as gf
    g = in_dawson()
    g.work = {}
    gf.start(g, random.Random(1))
    msgs = engine.mine_do(g, "wages", None, random.Random(1))
    assert not g.mine and wages.active(g) and msgs[0].title == "Work for wages"


# ---- balance (the robot) ----------------------------------------------------------------------
def test_wages_are_steady_and_below_a_careful_miner():
    def wealth(plan, **kw):
        return sorted(engine.score(autoplay.play("stikine", s, plan=plan, **kw))["wealth"]
                      for s in range(20))
    work, mine = wealth("wages"), wealth("mine", prospect=12)
    assert work[10] < mine[10]                                   # the careful miner wins
    assert work[-1] - work[0] < (mine[-1] - mine[0]) / 3          # but wages are steadier
    assert work[0] > 500                                          # and always pay something
