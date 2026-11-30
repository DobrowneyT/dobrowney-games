"""The hunting mini-game's rules (no pygame)."""
import random

import pytest

from dobrowney.core import hunting
from dobrowney.core.hunting import Animal, Hunt, Setup, SPECIES


def hunt(habitat="forest", **kw):
    return Hunt(Setup(habitat, **kw), random.Random(3))


def place(h, key, lane=2, x=640.0, direction=1):
    a = Animal(SPECIES[key], x, lane, direction, SPECIES[key].hits)
    h.animals.append(a)
    return a


def middle(a):
    x, y, w, h = a.box()
    return x + w / 2, y + h / 2


def run(h, secs, view_x=0.0, dt=0.1):
    for _ in range(int(secs / dt)):
        h.update(dt, view_x)


def seen(habitat, winter=False, secs=600):
    h = hunt(habitat, winter=winter, seconds=secs + 10)
    kinds = set()
    for i in range(int(secs / 0.1)):
        h.update(0.1, (i * 7) % (hunting.WORLD_W - hunting.VIEW_W))
        kinds |= {a.species.key for a in h.animals}
        h.animals = [a for a in h.animals if a.charge == 0][:3]   # keep the land from filling
    return kinds


def test_animals_live_where_they_should():
    assert "bison" in seen("prairie") and "caribou" not in seen("prairie")
    assert "caribou" in seen("tundra") and "bison" not in seen("tundra")
    assert "moose" in seen("forest")
    assert "bear" not in seen("forest", winter=True)          # asleep for the winter
    for habitat in hunting.HABITATS:
        assert all(k in SPECIES for k, _ in hunting.HABITATS[habitat])


def test_a_hit_brings_meat_and_uses_a_bullet():
    h = hunt(bullets=5)
    deer = place(h, "deer")
    shot = h.shoot(*middle(deer))
    assert shot.down and 70 <= shot.lb <= 130 and h.shot_lb == shot.lb and h.bullets == 4
    assert h.bag == {"deer": 1}
    run(h, 2)
    assert deer not in h.animals                     # it fades away


def test_big_animals_take_more_than_one_bullet():
    h = hunt(bullets=5)
    moose = place(h, "moose", x=900)
    assert not h.shoot(*middle(moose)).down and h.shot_lb == 0
    assert h.shoot(*middle(moose)).down and 300 <= h.shot_lb <= 500


def test_a_miss_startles_the_animals_nearby():
    h = hunt(bullets=5)
    rabbit = place(h, "rabbit", x=700, direction=-1)
    far = place(h, "deer", x=2000)
    shot = h.shoot(600, 100)                          # into the sky
    assert shot.animal is None and h.bullets == 4
    assert rabbit.startled and rabbit.direction == 1  # runs away from the bang
    assert not far.startled


def test_the_nearer_animal_takes_the_bullet():
    h = hunt()
    back = place(h, "deer", lane=1, x=640)
    front = place(h, "deer", lane=2, x=640)
    assert h.shoot(*middle(front)).animal is front and back.hp == 1


def test_you_can_only_carry_so_much():
    h = hunt(bullets=10, carry_lb=200)
    for x in (300, 700, 1100):
        h.shoot(*middle(place(h, "deer", x=x)))
    assert 210 <= h.shot_lb <= 390 and h.too_much
    r = h.result()
    assert r.carried_lb == 200 and r.wasted_lb == h.shot_lb - 200 and r.bullets_used == 3
    assert r.words() == "3 deer"


def test_words_for_what_was_shot():
    r = hunting.Result(10, 10, 0, {"rabbit": 2, "grouse": 1, "moose": 1})
    assert r.words() == "2 rabbits, a grouse and a moose"
    assert hunting.Result(0, 0, 0, {}).words() == "nothing"


def test_out_of_bullets_or_time_ends_the_hunt():
    h = hunt(bullets=1)
    h.shoot(10, 10)
    assert h.over == "bullets" and not h.shoot(10, 10).animal
    h = hunt(seconds=5)
    run(h, 6)
    assert h.over == "time"
    h = hunt()
    h.stop()
    assert h.over == "stopped"


def test_a_charging_bear_can_be_stopped_or_gives_a_fright():
    h = hunt(bullets=5)
    bear = place(h, "bear")
    bear.charge = 0.001
    run(h, 1)
    assert bear.scale > hunting.LANES[2][1]           # it gets bigger: coming closer
    h.shoot(*middle(bear))
    assert h.shoot(*middle(bear)).down and not h.over
    h = hunt(bullets=5)
    h.shot_lb = 120
    place(h, "cougar").charge = 0.001
    run(h, hunting.CHARGE_SECS + 0.5)
    assert h.over == "fright" and h.fright == "cougar"
    assert h.result().carried_lb == 60                # hurried back with half


def test_dangerous_animals_sometimes_charge_when_seen():
    h = hunt("forest", seconds=999)
    bear = place(h, "bear", x=640)
    bear.species = SPECIES["bear"]
    for _ in range(400):
        h.update(0.1, 0)
        bear.x = 640                                  # keep it in view
        if bear.charge:
            break
    assert bear.charge


@pytest.mark.parametrize("habitat", list(hunting.HABITATS))
def test_a_whole_minute_runs_without_trouble(habitat):
    h = hunt(habitat, seconds=60)
    run(h, 61, view_x=1200)
    assert h.over in ("time", "fright")
    assert len([a for a in h.animals if not a.down]) <= hunting.MAX_ANIMALS


def test_no_two_animals_give_the_same_meat():
    h = hunt(bullets=40)
    got = set()
    for i in range(12):
        shot = h.shoot(*middle(place(h, "deer", x=200 + i * 60)))
        got.add(shot.lb)
    assert len(got) > 3 and all(70 <= lb <= 130 for lb in got)
