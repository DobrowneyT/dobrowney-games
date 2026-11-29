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
    engine.depart(g, "calgary")
    engine.travel_day(g, random.Random(1))
    back = state.load(state.save(g, tmp_path / "s.json"))
    assert back.leg == ("winnipeg", "calgary") and back.km_done == g.km_done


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
