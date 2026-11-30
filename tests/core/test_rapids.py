"""Running the rapids (core/rapids.py and core/rapids_scene.py)."""
import os

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame  # noqa: E402
import pytest  # noqa: E402

from dobrowney.core import rapids  # noqa: E402
from dobrowney.core.rapids import BOAT_R, Run, Setup  # noqa: E402
from dobrowney.core.rapids_scene import RapidsScene  # noqa: E402


def pilot(run, look=260):
    """A careful steersman: aims for the clearest spot a little way ahead."""
    d, s = run.travelled, run.setup
    c, hw = run.centre(d + 120), run.half(d + 120)
    lo, hi = c - hw + 30, c + hw - 30
    if s.kind == "fingers" and -700 < d - rapids.fingers_at(s) < 150:
        lo = max(lo, rapids.safe_channel(s)[0] + 26)
    best, score = run.x, -1e9
    ahead = [h for h in run.hazards if 0 < h.d - d < look]
    for x in range(int(lo), int(hi) + 1, 8):
        sc = -abs(x - run.x) * 0.15
        for h in ahead:
            gap = abs(h.x - x) - h.r - BOAT_R
            if gap < 30:
                sc -= (30 - gap) * 10 * (1 - (h.d - d) / look * 0.5)
        if sc > score:
            best, score = x, sc
    return best


def play(run, steer=pilot):
    frame, target = 0, run.x
    while not run.done:
        if frame % 4 == 0:                             # a steersman looks ahead now and then
            target = steer(run)
        run.step(1 / 30, target_x=target)
        frame += 1
    return run


@pytest.mark.parametrize("kind", ["canyon", "fingers"])
def test_a_careful_steersman_gets_through(kind):
    hits = [play(Run(Setup("x", kind, seed=s))).hits for s in range(20)]
    assert sum(h == 0 for h in hits) >= 5                 # often a clean run
    assert sum(h >= 4 for h in hits) <= 1                 # hardly ever wrecked
    assert 25 < Run(Setup("x", kind)).setup.length / Run(Setup("x", kind)).setup.speed < 45


def test_letting_the_boat_drift_wrecks_it():
    wrecked = sum(play(Run(Setup("x", "canyon", seed=s)), steer=lambda r: r.x).wrecked
                  for s in range(10))
    assert wrecked >= 5


def test_only_the_right_hand_channel_is_safe_at_five_fingers():
    def through(channel_x):
        s = Setup("x", "fingers", seed=3)
        run = Run(s)
        run.travelled = rapids.fingers_at(s) - 300
        run.x = channel_x
        while run.travelled < rapids.fingers_at(s) + 200:
            run.step(1 / 30, target_x=channel_x)
        return run.hits
    s = Setup("x", "fingers", seed=3)
    lo, hi = rapids.safe_channel(s)
    assert through((lo + hi) / 2) == 0
    c = rapids.centre(s, rapids.fingers_at(s))
    assert through(c) > 0                              # the middle: rough water


def test_a_whirlpool_in_miles_canyon_pulls_the_boat():
    s = Setup("x", "canyon", seed=2)
    run = Run(s)
    whirl = next(h for h in run.hazards if h.kind == "whirl")
    run.travelled = whirl.d - 20
    run.x = whirl.x + 50
    run.step(0.1)
    assert run.vx < 0 and run.spin > 0


def test_banks_knock_the_boat_back():
    run = Run(Setup("x", "canyon", seed=1))
    run.travelled = 300
    run.x = run.centre(300) - run.half(300) - 50
    run.step(1 / 30)
    assert run.hits == 1 and run.x > run.centre(run.travelled) - run.half(run.travelled)
    run.x = 0
    run.step(1 / 30)
    assert run.hits == 1                               # a moment's grace after a knock


def test_a_riverman_steers_better_and_the_boat_takes_more():
    slow, fast = Run(Setup("x", "canyon")), Run(Setup("x", "canyon", steer=1.35))
    for r in (slow, fast):
        r.step(0.2, steer=1)
    assert fast.vx > slow.vx


def test_courses_are_the_same_for_a_seed_and_never_blocked():
    for kind in ("canyon", "fingers"):
        for seed in range(30):
            s = Setup("x", kind, seed=seed)
            assert [vars(h) for h in rapids.course(s)] == [vars(h) for h in rapids.course(s)]
            hz = [h for h in rapids.course(s) if h.kind in ("rock", "wave")]
            for h in hz:                               # a gap the boat fits through, by each one
                c, hw = rapids.centre(s, h.d), rapids.half_width(s, h.d)
                row = sorted([c - hw] + [x for g in hz if abs(g.d - h.d) < 60
                                         for x in (g.x - g.r, g.x + g.r)] + [c + hw])
                gaps = [b - a for a, b in zip(row[::2], row[1::2])]
                assert max(gaps) > 2 * BOAT_R + 30, (kind, seed, h)


def test_the_scene_plays_with_keys_and_mouse_and_draws():
    pygame.init()
    got = []
    run = Run(Setup("Five Finger Rapids", "fingers", seed=4))
    scene = RapidsScene(run, None, got.append, people=4)
    surf = pygame.Surface((1280, 720))
    scene.key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT))
    scene.step(0.2)
    assert run.vx < 0
    scene.key(pygame.event.Event(pygame.KEYUP, key=pygame.K_LEFT))
    scene.step(1 / 30, (100, 300))
    for _ in range(10):
        scene.step(1 / 30, (1200, 300))                # the mouse moved: follow it
    assert scene.use_mouse and run.vx > 0
    while not run.done:
        scene.step(1 / 30, (int(pilot(run)), 300))
        if int(run.time * 30) % 20 == 0:
            scene.draw(surf)
    scene.draw(surf)
    assert scene.buttons and scene.buttons[0].key == "rapids:done"
    scene.buttons[0].on_click()
    assert got and got[0].hits == run.hits
