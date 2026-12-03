import random
from datetime import date, timedelta

import pytest

from dobrowney.games.klondike import engine, events, world
from dobrowney.games.klondike.engine import Refused
from dobrowney.games.klondike import state
from dobrowney.games.klondike.state import new_game


def game(**supplies):
    g = new_game(["Ada", "Ben", "Cora"])
    g.supplies.update(supplies)
    return g


def at(g, place, day=None):
    g.place, g.leg, g.km_done = place, None, 0.0
    if place not in g.visited:
        g.visited.append(place)
    if day:
        g.day = day
    return g


def rng(seed=1):
    return random.Random(seed)


class NoEvents:
    """Patch events.roll so travel is predictable."""
    def __init__(self, mp):
        mp.setattr(events, "roll", lambda *a, **k: None)


# ---- shopping ---------------------------------------------------------------------
def test_checkout_buys_and_writes_the_diary():
    g = game()
    engine.checkout(g, {"food": 1000, "tools": 1})
    assert g.supplies["food"] == 1000 and g.supplies["tools"] == 1
    assert g.money == world.START_MONEY - 100 - 40
    assert "1,000 lb of food" in g.diary[-1].text


def test_checkout_refuses_what_you_cant_afford_or_dont_have():
    g = game()
    with pytest.raises(Refused):
        engine.checkout(g, {"food": 100000})
    with pytest.raises(Refused):
        engine.checkout(g, {"tools": -1})
    assert g.money == world.START_MONEY


def test_selling_back_refunds():
    g = game()
    engine.checkout(g, {"food": 500})
    engine.checkout(g, {"food": -500})
    assert g.money == world.START_MONEY and g.supplies["food"] == 0


def test_prices_follow_the_place():
    g = at(game(), "dawson")
    assert engine.prices(g)["food"] == 0.30
    with pytest.raises(Refused):
        engine.checkout(at(game(), "white_pass"), {"food": 10})


# ---- travel -----------------------------------------------------------------------
def test_train_fare_and_trip(monkeypatch):
    NoEvents(monkeypatch)
    g = game(food=500)
    paid = 0.0
    days = 0
    for stop in ("brandon", "regina", "medicine_hat", "calgary"):   # the train's stops
        before = g.money
        engine.depart(g, stop)
        paid += before - g.money
        while g.leg:
            engine.travel_day(g, rng())
            days += 1
        if g.pending:                                    # the con man: say no
            engine.choose(g, "no", rng())
        assert g.place == stop
    assert paid == pytest.approx(0.03 * 1335 * 3, abs=0.02)
    assert days == 4                                      # a day between each stop
    assert g.visited == ["winnipeg", "brandon", "regina", "medicine_hat", "calgary"]


def test_heavy_loads_are_relayed():
    g = at(game(food=3000), "dyea")
    g.supplies["ammo"] = 0                         # exactly 3,000 lb to carry
    leg = next(l for l in world.LEGS if l.end == "chilkoot")
    slow = engine.speed_km(g, leg)
    assert engine.trips(g) == 10
    g.flags.append("packers")
    assert engine.speed_km(g, leg) > 5 * slow


def test_horses_carry_but_not_up_the_golden_stairs():
    g = at(game(food=1000, horses=4), "dyea")
    assert engine.trips(g) == 1
    msgs = engine.depart(g, "chilkoot")
    assert g.supplies["horses"] == 0 and "Golden Stairs" in msgs[0].text


def test_boat_legs_need_a_boat_and_open_water():
    g = at(game(tools=1), "bennett", date(1898, 6, 1))
    assert engine.departures(g)[0].why == "You need a boat."
    with pytest.raises(Refused):
        engine.depart(g, "miles_canyon")
    engine.do(g, "build", rng())
    assert g.boat and date(1898, 6, 9) <= g.day <= date(1898, 6, 13)      # 8 to 12 days
    g.day = date(1898, 10, 20)
    assert "ice" in engine.departures(g)[0].why
    assert "camp" in [a.key for a in engine.actions(g)]


def test_frozen_rivers_can_be_walked_in_midwinter():
    g = at(game(food=500), "stewart_river", date(1898, 1, 10))
    leg = engine.departures(g)[0].leg
    assert engine.mode_now(g, leg) == world.TRAIL
    assert engine.departures(g)[0].ok                  # no boat needed on the ice
    g.day = date(1898, 4, 10)
    assert engine.mode_now(g, leg) is None


def test_river_freezing_mid_trip_stops_the_boat(monkeypatch):
    NoEvents(monkeypatch)
    g = at(game(food=3000), "fort_selkirk", date(1897, 10, 8))
    g.boat = True
    engine.depart(g, "dawson")
    msgs = []
    while not g.pending:
        msgs += engine.travel_day(g, rng())
    assert g.pending == "frozen" and g.leg
    out = engine.choose(g, "camp", rng())
    assert g.day == date(1897, 12, 1)                    # ice road from December
    assert out[-1].title == "Time to go!"


def test_food_and_health(monkeypatch):
    NoEvents(monkeypatch)
    g = game(food=10)
    engine.pass_day(g, rng(), "rest")
    assert g.supplies["food"] == 0
    hurt = g.party[0].health
    msgs = engine.pass_day(g, rng(), "foot")
    assert g.party[0].health < hurt
    assert any(m.title == "Out of food!" for m in engine.pass_day(game(), rng(), "foot"))


def test_everyone_dying_ends_the_game():
    g = game()
    for p in g.party:
        p.health = 1
    engine.pass_day(g, rng(), "foot")
    assert g.over == "lost" and not g.living


def test_running_out_of_time_ends_the_game():
    g = game(food=100)
    g.day = world.latest_date()
    engine.pass_day(g, rng(), "rest")
    assert g.over == "lost"


def test_rest_and_hunt_on_the_trail():
    g = game(food=0)
    g.place, g.leg = None, ("ashcroft", "quesnel")
    keys = [a.key for a in engine.actions(g)]
    assert keys == ["rest", "hunt"]
    g.day = date(1898, 7, 1)
    engine.do(g, "hunt", random.Random(3))
    assert g.supplies["food"] > 0 and g.days_since_fresh == 0


def test_no_actions_on_a_train():
    g = game()
    engine.depart(g, "brandon")
    assert engine.actions(g) == []


# ---- the Mounties -------------------------------------------------------------------
def summit(food, money=world.START_MONEY):
    g = at(game(food=food), "dyea")
    g.money = money
    g.place, g.leg, g.km_done = None, ("dyea", "chilkoot"), 26.9
    return g


def test_mounties_let_a_full_outfit_through(monkeypatch):
    NoEvents(monkeypatch)
    g = summit(4000)
    msgs = engine.travel_day(g, rng())
    assert g.place == "chilkoot" and not g.pending
    assert any(m.title == "The Mounties" for m in msgs)


def test_mounties_turn_back_and_trader_sells(monkeypatch):
    NoEvents(monkeypatch)
    g = summit(3000)
    msgs = engine.travel_day(g, rng())
    stop = next(m for m in msgs if m.title == "The Mounties stop you")
    assert [c for c, _ in stop.choices] == ["buy", "back", "home"]
    engine.choose(g, "buy", rng())
    assert g.supplies["food"] == 3450 and not g.pending


def test_mounties_back_down_or_home(monkeypatch):
    NoEvents(monkeypatch)
    g = summit(500, money=0)
    msgs = engine.travel_day(g, rng())
    assert [c for c, _ in msgs[-1].choices] == ["back", "home"]
    engine.choose(g, "back", rng())
    assert g.place == "dyea"
    g2 = summit(500, money=0)
    engine.travel_day(g2, rng())
    engine.choose(g2, "home", rng())
    assert g2.over == "home"


def test_food_for_the_climb_includes_what_you_eat():
    g = at(game(food=3500), "dyea")
    leg = next(l for l in world.LEGS if l.end == "chilkoot")
    assert engine.food_for_climb(g, leg) > 3450


# ---- rapids, places, easter eggs ----------------------------------------------------
def rapids(choice, seed=1, money=100):
    g = at(game(food=1000), "miles_canyon", date(1898, 6, 20))
    g.boat, g.pending, g.money = True, "rapids", money
    msgs = engine.choose(g, choice, random.Random(seed))
    return g, msgs


def test_rapids_pilot_and_portage():
    g, msgs = rapids("pilot")
    assert g.money == 75 and msgs[-1].title == "Safe!" and g.supplies["food"] == 1000
    g, msgs = rapids("portage")
    assert g.day == date(1898, 6, 22) and msgs[-1].title == "Safe!"


def test_running_the_rapids_can_go_any_way():
    titles = {rapids("run", seed)[1][-1].title for seed in range(60)}
    assert titles == {"Whoosh!", "Crash!", "Wrecked!"}


def test_steering_the_rapids_yourself():
    from dobrowney.core.rapids import Result
    for hits, wrecked, title, food in ((0, False, "Whoosh!", 1000), (2, False, "Crash!", 800),
                                       (4, True, "Wrecked!", 500)):
        g = at(game(food=1000), "miles_canyon", date(1898, 6, 20))
        g.boat, g.pending = True, "rapids"
        msgs = engine.ran_rapids(g, random.Random(1), Result(hits, wrecked))
        assert msgs[-1].title == title and g.supplies["food"] <= food and not g.pending
        if not wrecked:
            assert g.supplies["food"] == food
    with pytest.raises(engine.Refused):
        engine.ran_rapids(g, random.Random(1), Result(0, False))     # not waiting any more


def test_the_rapids_setup_fits_the_place_and_the_party():
    g = at(game(), "miles_canyon")
    s = engine.rapids_setup(g, random.Random(1))
    assert s.kind == "canyon" and "White Horse" in s.name and s.hits_allowed == 4
    g = at(game(), "five_finger")
    assert engine.rapids_setup(g, random.Random(1)).kind == "fingers"
    g.party[0].profession = "riverman"
    s = engine.rapids_setup(g, random.Random(1))
    assert s.hits_allowed == 5 and s.steer > 1


def test_talking_collects_a_story_once():
    g = at(game(), "dawson")
    story = engine.talk(g, "jim")
    assert "Bonanza" in story and g.stories == ["jim"]
    engine.talk(g, "jim")
    assert g.stories == ["jim"]
    with pytest.raises(Refused):
        engine.talk(g, "steele")


def test_soapy_smiths_telegraph():
    g = at(game(), "skagway")
    engine.do(g, "telegraph", rng())
    assert g.money == world.START_MONEY - 5 and "wall" in g.diary[-1].text
    assert "telegraph" not in [a.key for a in engine.actions(g)]


def test_packers_carry_until_bennett(monkeypatch):
    NoEvents(monkeypatch)
    g = at(game(food=1000), "skagway")
    cost = engine.packer_cost(g)
    engine.do(g, "packers", rng())
    assert g.flag("packers") and g.money == round(world.START_MONEY - cost, 2)
    assert engine.trips(g) == 1


def test_the_cat_raft(monkeypatch):
    g = at(game(food=500), "hootalinqua", date(1898, 6, 20))
    g.boat = True
    engine.depart(g, "five_finger")
    monkeypatch.setattr(events, "roll", lambda g, r, a, l: events._kitten(g, r))
    msgs = engine.travel_day(g, rng())
    assert g.pending == "kitten" and msgs[0].choices
    assert g.km_done == 0                      # stopped for the cat man
    engine.choose(g, "yes", rng())
    assert g.flag("kitten") and g.money == world.START_MONEY - 5


def test_every_event_can_happen():
    for kind in events.KINDS:
        g = at(game(food=500, horses=2), "skagway")
        ev = kind.apply(g, rng())
        assert ev.title and ev.text


def test_winter_camp_stops_when_food_runs_low():
    g = at(game(food=200), "bennett", date(1897, 11, 1))
    msgs = engine.do(g, "camp", rng())
    assert msgs[-1].title == "Food is running low"
    assert g.day < date(1897, 12, 1) and not g.over


# ---- Dawson -----------------------------------------------------------------------------
def dawson(plan, seed=1, **supplies):
    g = at(game(**supplies), "dawson", date(1898, 6, 1))
    g.pending = "dawson"
    msgs = engine.choose(g, plan, random.Random(seed))
    return g, msgs


def test_wages_start_a_season_of_jobs():
    g, msgs = dawson("wages")
    assert not g.over and g.work["week"] == 1 and msgs[0].title == "Work for wages"


def test_a_business_starts_with_a_choice_of_five():
    g, msgs = dawson("business", food=1000)
    assert g.pending == "business" and len(msgs[0].choices) == 6
    msgs = engine.choose(g, "store", rng())
    assert g.shop["kind"] == "store" and g.shop["stock"] > 0 and g.supplies["food"] < 1000
    assert msgs[0].title == "Open for business!"


def test_mining_needs_tools():
    g, msgs = dawson("mine")
    assert g.pending == "dawson" and not g.over
    g, msgs = dawson("mine", tools=1)
    assert not g.over and g.mine and msgs[0].title == "The gold creeks"   # to the creeks


def test_score_rewards_hard_routes():
    g = at(game(), "dawson", date(1898, 6, 1))
    g.over = "won"
    easy = engine.score(g)["total"]
    g.visited.append("peace_river")
    assert engine.score(g)["total"] == round(easy * 2)
    assert "lives" not in engine.score(g)


# ---- graves -----------------------------------------------------------------------------
def test_a_death_on_the_trail_leaves_a_grave_on_the_way():
    g = new_game(["Ada", "Ben", "Cora"])
    g.place, g.leg, g.km_done = None, ("regina", "medicine_hat"), 235.0      # halfway
    g.party[0].health = 1
    g.supplies["food"] = 0
    msgs = engine.pass_day(g, random.Random(1), "rest")
    m = next(m for m in msgs if m.grave is not None)
    gr = g.graves[m.grave]
    assert gr.name == "Ada" and gr.where == "on the trail to Medicine Hat" and gr.words == ""
    a, b = world.PLACES["regina"], world.PLACES["medicine_hat"]
    assert gr.lat == pytest.approx((a.lat + b.lat) / 2, abs=0.01)
    assert gr.lon == pytest.approx((a.lon + b.lon) / 2, abs=0.01)
    assert "Ada has died" in m.text and "Ada has died" in g.diary[-1].text


def test_words_for_the_stone_are_tidied_and_kept():
    g = new_game(["Ada", "Ben", "Cora"])
    g.party[1].health = 1
    g.supplies["food"] = 0
    engine.pass_day(g, random.Random(1), "rest")
    engine.carve(g, 0, "   ")                        # nothing written: nothing changes
    assert g.graves[0].words == "" and not g.diary[-1].mine
    engine.carve(g, 0, "  Loved   by all " + "x" * 80)
    assert g.graves[0].words.startswith("Loved by all") and len(g.graves[0].words) == 40
    again = state.Game.from_json(g.to_json())
    assert again.graves == g.graves


def test_old_saves_without_graves_still_load():
    import json
    g = new_game(["Ada", "Ben", "Cora"])
    d = json.loads(g.to_json())
    del d["graves"]
    assert state.Game.from_json(json.dumps(d)).graves == []


# ---- hunting yourself (the mini-game) -----------------------------------------------------
from dobrowney.core import hunting  # noqa: E402


def test_each_traveller_brings_bullets():
    assert new_game(["A", "B"]).supplies["ammo"] == 2 * world.BULLETS_EACH
    assert "ammo" in world.ITEMS


@pytest.mark.parametrize("place, habitat", [
    ("winnipeg", "prairie"), ("calgary", "prairie"), ("edmonton", "prairie"),
    ("ashcroft", "mountains"), ("chilkoot", "mountains"), ("bennett", "forest"),
    ("dawson", "forest"), ("fort_mcpherson", "tundra"), ("fort_nelson", "forest")])
def test_the_land_decides_the_animals(place, habitat):
    g = new_game(["A", "B", "C"])
    g.place = place
    assert engine.hunt_habitat(g) == habitat


def test_on_a_pass_it_is_mountains():
    g = new_game(["A", "B", "C"])
    g.place, g.leg = None, ("dyea", "chilkoot")
    assert engine.hunt_habitat(g) == "mountains"


def test_the_party_can_carry_100_lb_each():
    g = new_game(["A", "B", "C"])
    g.party[1].sick = True
    s = engine.hunt_setup(g)
    assert s.carry_lb == 200 and s.bullets == 60 and s.habitat == "prairie"


def test_bringing_the_meat_back():
    g = new_game(["A", "B", "C"])
    g.supplies["food"] = 100
    day = g.day
    r = hunting.Result(350, 300, 50, {"deer": 2, "rabbit": 2}, bullets_used=5)
    engine.hunted(g, random.Random(1), r)
    assert g.supplies["food"] == 100 - round(3.2 * 3) + 300
    assert g.supplies["ammo"] == 55 and g.day == day + timedelta(days=1)
    assert "2 deer and 2 rabbits" in g.diary[-1].text and "leave it" in g.diary[-1].text


def test_a_fright_is_only_a_fright():
    g = new_game(["A", "B", "C"])
    g.supplies["food"] = 500                       # (well fed: only the fright counts)
    engine.hunted(g, random.Random(1), hunting.Result(0, 0, 0, {}, 2, fright="bear"))
    assert all(p.alive for p in g.party)
    assert min(p.health for p in g.party) >= 100 - engine.FRIGHT_HEALTH
    assert "bear ran at us" in g.diary[-1].text


# ---- fishing yourself ---------------------------------------------------------------------
from dobrowney.core import fishing  # noqa: E402


def at_place(place, month=8, day=10):
    g = new_game(["A", "B", "C"])
    g.place, g.day = place, date(1898, month, day)
    return g


def kinds(g):
    return {k for k, _ in engine.fish_setup(g).fish}


def test_salmon_run_only_in_their_season_and_rivers():
    assert "salmon" in kinds(at_place("dawson", 8))           # the Yukon's run: July to September
    assert "salmon" not in kinds(at_place("dawson", 6))
    assert "salmon" in kinds(at_place("wrangell", 6))         # the coast: June to October
    assert "salmon" not in kinds(at_place("bennett", 8))      # not in the lakes
    assert "salmon" not in kinds(at_place("fort_simpson", 8)) # not in the Mackenzie
    assert engine.red_salmon(at_place("dawson", 8)) and not engine.red_salmon(at_place("dawson", 7))


def test_lakes_have_more_pike_and_winter_is_ice_fishing():
    lake = dict(engine.fish_setup(at_place("bennett")).fish)
    river = dict(engine.fish_setup(at_place("dawson")).fish)
    assert lake["pike"] > river["pike"] and engine.fish_setup(at_place("bennett")).lake
    s = engine.fish_setup(at_place("teslin", 1))
    assert s.winter and "salmon" not in {k for k, _ in s.fish}


def test_no_fishing_on_the_passes():
    assert not engine.can_fish_yourself(at_place("chilkoot"))
    g = new_game(["A", "B", "C"])
    g.place, g.leg = None, ("dyea", "chilkoot")
    assert not engine.can_fish_yourself(g)
    assert engine.can_fish_yourself(at_place("calgary"))


def test_fresh_fish_for_supper():
    g = at_place("dawson")
    g.supplies["food"], g.days_since_fresh = 100, 80
    engine.fished(g, random.Random(1), fishing.Result(30, 25, 5, {"grayling": 3, "salmon": 1}))
    assert g.supplies["food"] == 100 - round(3.2 * 3) + 25 and g.days_since_fresh == 0
    assert "3 grayling and a salmon" in g.diary[-1].text and "let 5 lb go" in g.diary[-1].text


# ---- variety (#39) --------------------------------------------------------------------------
def walking(seed, day=date(1897, 8, 10)):
    g = at(game(food=2000), "dyea", day)
    g.supplies["ammo"] = 0
    engine.depart(g, "chilkoot")
    leg = g.current_leg()
    engine.travel_day(g, rng(seed))
    return g, engine.speed_km(g, leg)


def test_a_days_walk_goes_further_or_less(monkeypatch):
    NoEvents(monkeypatch)
    done = []
    for seed in range(30):
        g, usual = walking(seed)
        assert usual * 0.75 - 1e-6 <= g.km_done <= usual * 1.25 + 1e-6
        done.append(round(g.km_done, 2))
    assert len(set(done)) > 20                       # hardly two days alike


def test_the_estimate_is_a_range_that_holds(monkeypatch):
    NoEvents(monkeypatch)
    g = at(game(food=2000), "athabasca_landing", date(1898, 6, 1))
    g.boat = True
    d = next(d for d in engine.departures(g) if d.leg.end == "fort_smith")
    assert d.days_lo <= d.days <= d.days_hi and d.days_lo < d.days_hi
    engine.depart(g, "fort_smith")
    days = 0
    while g.leg:
        engine.travel_day(g, rng(days))
        days += 1
    assert d.days_lo <= days <= d.days_hi


def test_the_same_seed_gives_the_same_journey():
    from dobrowney.games.klondike import autoplay
    a, b = autoplay.play("chilkoot", 7), autoplay.play("chilkoot", 7)
    assert a == b
    assert autoplay.play("chilkoot", 8).diary != a.diary


def test_prices_vary_a_little_but_not_in_winnipeg():
    base = world.shop_price(world.ITEMS["clothing"], world.PLACES["calgary"])
    seen = set()
    for day in range(1, 31):
        g = at(game(), "calgary", date(1897, 9, day))
        p = engine.prices(g)["clothing"]
        assert base * 0.9 - 0.01 <= p <= base * 1.1 + 0.01
        assert engine.prices(g)["clothing"] == p                 # the same all day
        seen.add(p)
    assert len(seen) > 3
    g = game()
    assert engine.price_wobble(g) == 1.0 and engine.prices(g)["food"] == world.ITEMS["food"].price


def test_health_has_good_days_and_bad_days():
    changes = set()
    for seed in range(20):
        g = game(food=500)
        for p in g.party:
            p.health = 60
        engine.pass_day(g, rng(seed), "rest")
        changes |= {p.health - 60 for p in g.party}
    assert len(changes) >= 4 and all(abs(c) <= 10 for c in changes)


def test_boats_take_8_to_12_days():
    days = set()
    for seed in range(25):
        g = at(game(tools=1, food=500), "bennett", date(1898, 6, 1))
        engine.do(g, "build", rng(seed))
        days.add((g.day - date(1898, 6, 1)).days)
    assert days <= set(range(8, 13)) and len(days) >= 3


def test_the_diary_notes_the_weather_now_and_then(monkeypatch):
    NoEvents(monkeypatch)
    notes = set()
    for seed in range(40):
        g, _ = walking(seed)
        notes |= {e.text for e in g.diary} & {t for lines in engine.WEATHER.values() for t in lines}
    assert notes
