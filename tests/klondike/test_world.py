from dobrowney.games.klondike import world
from dobrowney.games.klondike.people import PEOPLE


def reachable(start, forward=True):
    seen, todo = {start}, [start]
    while todo:
        k = todo.pop()
        for leg in world.LEGS:
            a, b = (leg.start, leg.end) if forward else (leg.end, leg.start)
            if a == k and b not in seen:
                seen.add(b)
                todo.append(b)
    return seen


def test_data_is_consistent():
    assert world.check_world() == []


def test_every_place_is_on_a_way_from_winnipeg_to_dawson():
    assert reachable("winnipeg") == set(world.PLACES)
    assert reachable("dawson", forward=False) == set(world.PLACES)


def test_dawson_is_the_only_end():
    ends = {k for k in world.PLACES if not world.legs_from(k)}
    assert ends == {"dawson"}


def test_people_live_in_real_places():
    assert all(p.place in world.PLACES for p in PEOPLE.values())
    assert all(p.story and p.name for p in PEOPLE.values())


def test_every_named_route_can_be_recognised():
    assert world.route_of(["winnipeg", "calgary", "ashcroft", "vancouver", "skagway", "white_pass"]) == "white_pass"
    assert world.route_of(["winnipeg", "ashcroft", "quesnel"]) == "ashcroft_trail"
    assert world.route_of(["winnipeg", "calgary", "edmonton", "peace_river"]) == "peace_river"
    assert world.route_of(["winnipeg", "calgary"]) is None


def test_seasons():
    from datetime import date
    assert world.water_open(date(1898, 7, 1))
    assert not world.water_open(date(1898, 10, 10))
    assert not world.water_open(date(1898, 5, 24))
    assert world.ice_road(date(1898, 1, 5)) and not world.ice_road(date(1898, 4, 5))
    assert world.next_ice_out(date(1897, 11, 1)) == date(1898, 5, 25)
    assert world.next_ice_out(date(1898, 2, 1)) == date(1898, 5, 25)


def test_boats_can_be_built_where_rivers_start():
    assert world.can_build_boat("bennett") and world.can_build_boat("hootalinqua")
    assert not world.can_build_boat("winnipeg")


def test_items_and_prices():
    assert world.shop_price(world.ITEMS["food"], world.PLACES["dawson"]) == 0.30
    assert world.ITEMS["horses"].weight == 0
