"""The train west (#9): stops, the conductor, the window, the guidebook quiz, the con man."""
import random
from collections import Counter
from datetime import date

import pytest

from dobrowney.games.klondike import autoplay, engine, professions, state, train, world
from dobrowney.games.klondike.people import people_at

STOPS = ["brandon", "regina", "medicine_hat", "calgary"]


def game(jobs=("", "", ""), ages=("grown-up",) * 3, money=500.0):
    g = state.new_game(["Ada", "Ben", "Cora"][:len(jobs)],
                       details=[{"profession": j, "age": a} for j, a in zip(jobs, ages)])
    g.money = money
    g.supplies.update(food=500, medicine=1, clothing=3)
    return g


def ride(g, to, rng, answer="no"):
    """Take the train to the next stop; answer any question with `answer`."""
    msgs = engine.depart(g, to)
    while g.leg:
        msgs += engine.travel_day(g, rng)
        while g.pending:
            msgs += engine.choose(g, answer, rng)
    return msgs


# ---- the stops -----------------------------------------------------------------------------
def test_the_railway_stops_three_times_on_the_way_to_calgary():
    assert [l.end for l in world.legs_from("winnipeg")] == ["brandon"]
    for a, b in zip(["winnipeg"] + STOPS, STOPS):
        leg = next(l for l in world.legs_from(a) if l.end == b)
        assert leg.mode == world.TRAIN
    assert sum(l.km for l in world.LEGS if l.end in STOPS) == pytest.approx(1330, abs=10)
    for stop in STOPS[:3]:
        p = world.PLACES[stop]
        assert p.price_factor and p.kind == "town"           # a store to buy a few things
        assert people_at(stop)                                # someone to talk to


def test_every_stop_is_a_place_to_talk_shop_and_go_on():
    g = game()
    rng = random.Random(2)
    for stop in STOPS[:3]:
        ride(g, stop, rng)
        keys = {a.key for a in engine.actions(g)}
        assert {"shop", "talk", "rest"} <= keys
        assert [d.leg.end for d in engine.departures(g)] == [STOPS[STOPS.index(stop) + 1]]
    assert "guide" not in {a.key for a in engine.actions(g)}  # (only at Regina)


def test_each_train_leg_is_a_day_and_the_whole_line_costs_the_same():
    g = game(money=1000)
    rng = random.Random(1)
    for stop in STOPS:
        start = g.day
        ride(g, stop, rng)
        assert (g.day - start).days == 1
    assert g.day == world.START_DATE.replace(day=world.START_DATE.day + 4)
    assert 1000 - g.money == pytest.approx(0.03 * 1335 * 3, abs=0.02)


# ---- on board ------------------------------------------------------------------------------
def test_one_thing_happens_on_each_prairie_leg_once():
    g = game()
    rng = random.Random(3)
    seen = []
    for stop in STOPS:
        msgs = ride(g, stop, rng)
        seen += [m.title for m in msgs]
    assert seen.count("Tickets, please!") == 1
    assert seen.count("From the window") == 2
    assert seen.count("A bargain?") == 1
    assert {f"train:{s}" for s in ["winnipeg"] + STOPS[:3]} <= set(g.flags)


def test_tickets_are_checked_by_the_conductor_who_speaks():
    g = game()
    msgs = ride(g, "brandon", random.Random(1))
    m = next(m for m in msgs if m.title == "Tickets, please!")
    assert m.voice and m.portrait == "people/conductor" and "Brandon" in m.text


def test_the_window_shows_different_sights_and_the_weather():
    g = game()
    g.weather = "rain"
    a = train.window(g, random.Random(1))
    b = train.window(g, random.Random(1))
    assert a.title == "From the window" and a.text.startswith("Rain streams")
    assert a.text != b.text
    assert sum(1 for f in g.flags if f.startswith("sight:")) == 2
    winter = game()
    winter.day = date(1897, 12, 1)
    assert "wheat" not in train.sights_left(winter)               # no harvest in December
    for k in list(train.SIGHTS):
        winter.flags.append(f"sight:{k}")
    assert train.window(winter, random.Random(1)) is None


def test_the_wheat_is_green_in_july_and_cut_in_august():
    g = game()
    assert g.day.month == 7
    assert train.sight_text(g, "wheat") == train.GREEN_WHEAT
    g.day = date(1897, 8, 20)
    assert "cutting" in train.sight_text(g, "wheat")
    assert train.sight_text(g, "sod") == train.SIGHTS["sod"]


def test_nothing_happens_on_other_train_legs():
    g = game()
    g.place, g.leg, g.km_done = None, ("calgary", "ashcroft"), 0.0
    assert train.on_board(g, random.Random(1), g.current_leg()) is None


# ---- the con man ---------------------------------------------------------------------------
def conman(g, seed):
    rng = random.Random(seed)
    ev = train.conman(g, rng)
    assert ev and ev.choices
    return engine._evs(train.CHOICES["conman"](g, "buy", rng))[0]


def test_saying_no_to_the_con_man_is_always_safe():
    g = game()
    ev = train.conman(g, random.Random(1))
    assert ev.title == "A bargain?" and ev.voice and ev.portrait == "extra/conman"
    out = train.CHOICES["conman"](g, "no", random.Random(1))
    assert out[0].title == "Good thinking!" and g.money == 500
    assert train.conman(g, random.Random(1)) is None              # he's gone


def test_no_con_man_for_a_party_without_money():
    assert train.conman(game(money=10), random.Random(1)) is None


def test_buying_can_go_three_ways():
    titles = Counter()
    for seed in range(300):
        g = game()
        m = conman(g, seed)
        if m.title == "Tricked!":
            titles["robbed"] += 1
            assert g.money == 500 - train.CONMAN_PRICE
            assert g.supplies["medicine"] + g.supplies["clothing"] == 3   # one thing taken
        else:
            caught = "spots" in m.title
            titles["caught" if caught else "stopped"] += 1
            assert g.money == 500 and (caught or m.title == "Stopped just in time!")
    assert set(titles) == {"robbed", "caught", "stopped"}


def rate(jobs=("", "", ""), ages=("grown-up",) * 3, warned=False, n=1000):
    saved = 0
    for seed in range(n):
        g = game(jobs, ages)
        if warned:
            g.stories.append("conductor")
        saved += conman(g, seed).title != "Tricked!"
    return saved / n


def test_a_sharp_eyed_traveller_catches_him():
    plain = rate()
    older = rate(ages=("young", "older", "grown-up"))
    reporter = rate(jobs=("", "reporter", ""))
    assert plain < older < reporter
    assert reporter > 0.65 and plain < 0.45


def test_the_reporter_is_the_one_who_spots_it():
    for seed in range(40):
        g = game(jobs=("", "reporter", ""))
        m = conman(g, seed)
        if "spots" in m.title:
            assert m.title.startswith("Ben")
            return
    pytest.fail("the reporter never spotted him")


def test_talking_to_the_conductor_first_helps():
    g = game()
    assert "conductor's warning" not in train.conman(g, random.Random(1)).text
    g.stories.append("conductor")
    assert "conductor's warning" in train.conman(g, random.Random(1)).text
    assert rate(warned=True) > rate() + 0.1


def test_the_con_man_meets_you_on_the_last_leg():
    g = game()
    rng = random.Random(4)
    for stop in STOPS[:3]:
        ride(g, stop, rng)
    msgs = engine.depart(g, "calgary") + engine.travel_day(g, rng)
    assert g.pending == "conman" and "A bargain?" in [m.title for m in msgs]
    assert g.place == "calgary"                         # the train doesn't wait
    assert engine.actions(g) == []                      # decide first
    engine.choose(g, "no", rng)
    assert not g.pending and engine.actions(g)


# ---- the guidebook at Regina ---------------------------------------------------------------
def at_regina(money=500.0):
    g = game(money=money)
    g.place, g.visited = "regina", ["winnipeg", "brandon", "regina"]
    return g


def test_the_guide_is_sold_at_regina_only_once():
    g = at_regina()
    act = next(a for a in engine.actions(g) if a.key == "guide")
    assert act.ok and "$1" in act.label
    engine.do(g, "guide", random.Random(1))
    assert g.money == 499 and g.flag("guide") and g.pending == "guide"
    while g.pending:
        engine.choose(g, "good", random.Random(1))
    assert "guide" not in {a.key for a in engine.actions(g)}
    broke = at_regina(money=0.5)
    assert not next(a for a in engine.actions(broke) if a.key == "guide").ok


def test_three_tips_on_different_topics_some_good_some_nonsense():
    for seed in range(50):
        picked = train.pick_tips(random.Random(seed))
        tips = [train.TIPS[i] for i in picked]
        assert len({t.topic for t in tips}) == 3
        assert {t.good for t in tips} == {True, False}


def test_the_quiz_says_right_or_not_and_counts():
    g = at_regina()
    rng = random.Random(5)
    msgs = engine.do(g, "guide", rng)
    assert msgs[0].choices == [("good", "Good advice"), ("bad", "Nonsense!")]
    assert "(1 of 3)" in msgs[0].title
    right = 0
    for n in range(3):
        tip = train.TIPS[g.guide["tips"][n]]
        answer = "good" if tip.good else "bad"
        if n == 1:
            answer = "bad" if tip.good else "good"             # get one wrong
        msgs = engine.choose(g, answer, rng)
        assert msgs[0].title == ("Not quite!" if n == 1 else "Right!")
        assert tip.why in msgs[0].text
        right += n != 1
        if n < 2:
            assert g.pending == "guide" and f"({n + 2} of 3)" in msgs[1].title
    assert not g.pending and "2 out of 3" in msgs[-1].text
    assert g.guide["right"] == right == 2
    assert "2 times out of 3" in g.diary[-1].text


def test_a_question_waiting_when_saved_is_asked_again(tmp_path):
    g = at_regina()
    engine.do(g, "guide", random.Random(1))
    engine.choose(g, "good", random.Random(1))
    back = state.load(state.save(g, tmp_path / "s.json"))
    ev = train.again(back)
    assert ev.choices and "(2 of 3)" in ev.title and back.pending == "guide"
    back.pending = "conman"
    assert train.again(back).choices[0][0] == "buy"


# ---- a companion on the train ---------------------------------------------------------------
def test_a_reporter_waits_at_regina_and_can_join():
    c = professions.COMPANIONS["clara"]
    assert c.place == "regina" and c.profession == "reporter"
    g = at_regina()
    assert engine.can_recruit(g, "clara") == ""
    engine.recruit(g, "clara")
    assert g.party[-1].companion == "clara" and g.supplies["food"] == 500 - c.amount
    assert train.spotter(g, random.Random(1))[0].name == "Clara Holt"


# ---- the robot still wins every route -------------------------------------------------------
@pytest.mark.parametrize("route", list(autoplay.ROUTE_PLANS))
def test_every_route_goes_through_the_stops(route):
    g = autoplay.play(route, 3)
    assert g.visited[:5] == ["winnipeg"] + STOPS
    assert g.over == "won"
