import random

import pytest

from dobrowney.games.klondike import autoplay, engine, state


def test_save_and_load_round_trip(tmp_path):
    g = autoplay.play("chilkoot", 2)
    p = state.save(g, tmp_path / "s.json")
    back = state.load(p)
    assert back == g


def test_mid_trip_save_keeps_the_leg(tmp_path):
    g = state.new_game(["A", "B", "C"])
    engine.depart(g, "brandon")
    g.km_done = 100.0
    back = state.load(state.save(g, tmp_path / "s.json"))
    assert back.leg == ("winnipeg", "brandon") and back.km_done == g.km_done


@pytest.mark.parametrize("km, leg, left", [(100, ("winnipeg", "brandon"), 100),
                                           (700, ("regina", "medicine_hat"), 125),
                                           (1329, ("medicine_hat", "calgary"), 284)])
def test_a_save_on_the_old_line_to_calgary_lands_between_the_new_stops(tmp_path, km, leg, left):
    g = state.new_game(["A", "B", "C"])
    g.place, g.leg, g.km_done = None, ("brandon", "regina"), 0.0
    text = g.to_json().replace('"brandon",\n  "regina"', '"winnipeg",\n  "calgary"')
    text = text.replace('"km_done": 0.0', f'"km_done": {km}.0')
    assert '"calgary"' in text
    back = state.Game.from_json(text)
    assert back.leg == leg and back.km_done == left and back.current_leg()


def test_the_journey_starts_the_week_the_news_came():
    from datetime import date
    g = state.new_game(["A", "B"])
    assert g.day == g.started == date(1897, 7, 20)       # #38: the Excelsior and Portland
    g.diary[0].day = "1897-08-02"                          # a game saved before #38
    assert g.started == date(1897, 8, 2)


def test_bad_save_files_are_ignored(tmp_path):
    p = tmp_path / "s.json"
    assert state.load(p) is None
    p.write_text("{not json")
    assert state.load(p) is None


def test_default_save_place_is_per_user(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert state.save_path() == tmp_path / "dobrowney-games" / "klondike" / "save.json"


def test_an_old_klondike_bound_save_is_moved(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    old = tmp_path / "klondike-bound"
    old.mkdir()
    state.save(autoplay.play("white_pass", 0), old / "save.json")
    assert state.load() is not None
    assert not old.exists()


def test_blank_names_get_defaults():
    g = state.new_game(["Ada", " ", ""])
    assert [p.name for p in g.party] == ["Ada", "Traveller 2", "Traveller 3"]


def test_diary_text_has_entries_and_stories():
    g = autoplay.play("white_pass", 1)
    g.stories.append("steele")
    text = state.diary_text(g)
    assert "Arrived at Lake Bennett." in text and "Sam Steele" in text
    assert text.startswith("KLONDIKE BOUND")


@pytest.mark.parametrize("route", list(autoplay.ROUTE_PLANS))
def test_every_route_can_be_won(route):
    for seed in range(5):
        g = autoplay.play(route, seed)
        assert g.over == "won", (route, seed, g.ending)
        assert g.visited[-1] == "dawson"


@pytest.mark.parametrize("plan", ["mine", "wages", "business"])
def test_every_ending_plan(plan):
    g = autoplay.play("stikine", 3, plan=plan)
    assert g.over == "won" and engine.score(g)["total"] > 0


def test_a_starving_outfit_loses():
    g = autoplay.play("overland", 1, outfit={"food": 200, "horses": 2})
    assert g.over == "lost"


# ---- party size (2 to 5) ------------------------------------------------------------------
@pytest.mark.parametrize("n", [2, 3, 4, 5])
def test_each_traveller_brings_money(n):
    from dobrowney.games.klondike import world
    g = state.new_game([f"P{i}" for i in range(n)])
    assert len(g.party) == n and g.money == world.start_money(n)
    assert world.start_money(3) == world.START_MONEY          # the usual party is unchanged


@pytest.mark.parametrize("n", [0, 1, 6])
def test_parties_are_2_to_5(n):
    with pytest.raises(ValueError):
        state.new_game(["X"] * n)


@pytest.mark.parametrize("route", list(autoplay.ROUTE_PLANS))
@pytest.mark.parametrize("party", [2, 5])
def test_small_and_big_parties_can_win_every_route(route, party):
    g = autoplay.play(route, 3, party=party)
    assert g.over == "won", g.diary[-1].text
    assert len(g.party) == party
