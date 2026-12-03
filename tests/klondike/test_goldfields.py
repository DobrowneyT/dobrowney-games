"""Staking and working a gold claim (#35): the creeks, test holes, staking, the season."""
import random
from datetime import date

import pytest

from dobrowney.games.klondike import autoplay, engine, goldfields as gf
from dobrowney.games.klondike.state import Game, new_game


def at_creeks(seed=1, day=date(1898, 7, 1), tools=1, food=3000, money=1000.0, n=3):
    g = new_game([f"P{i}" for i in range(n)])
    g.place, g.day, g.money = "dawson", day, money
    g.supplies.update(tools=tools, food=food)
    gf.start(g, random.Random(seed))
    return g


def rng(seed=1):
    return random.Random(seed)


# ---- the creeks --------------------------------------------------------------------------
def test_the_creeks_and_their_numbered_claims():
    assert set(gf.CREEKS) == {"bonanza", "eldorado", "bear", "hunker", "sulphur", "dominion"}
    assert gf.CLAIMS["bonanza:0"].name() == "Discovery, Bonanza Creek Discovery claim"
    assert gf.CLAIMS["bonanza:12"].name() == "No. 12 above, Bonanza Creek"
    assert gf.CLAIMS["bonanza:-3"].name() == "No. 3 below, Bonanza Creek"
    assert gf.CLAIMS["eldorado:5"].name() == "No. 5, Eldorado Creek"
    assert gf.CLAIMS["bonanza:8:L"].name().startswith("Bench claim (left hillside) by No. 8 above")
    for c in gf.CLAIMS.values():                     # all on the 760 x 680 sheet
        assert 0 <= c.x <= 760 and 0 <= c.y <= 680, c.id


def test_claims_dont_sit_on_top_of_each_other():
    pts = list(gf.CLAIMS.values())
    for i, a in enumerate(pts):
        for b in pts[i + 1:]:
            assert ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5 > 9, (a.id, b.id)


def test_eldorado_branches_off_bonanza_at_grand_forks():
    fork = gf.CLAIMS["bonanza:12"]
    start = gf.CREEKS["eldorado"].path[0]
    assert abs(start[0] - fork.x) < 12 and abs(start[1] - fork.y) < 12


def test_the_creek_bottoms_are_taken_the_heads_and_benches_are_open():
    assert gf.owned_by_others("bonanza:0") and gf.owned_by_others("eldorado:14")
    assert not gf.owned_by_others("bonanza:20")      # far up the creek
    assert not gf.owned_by_others("bonanza:8:L")     # a bench above a rich claim
    assert not any(gf.CLAIMS[c].creek == "eldorado" and not gf.CLAIMS[c].bench
                   for c in gf.open_claims())
    assert len(gf.open_claims()) > 40


def test_real_people_own_the_first_claims():
    assert gf.owner(1, "bonanza:0") == "George Carmack"
    assert gf.owner(1, "bonanza:1") == "Skookum Jim"
    assert gf.owner(1, "hunker:12") == gf.owner(1, "hunker:12")     # the same every time


def test_neighbours():
    assert gf.neighbours("bonanza:5") == ["bonanza:4", "bonanza:6"]
    assert gf.neighbours("bonanza:-10") == ["bonanza:-9"]
    assert gf.neighbours("bonanza:8:L")[0] == "bonanza:8"


# ---- the hidden gold -------------------------------------------------------------------------
def test_the_gold_is_hidden_but_the_same_for_a_game():
    assert gf.values(5) == gf.values(5)
    assert gf.values(5) != gf.values(6)
    assert set(gf.values(5)) == set(gf.CLAIMS)


def test_most_open_ground_is_poor_some_is_rich():
    cents = [gf.worth(s, c) for s in range(30) for c in gf.open_claims()]
    poor = sum(v < 10 for v in cents) / len(cents)
    rich = sum(v >= 50 for v in cents) / len(cents)
    assert poor > 0.5 and 0.005 < rich < 0.08


def test_eldorado_is_the_richest_creek():
    avg = lambda creek: sum(gf.worth(s, c) for s in range(20) for c in gf.CLAIMS  # noqa: E731
                            if c.startswith(creek + ":") and not gf.CLAIMS[c].bench)
    assert avg("eldorado") > avg("bonanza") > avg("bear")


def test_neighbours_are_alike_a_pay_streak():
    pairs = [(gf.worth(s, f"hunker:{n}"), gf.worth(s, f"hunker:{n + 1}"))
             for s in range(40) for n in range(-8, 20)]
    xs, ys = zip(*pairs)
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    cov = sum((x - mx) * (y - my) for x, y in pairs)
    var = sum((x - mx) ** 2 for x in xs)
    assert cov / var > 0.3


# ---- prospecting and staking ----------------------------------------------------------------
def test_a_test_hole_takes_a_day_and_food_and_tells_roughly_the_truth():
    g = at_creeks()
    day, food = g.day, g.supplies["food"]
    sample, died = gf.dig_test(g, "bonanza:20", rng())
    assert g.day == date(1898, 7, 2) and g.supplies["food"] < food and not died
    truth = gf.worth(g.mine["seed"], "bonanza:20")
    assert 0.5 * truth - 1 <= sample <= 1.5 * truth + 1
    gf.record(g, "bonanza:20", sample)
    assert gf.tests(g, "bonanza:20") == [sample] and "test hole" in g.diary[-1].text


def test_no_test_holes_on_other_peoples_claims_or_without_tools():
    g = at_creeks()
    with pytest.raises(gf.Refused, match="Someone else"):
        gf.dig_test(g, "bonanza:0", rng())
    with pytest.raises(gf.Refused, match="tools"):
        gf.dig_test(at_creeks(tools=0), "bonanza:20", rng())


def test_one_claim_each_for_a_fee():
    g = at_creeks(n=2)
    money = g.money
    gf.stake(g, "bonanza:20", rng())
    assert gf.staked_by(g, "bonanza:20") == "P0" and g.money == money - gf.STAKE_FEE
    assert g.day == date(1898, 7, 3)
    gf.stake(g, "bonanza:8:L", rng())
    assert gf.staked_by(g, "bonanza:8:L") == "P1"
    assert "one each" in gf.can_stake(g, "bonanza:21")
    assert "Someone else" in gf.can_stake(g, "bonanza:3")
    assert "staked" in gf.can_stake(g, "bonanza:20")
    assert "costs" in gf.can_stake(at_creeks(money=5), "bonanza:20")


def test_the_season_starts_on_a_staked_claim():
    g = at_creeks()
    assert "Stake" in gf.can_start(g, "bonanza:20")
    gf.stake(g, "bonanza:20", rng())
    r = gf.start_season(g, "bonanza:20")
    assert gf.season_on(g) and g.mine["week"] == 1 and "12 weeks" in r.text
    assert "season" in gf.can_test(g, "bonanza:21")


# ---- the season -------------------------------------------------------------------------------
def working(**kw):
    g = at_creeks(**kw)
    gf.stake(g, "bonanza:20", rng())
    gf.start_season(g, "bonanza:20")
    return g


class Calm(random.Random):
    """No happenings: every roll comes up 0.99."""
    def random(self):
        return 0.99


def test_dig_build_and_wash():
    g = working()
    seed, cents = g.mine["seed"], gf.worth(g.mine["seed"], "bonanza:20")
    assert "sluice" in gf.can_do(g, "wash")
    gf.week(g, "dig", Calm())
    dump = g.mine["dump"]
    assert 20 <= dump <= 40 and g.mine["week"] == 2           # 3 healthy miners
    gf.week(g, "sluice", Calm())
    assert g.mine["sluice"] and "already" in gf.can_do(g, "sluice")
    gf.week(g, "wash", Calm())
    assert g.mine["dump"] == 0
    assert g.mine["gold"] == pytest.approx(dump * cents, rel=0.2)
    assert seed == g.mine["seed"]


def test_no_washing_while_the_creek_is_frozen_but_the_spring_clean_up():
    g = working(day=date(1898, 1, 10))
    gf.week(g, "dig", Calm())
    winter_dump = g.mine["dump"]
    assert winter_dump < 30                                     # frozen ground digs slowly
    g.mine["sluice"] = True
    assert "frozen" in gf.can_do(g, "wash")
    g.mine["week"] = gf.SEASON_WEEKS
    gf.week(g, "dig", Calm())
    assert g.over == "won" and "spring" in g.ending and g.gold > 0


def test_without_a_sluice_only_a_little_is_panned_by_hand():
    g = working()
    g.mine["dump"] = 100
    g.mine["week"] = gf.SEASON_WEEKS
    gf.week(g, "rest", Calm())
    cents = gf.worth(g.mine["seed"], "bonanza:20")
    assert g.gold == pytest.approx(100 * cents * gf.HAND_PAN_SHARE, rel=0.01)
    assert "by hand" in g.ending


def test_town_buys_food_rest_heals_helpers_cost_wages():
    g = working(food=0)
    gf.week(g, "town", Calm())
    assert g.supplies["food"] > 0
    for p in g.living:
        p.health = 50
    gf.week(g, "rest", Calm())
    assert all(p.health > 55 for p in g.living)
    g.mine["helpers"] = 2
    money = g.money
    gf.week(g, "dig", Calm())
    assert g.money == pytest.approx(money - gf.wages(g))
    assert gf.wages(g) == engine.WAGE_PER_DAY * 6 * 2


def test_a_week_in_town_shows_a_dawson_sight():
    g = working()
    msgs = gf.week(g, "town", Calm())
    assert len(msgs) >= 2 and any(f.startswith("town:") for f in g.flags)


def test_hunger_hurts():
    g = working(food=0)
    healths = [p.health for p in g.living]
    reports = gf.week(g, "dig", Calm())
    assert any(r.title == "Out of food" for r in reports)
    assert all(p.health < h - 10 for p, h in zip(g.living, healths))


def test_twelve_weeks_then_the_gold_is_weighed_and_other_claims_sold():
    g = working()
    g.mine["staked"]["hunker:15"] = "P1"              # a second claim, never worked
    for _ in range(gf.SEASON_WEEKS):
        assert not g.over
        gf.week(g, "dig", Calm())
    assert g.over == "won" and g.mine["sold"] > 0
    assert "ounces" in g.ending and "other claim" in g.ending


def test_an_offer_to_buy_the_claim():
    class Offer(Calm):
        def random(self):
            return 0.22
    g = working()
    msgs = engine.mine_do(g, "dig", None, Offer())
    assert g.pending == "claim_offer" and msgs[-1].choices
    assert not engine.actions(g)
    engine.choose(g, "keep", Calm())
    assert not g.pending and not g.over
    engine.mine_do(g, "dig", None, Offer())
    offer = g.mine["offer"]
    money = g.money
    engine.choose(g, "sell", Calm())
    assert g.over == "won" and g.money == pytest.approx(money + offer)


def test_a_death_at_the_claim_leaves_a_grave_in_dawson():
    g = working(food=0)
    g.party[0].health = 5
    msgs = engine.mine_do(g, "dig", None, Calm())
    grave = next(m for m in msgs if m.grave is not None)
    assert g.graves[grave.grave].where == "Dawson City"


def test_saved_and_loaded_mid_season():
    g = working()
    gf.week(g, "dig", Calm())
    g2 = Game.from_json(g.to_json())
    assert g2.mine == g.mine and gf.season_on(g2)


# ---- balance (the robot) ----------------------------------------------------------------------
def test_testing_the_ground_pays_and_beats_wages_on_average():
    def wealth(plan, **kw):
        out = [engine.score(autoplay.play("stikine", s, plan=plan, **kw))["wealth"] for s in range(20)]
        return sorted(out)[len(out) // 2]
    careful, careless, wages = wealth("mine", prospect=12), wealth("mine", prospect=1), wealth("wages")
    assert careful > careless and careful > wages
    assert careful < 4 * wages                      # not too easy


def test_food_from_town_while_prospecting():
    g = at_creeks(food=0)
    day = g.day
    engine.mine_do(g, "food", None, rng())
    assert g.supplies["food"] > 0 and (g.day - day).days == gf.FOOD_TRIP_DAYS
    assert "no money" in gf.can_food_trip(at_creeks(money=0))


def test_give_up_the_search_and_work_for_wages():
    g = at_creeks()
    money = g.money
    engine.mine_do(g, "wages", None, rng())
    assert not g.over and not g.mine and g.work["week"] == 1 and g.money == money
    with pytest.raises(engine.Refused):
        engine.mine_do(working(), "wages", None, rng())


def test_no_deadline_once_in_dawson():
    from dobrowney.games.klondike import world
    g = working()
    g.day = world.latest_date()
    gf.week(g, "dig", Calm())
    engine.check_over(g)
    assert not g.over


def test_a_hungry_day_hurts_less_than_a_hungry_week():
    g = at_creeks(food=0)
    gf.dig_test(g, "bonanza:20", rng())
    assert all(p.health >= 100 - 2 - gf.HUNGER_PER_DAY for p in g.living)
