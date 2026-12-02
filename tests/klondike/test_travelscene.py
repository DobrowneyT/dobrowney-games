"""The moving picture of the journey (#5)."""
import os
from datetime import date

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame  # noqa: E402
import pytest  # noqa: E402

from dobrowney.games.klondike import engine  # noqa: E402
from dobrowney.games.klondike.state import new_game  # noqa: E402
from dobrowney.games.klondike.ui import travelscene  # noqa: E402
from dobrowney.games.klondike.ui.travelscene import TravelScene, scene_kind  # noqa: E402


def on(leg, day=date(1897, 8, 10)):
    g = new_game(["Ada", "Ben", "Cora"])
    g.place, g.leg, g.day = None, leg, day
    return g


def at(place, day):
    g = new_game(["Ada", "Ben", "Cora"])
    g.place, g.day = place, day
    return g


@pytest.mark.parametrize("leg, kind", [
    (("winnipeg", "brandon"), "train"),
    (("vancouver", "skagway"), "steamer"),
    (("wrangell", "telegraph_creek"), "riverboat"),
    (("bennett", "miles_canyon"), "rowing"),
    (("fort_mcpherson", "wind_river"), "rowing"),
    (("dyea", "chilkoot"), "climb"),
    (("chilkoot", "bennett"), "walk"),
])
def test_each_way_of_travelling_has_its_picture(leg, kind):
    assert scene_kind(on(leg)) == kind


def test_walking_on_the_ice_in_mid_winter():
    assert scene_kind(on(("bennett", "miles_canyon"), date(1898, 1, 15))) == "walk"


def test_snowed_in_at_a_cabin_only_while_every_way_on_is_iced():
    assert scene_kind(at("bennett", date(1897, 11, 5))) == "cabin"     # freezing up
    assert scene_kind(at("bennett", date(1897, 8, 5))) is None         # free to go: the map
    assert scene_kind(at("winnipeg", date(1897, 11, 5))) is None       # the train still runs
    g = at("bennett", date(1897, 11, 5))
    g.over = True
    assert scene_kind(g) is None


@pytest.mark.parametrize("kind", list(travelscene.SPEED))
@pytest.mark.parametrize("winter", [False, True])
def test_every_scene_draws_and_moves(monkeypatch, kind, winter):
    pygame.init()
    monkeypatch.setattr(travelscene, "scene_kind", lambda g: kind)
    g = on(("dyea", "chilkoot"), date(1898, 1, 10) if winter else date(1897, 8, 10))
    g.supplies["horses"] = 2
    g.weather = "snow" if winter else "rain"
    scene = TravelScene(pygame.Rect(16, 16, 768, 688))
    surf = pygame.Surface((1280, 720))
    for _ in range(30):
        scene.update(g, 1 / 30, moving=True)
        scene.draw(surf, g)
    assert scene.kind == kind
    assert (scene.travelled > 0) == (kind != "cabin")
    assert scene.weather.kind == ("snow" if winter or kind == "cabin" else "rain")
    if kind in ("train", "steamer", "riverboat", "cabin"):
        assert scene.puffs                           # smoke
    if kind in ("walk", "climb"):
        assert len(scene.walkers) == 3 and len(scene.horses) == 2


def test_it_slows_to_a_stop_when_the_party_stops():
    pygame.init()
    g = on(("winnipeg", "brandon"))
    scene = TravelScene(pygame.Rect(0, 0, 768, 688))
    for _ in range(60):
        scene.update(g, 1 / 30, moving=True)
    assert scene.speed > travelscene.SPEED["train"] * 0.8
    for _ in range(90):
        scene.update(g, 1 / 30, moving=False)
    assert scene.speed < 1
    at_rest = scene.travelled
    scene.update(g, 1 / 30, moving=False)
    assert scene.travelled - at_rest < 0.1


def test_the_pictures_are_built_again_only_when_something_changes():
    pygame.init()
    g = on(("chilkoot", "bennett"))
    scene = TravelScene(pygame.Rect(0, 0, 768, 688))
    scene.update(g, 0.1, True)
    first = scene.walkers
    scene.update(g, 0.1, True)
    assert scene.walkers is first
    g.party[0].health = 0                            # one fewer walking
    scene.update(g, 0.1, True)
    assert len(scene.walkers) == 2


def test_travelling_sets_the_days_weather(monkeypatch):
    from dobrowney.games.klondike import events
    import random
    monkeypatch.setattr(events, "roll", lambda *a, **k: None)
    seen = set()
    for seed in range(30):
        for day, allowed in ((date(1897, 8, 10), {"clear", "rain"}), (date(1898, 1, 10), {"clear", "snow"})):
            g = at("dyea", day)
            g.supplies["food"] = 2000
            engine.depart(g, "chilkoot")
            engine.travel_day(g, random.Random(seed))
            assert g.weather in allowed
            seen.add(g.weather)
    assert seen == {"clear", "rain", "snow"}
