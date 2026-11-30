"""The fishing mini-game's rules (no pygame)."""
import random

import pytest

from dobrowney.core import fishing as F


def game(fish=(("grayling", 1),), **kw):
    return F.Fishing(F.Setup(list(fish), **kw), random.Random(4))


def run(g, secs, reeling=False, dt=1 / 30):
    for _ in range(int(secs / dt)):
        g.update(dt, reeling)


def hook(g, key="grayling", lb=2.0, x=900):
    f = F.Fish(F.SPECIES[key], x, 450, 0, lb, 1)
    g.fish = [f]
    g.hooked, g.state = f, "bite"
    assert g.strike()
    return f


def test_cast_where_the_water_is():
    g = game()
    assert not g.cast(100, 500)                       # on the bank: no
    assert g.cast(800, 2000) and g.state == "casting" and g.target == (800, F.DEPTH[1])
    assert not g.cast(700, 400)                       # mid-air: wait
    run(g, F.LAND_SECS + 0.1)
    assert g.state in ("waiting", "bite") and g.lure[0] == 800


def test_the_lure_sinks_to_where_you_clicked():
    g = game(fish=())
    g.cast(800, 600)
    run(g, 4)
    assert g.state == "waiting" and abs(g.lure[1] - 600) < 5


def test_fish_bite_then_you_strike():
    g = game()
    g.cast(800, 450)
    for _ in range(30 * 60):
        g.update(1 / 30)
        if g.state == "bite":
            break
    assert g.state == "bite" and g.news.startswith("Bite")
    assert g.strike() and g.state == "fighting"


def test_too_slow_and_it_steals_the_bait():
    g = game()
    f = F.Fish(F.SPECIES["grayling"], 800, 450, 0, 2, 1)
    g.fish, g.hooked, g.state, g.lure = [f], f, "bite", (800, 450)
    run(g, F.BITE_SECS + 0.2)
    assert g.state == "waiting" and g.hooked is None and f.scared > 0


def test_reeling_in_a_small_fish():
    g = game()
    hook(g)
    run(g, 10, reeling=True)
    assert g.bag == {"grayling": 1} and g.caught_lb == 2 and g.state == "ready"
    assert len(g.fish) == 1                             # another one swims in


def test_a_big_salmon_snaps_the_line_if_you_never_let_go():
    g = game(fish=(("salmon", 1),))
    hook(g, "salmon", 40)
    run(g, 6, reeling=True)
    assert not g.bag and g.news.startswith("Snap")


def test_a_slack_line_lets_it_go():
    g = game()
    hook(g)
    run(g, F.SLACK_SECS + 3, reeling=False)
    assert not g.bag and "slack" in g.news


def test_careful_reeling_lands_a_big_salmon():
    g = game(fish=(("salmon", 1),))
    hook(g, "salmon", 40)
    reel = True
    for _ in range(30 * 40):
        reel = g.tension < (0.85 if reel else 0.6)
        g.update(1 / 30, reel)
        if g.state != "fighting":
            break
    assert g.bag == {"salmon": 1} and g.caught_lb == 40


def test_only_what_you_can_carry():
    g = game(carry_lb=20)
    g.caught_lb, g.bag = 31, {"pike": 2}
    r = g.result()
    assert g.too_much and (r.carried_lb, r.wasted_lb) == (20, 11) and r.words() == "2 pike"


def test_words():
    assert F.Result(5, 5, 0, {"grayling": 2, "trout": 1}).words() == "2 grayling and a trout"
    assert F.Result(0, 0, 0, {}).words() == "nothing"


def test_ice_fishing_goes_through_the_hole():
    g = game(winter=True)
    assert g.cast(1100, 500) and g.target == (F.HOLE_X, 500)


def test_time_ends_it_but_not_in_the_middle_of_a_fight():
    g = game(seconds=3)
    hook(g, "salmon", 30)
    run(g, 4, reeling=False)
    assert not g.over or g.state != "fighting"
    run(g, 10)
    assert g.over == "time"
    g = game()
    g.stop()
    assert g.over == "stopped" and not g.cast(800, 400)


@pytest.mark.parametrize("key", list(F.SPECIES))
def test_every_fish_swims_where_it_should(key):
    g = game(fish=((key, 1),))
    run(g, 20)
    lo, hi = F.SPECIES[key].depth
    for f in g.fish:
        assert F.WATER[0] <= f.x <= F.WATER[1]
        assert F.depth_y(lo) - 1 <= f.y <= F.depth_y(hi) + 1
        assert F.SPECIES[key].lb[0] <= f.lb <= F.SPECIES[key].lb[1]
