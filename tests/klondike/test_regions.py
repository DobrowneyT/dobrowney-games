"""Which close-up of the old map the journey screen shows."""
import pytest

from dobrowney.games.klondike import regions, state, world


def at(place=None, leg=None):
    g = state.new_game(["A", "B", "C"])
    g.place, g.leg = place, leg
    return g


@pytest.mark.parametrize("key", list(world.PLACES))
def test_every_place_and_its_next_stops_fit_a_close_up(key):
    r = regions.region_for(at(place=key))
    assert r is not regions.WHOLE, key
    for lat, lon in regions.points_of_interest(at(place=key)):
        assert r.contains(lat, lon)


@pytest.mark.parametrize("leg", world.LEGS, ids=lambda l: f"{l.start}-{l.end}")
def test_every_leg_fits_a_close_up(leg):
    assert regions.region_for(at(leg=(leg.start, leg.end))) is not regions.WHOLE


def test_the_close_ups_follow_the_journey():
    assert regions.region_for(at("winnipeg")).key == "prairie"
    assert regions.region_for(at("vancouver")).key == "coast"
    assert regions.region_for(at("skagway")).key == "yukon"
    assert regions.region_for(at(leg=("fort_simpson", "fort_mcpherson"))).key == "north"
    assert regions.region_for(at("fort_nelson")).key == "overland"


@pytest.mark.parametrize("r", [regions.WHOLE] + regions.REGIONS, ids=lambda r: r.key)
def test_projection_goes_both_ways_and_fits_the_map(r):
    p = regions.Projection(r)
    for lat, lon in ((r.lat[0], r.lon[0]), (r.lat[1], r.lon[1]), (sum(r.lat) / 2, sum(r.lon) / 2)):
        x, y = p.xy(lat, lon)
        assert 0 <= x <= regions.MAP_SIZE[0] and 0 <= y <= regions.MAP_SIZE[1]
        assert p.latlon(x, y) == pytest.approx((lat, lon))


def test_the_whole_map_matches_the_old_drawn_map():
    p = regions.Projection(regions.WHOLE)
    x, y = p.xy(world.PLACES["dawson"].lat, world.PLACES["dawson"].lon)
    assert 100 < x < 160 and 180 < y < 220


def test_every_close_up_has_a_small_credited_picture():
    from dobrowney.core import assets
    from dobrowney.core.assets import ROOT
    credits = (ROOT / "CREDITS.md").read_text()
    files = {p.stem for p in assets.asset("klondike", "maps").glob("*.jpg")}
    assert files == {r.key for r in [regions.WHOLE] + regions.REGIONS}
    for key in files:
        assert assets.asset("klondike", "maps", f"{key}.jpg").stat().st_size < 300_000
        assert f"`{key}.jpg`" in credits
