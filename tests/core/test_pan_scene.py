"""The panning scene (core/pan_scene.py), driven like a player would."""
import math
import os
import random

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame  # noqa: E402

from dobrowney.core.pan_scene import CENTRE, PanScene, verdict  # noqa: E402
from dobrowney.core.panning import Pan  # noqa: E402


def scene(cents=40):
    pygame.init()
    got = []
    return PanScene(Pan(cents, random.Random(1)), None, got.append), got


def test_swirling_the_mouse_round_washes_the_gravel():
    s, got = scene()
    surf = pygame.Surface((1280, 720))
    a, dt = 0.0, 1 / 30
    for _ in range(30 * 40):
        a += 2 * math.pi * 1.1 * dt                       # a little over a turn a second
        mouse = (CENTRE[0] + 150 * math.cos(a), CENTRE[1] + 150 * math.sin(a))
        s.step(dt, mouse, pressed=True)
        if s.pan.done:
            break
    assert s.pan.done and 0.8 < abs(s.swirl) < 1.5
    s.draw(surf)
    b = s.buttons[0]
    assert b.key == "pan:done"
    assert not s.click(b.rect.center)                    # the app clicks the button
    b.on_click()
    assert got == [40]


def test_holding_an_arrow_key_swirls_steadily():
    s, _ = scene()
    s.key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT))
    for _ in range(30 * 30):
        s.step(1 / 30)
    assert s.pan.done and s.swirl < 0 and s.pan.result() == 40
    s.key(pygame.event.Event(pygame.KEYUP, key=pygame.K_LEFT))
    assert not s.keys


def test_not_pressing_does_nothing():
    s, _ = scene()
    for _ in range(60):
        s.step(1 / 30, (CENTRE[0] + 100, CENTRE[1]), pressed=False)
    assert s.swirl == 0 and s.pan.gravel_left > 0.95
    s.draw(pygame.Surface((1280, 720)))


def test_what_the_pan_means():
    assert verdict(0) == "Nothing at all."
    assert verdict(3).startswith("Nothing much")
    assert verdict(8).startswith("Poor") and verdict(30).startswith("Fair")
    assert verdict(60) == "Good pay!" and verdict(150).startswith("Rich")
