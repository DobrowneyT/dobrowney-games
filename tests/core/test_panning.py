"""Panning for gold (core/panning.py)."""
import random

from dobrowney.core import panning
from dobrowney.core.panning import GOOD, TOO_FAST, Pan


def swirl(pan, speed, secs, dt=1 / 30):
    for _ in range(int(secs / dt)):
        pan.step(dt, speed)


def test_gold_flakes_show_how_rich():
    assert Pan(0).flakes == 0
    assert Pan(2).flakes == 1                          # a colour
    assert Pan(40).flakes == 10
    assert Pan(10_000).flakes == panning.MAX_FLAKES


def test_a_steady_swirl_washes_the_gravel_and_keeps_the_gold():
    pan = Pan(40, random.Random(1))
    swirl(pan, (GOOD + TOO_FAST) / 2, 40)
    assert pan.done and pan.time < 40
    assert pan.gold_left == pan.flakes and pan.result() == 40


def test_too_hard_slops_gold_out():
    pan = Pan(40, random.Random(1))
    swirl(pan, TOO_FAST * 2.2, 40)
    assert pan.done and pan.spilled_gold > 0 and pan.result() < 40


def test_holding_still_does_nothing_until_time_runs_out():
    pan = Pan(40, random.Random(1))
    swirl(pan, 0, 10)
    assert pan.gravel_left > 0.9 and not pan.done
    swirl(pan, 0, panning.TIME_LIMIT)
    assert pan.done                                    # never stuck for ever


def test_either_way_round_works():
    pan = Pan(20, random.Random(2))
    swirl(pan, -1.0, 40)
    assert pan.done and pan.result() == 20


def test_nothing_in_the_pan():
    pan = Pan(0, random.Random(3))
    swirl(pan, 1.0, 40)
    assert pan.result() == 0 and panning.quick(0) == 0 and panning.quick(17) == 17
