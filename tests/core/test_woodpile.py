"""Stacking firewood (core/woodpile.py): the rules."""
import random

from dobrowney.core import woodpile
from dobrowney.core.woodpile import Stack, pay_factor, verdict


def stack(lengths, **kw):
    """A stack whose logs come in this order."""
    s = Stack(random.Random(1), **kw)
    order = list(lengths)
    s.queue = order[:2]
    rest = iter(order[2:])
    s._new = lambda: next(rest, 1)
    return s


def test_a_log_drops_onto_the_highest_log_beneath_it():
    s = stack([1, 3, 1])
    assert s.landing(4) == 0
    s.drop(4)                                   # a short log in the middle
    assert s.current == 3 and s.landing(3) == 1   # a long one over it rests on top
    s.drop(3)
    assert s.logs == [(0, 4, 1), (1, 3, 3)]
    assert s.gaps == 2                          # under its two ends
    assert s.neatness() == 4 / 6


def test_logs_stay_inside_the_rack():
    s = stack([3, 3])
    assert s.landing(8) is None and not s.drop(8)
    assert s.place_for(9) == 7 and s.place_for(0) == 0 and s.place_for(5) == 4
    assert s.landing(7) == 0


def test_a_neat_full_stack_is_perfect():
    s = stack([2] * 40, cols=4, rows=3)
    for row in range(3):
        for col in (0, 2):
            assert s.drop(col)
    assert s.full and s.done and s.gaps == 0
    assert s.score() == 1.0 and pay_factor(s.score()) == 1.4
    assert not s.drop(0)                        # nothing more goes in


def test_a_gappy_stack_fills_up_fast_and_pays_less():
    s = stack([1, 1, 3, 1, 1], cols=4, rows=2)
    for col in (0, 2, 0, 3, 3):    # a long log laid over a dip leaves a gap under it
        assert s.drop(col)
    assert s.done and s.full and s.gaps == 1
    assert s.gaps > 0 and s.score() < 0.8
    assert pay_factor(s.score()) < 1.25


def test_a_log_too_long_for_the_space_left_is_swapped_for_a_shorter_one():
    s = stack([3, 1, 3, 3], cols=4, rows=1)
    s.drop(0)                                   # 3 spaces taken: one left
    s.drop(3)                                   # the 1 fills it: full
    assert s.done
    s = stack([3, 3], cols=4, rows=1)
    s.drop(1)                                   # one space left on the left
    assert s.current == 1 and s.landing(0) == 0


def test_the_clock():
    s = stack([1] * 10)
    assert s.time_left == woodpile.TIME_LIMIT
    for _ in range(80):
        s.step(1.0)
    assert s.done and s.time_left == 0 and not s.drop(0)
    assert s.score() == 0 and pay_factor(0) == 0.6


def test_logs_come_in_three_lengths():
    s = Stack(random.Random(3))
    seen = set()
    for _ in range(60):
        seen.add(s.current)
        s.queue = [s.next, s._new()]
    assert seen == {1, 2, 3}


def test_what_the_stack_means():
    assert verdict(1.0).startswith("A perfect") and verdict(0.75).startswith("A good")
    assert verdict(0.5).startswith("Not bad") and verdict(0.2).startswith("A wobbly")
