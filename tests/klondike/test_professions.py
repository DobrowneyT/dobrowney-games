"""Creating travellers (professions, perks, age, hometown) and companions (#31)."""
import math
import random
from datetime import date

import pytest

from dobrowney.games.klondike import autoplay, engine, goldfields as gf, professions, world
from dobrowney.games.klondike.state import FOOD_PER_DAY, Game, new_game


def party(*jobs, **kw):
    return new_game([f"P{i}" for i in range(len(jobs))],
                    details=[{"profession": j, **kw} for j in jobs])


def rng(seed=1):
    return random.Random(seed)


# ---- creating travellers -----------------------------------------------------------------
def test_everyone_brings_savings_by_profession_and_age():
    assert professions.savings("", "grown-up") == world.MONEY_EACH
    assert professions.savings("banker", "grown-up") > professions.savings("doctor", "grown-up") \
        > professions.savings("", "grown-up") > professions.savings("hunter", "grown-up")
    assert professions.savings("", "older") > professions.savings("", "young")
    g = party("banker", "hunter")
    assert g.money == world.MONEY_SHARED + professions.savings("banker", "grown-up") + \
        professions.savings("hunter", "grown-up")
    assert new_game(["A", "B", "C"]).money == world.start_money(3)      # as before


def test_the_details_are_kept_and_in_the_diary():
    g = new_game(["Ada", "Ben"], details=[
        {"profession": "doctor", "age": "older", "gender": "woman", "hometown": "Halifax"},
        {"profession": "cook", "age": "young", "gender": "man", "hometown": "Seattle"}])
    ada = g.party[0]
    assert (ada.profession, ada.age, ada.gender, ada.hometown) == ("doctor", "older", "woman", "Halifax")
    assert "Ada (doctor, from Halifax)" in g.diary[0].text
    assert Game.from_json(g.to_json()).party == g.party


def test_old_saves_without_details_still_load():
    import json
    g = new_game(["A", "B"])
    d = json.loads(g.to_json())
    for p in d["party"]:
        for k in ("profession", "age", "gender", "hometown", "companion"):
            p.pop(k)
    assert Game.from_json(json.dumps(d)).party[0].age == "grown-up"


def test_make_one_for_me():
    r = rng(3)
    for _ in range(50):
        t = professions.random_traveller(r, taken_names=["Ada"])
        assert t["profession"] in professions.PROFESSIONS and t["hometown"] in professions.HOMETOWNS
        assert t["portrait"] in professions.portraits_for(t["gender"], t["age"])
        assert t["name"] in professions.NAMES[t["gender"]]


def test_perks_need_someone_alive_and_dont_add_up():
    g = party("cook", "cook")
    assert professions.has(g, "cook") and engine.food_factor(g) == 0.9
    for p in g.party:
        p.health = 0
    assert not professions.has(g, "cook")


# ---- each perk -----------------------------------------------------------------------------
def at(g, place, day=date(1898, 6, 1)):
    g.place, g.leg, g.day = place, None, day
    if place not in g.visited:
        g.visited.append(place)
    return g


def test_carpenter_builds_a_boat_in_half_the_time():
    days = []
    for job in ("", "carpenter"):
        g = at(party(job, ""), "bennett")
        g.supplies.update(tools=1, food=2000)
        label = next(a.label for a in engine.actions(g) if a.key == "build")
        engine.do(g, "build", rng(4))
        days.append(((g.day - date(1898, 6, 1)).days, label))
    (slow, slow_label), (fast, fast_label) = days
    assert fast == math.ceil(slow / 2) and "4 to 6 days" in fast_label and "8 to 12" in slow_label


def test_doctor_heals_the_sick_faster_and_saves_medicine():
    def days_sick(job, seed):
        g = party(job, "")
        g.supplies.update(food=5000, medicine=3)
        g.party[1].sick = True
        for d in range(60):
            engine.pass_day(g, rng(seed * 100 + d), "rest")
            if not g.party[1].sick:
                return d, g.supplies["medicine"]
        return 60, g.supplies["medicine"]
    plain = [days_sick("", s) for s in range(40)]
    doc = [days_sick("doctor", s) for s in range(40)]
    assert sum(d for d, _ in doc) < sum(d for d, _ in plain)
    assert sum(m for _, m in doc) > sum(m for _, m in plain)


def test_hunter_brings_back_more_food():
    def food(job):
        total = 0
        for s in range(60):
            g = at(party(job, ""), "dyea", date(1897, 8, 10))
            g.supplies["food"] = 1000
            engine.hunt(g, rng(s))
            total += g.supplies["food"]
        return total
    assert food("hunter") > food("") + 400


def test_packer_carries_more_banker_less():
    assert engine.carry_capacity(party("packer", "")) > engine.carry_capacity(party("", "")) \
        > engine.carry_capacity(party("banker", ""))


def test_cook_makes_food_last():
    plain, cooked = party("", "", "", ""), party("cook", "", "", "")
    for g in (plain, cooked):
        g.supplies["food"] = 1000
        for _ in range(10):
            engine.pass_day(g, rng(), "rest")
    eaten = 1000 - plain.supplies["food"]
    assert 1000 - cooked.supplies["food"] == pytest.approx(eaten * 0.9, abs=6)


def test_riverman_runs_the_rapids_safely():
    def crashes(job):
        n = 0
        for s in range(200):
            g = at(party(job, ""), "miles_canyon")
            g.supplies["food"] = 1000
            msgs = engine._rapids(g, "run", rng(s))
            n += msgs[0].title != "Whoosh!"
        return n
    assert crashes("riverman") < crashes("") / 2


def test_prospector_tests_truer_and_washes_more():
    spreads = {}
    for job in ("", "prospector"):
        samples = []
        for s in range(60):
            g = at(party(job, ""), "dawson")
            g.supplies.update(tools=1, food=1000)
            gf.start(g, rng(1))
            samples.append(gf.dig_test(g, "bonanza:20", rng(s))[0])
        spreads[job] = max(samples) - min(samples)
    assert spreads["prospector"] < spreads[""]


def test_shopkeeper_business_earns_more_and_reporter_stories_count_more():
    from dobrowney.games.klondike import business as biz

    def customers(job):
        g = at(party(job, ""), "dawson", date(1898, 8, 1))
        biz.start(g, "laundry")
        return biz.customers(g, rng(5))
    assert customers("shopkeeper") == pytest.approx(customers("") * biz.SHOPKEEPER, abs=1)
    g, r = party("", ""), party("reporter", "")
    for x in (g, r):
        x.stories = ["clerk", "rancher"]
        x.over = "won"
    assert engine.score(r)["total"] - engine.score(g)["total"] > 0


def test_the_reporter_writes_about_each_new_place():
    g = party("reporter", "")
    g.place, g.leg, g.km_done = None, ("winnipeg", "brandon"), 0
    engine.arrive(g, rng())
    assert any("newspaper" in e.text for e in g.diary)


def test_young_bounce_back_and_bankers_tire_on_foot():
    young, old = party("", "", age="young"), party("", "", age="grown-up")
    for g in (young, old):
        g.supplies["food"] = 100
        for p in g.party:
            p.health = 50
        engine.pass_day(g, rng(7), "rest")
    assert young.party[0].health == old.party[0].health + 1
    bank, plain = party("banker", ""), party("", "")
    for g in (bank, plain):
        g.supplies["food"] = 100
        g.party[0].health = 50                            # (not at the top already)
        engine.pass_day(g, rng(7), "foot")
    assert bank.party[0].health == plain.party[0].health - 1


def test_every_route_still_wins_with_any_professions():
    for job in professions.PROFESSIONS:
        for route in ("chilkoot", "mackenzie"):
            g = autoplay.play(route, 2, jobs=[job, "", ""])
            assert g.over == "won", (job, route, g.ending)


# ---- companions ----------------------------------------------------------------------------
def test_companions_wait_in_towns():
    places = {c.place for c in professions.COMPANIONS.values()}
    assert places <= set(world.PLACES)
    for c in professions.COMPANIONS.values():
        assert c.profession in professions.PROFESSIONS and c.portrait in \
            professions.portraits_for(c.gender, c.age)
        assert c.asks in ("money", "food") and c.amount > 0


def test_a_companion_joins_for_a_price():
    g = at(party("", ""), "vancouver")
    money = g.money
    assert any(a.key == "talk" for a in engine.actions(g))
    msgs = engine.recruit(g, "mabel")
    assert g.party[-1].name == "Mabel Quinn" and g.party[-1].companion == "mabel"
    assert g.money == money - 40 and professions.has(g, "cook")
    assert msgs[0].title == "Welcome!" and "joined our party" in g.diary[-1].text
    assert "already" in engine.can_recruit(g, "mabel")
    g2 = at(party("", ""), "skagway")
    food = g2.supplies["food"] = 500
    engine.recruit(g2, "louis")
    assert g2.supplies["food"] == food - 150


def test_no_joining_when_full_poor_or_elsewhere():
    assert "aren't here" in engine.can_recruit(at(party("", ""), "winnipeg"), "mabel")
    full = at(party("", "", "", "", ""), "vancouver")
    assert "full" in engine.can_recruit(full, "mabel")
    poor = at(party("", ""), "vancouver")
    poor.money = 10
    assert "enough" in engine.can_recruit(poor, "mabel")
    hungry = at(party("", ""), "skagway")
    assert "food" in engine.can_recruit(hungry, "louis")


def test_leaving_a_companion_in_a_town():
    g = at(party("", ""), "vancouver")
    engine.recruit(g, "mabel")
    assert "Only companions" in engine.can_part(g, "P0")
    g.place, g.leg = None, ("vancouver", "skagway")
    assert "town" in engine.can_part(g, "Mabel Quinn")
    at(g, "skagway")
    engine.part(g, "Mabel Quinn")
    assert len(g.party) == 2 and "goodbye" in g.diary[-1].text
