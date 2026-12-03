"""The busy-hour scene (core/serve_scene.py), driven like a player would."""
import os
import random

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame  # noqa: E402
import pytest  # noqa: E402

from dobrowney.core.serve_scene import THEMES, ServeScene, draw_good, goods_of  # noqa: E402
from dobrowney.core.serving import Counter  # noqa: E402


class Ears:
    def __init__(self):
        self.heard = []

    def play(self, name, volume=1.0):
        self.heard.append(name)


def scene(theme="bakery"):
    pygame.init()
    got, ears = [], Ears()
    s = ServeScene(theme, Counter(goods_of(theme), random.Random(1)), ears, got.append,
                   sound="coins")
    return s, got, ears


def test_clicking_the_shelf_serves_the_customers():
    s, got, ears = scene()
    surf = pygame.Surface((1280, 720))
    for _ in range(30 * 70):
        s.step(1 / 30)
        for c in list(s.counter.customers):
            if c.waited > 1.5:
                b = next(b for b in s.shelf if b.key == f"serve:{c.want}")
                assert s.click(b.rect.center)
        if s.counter.done:
            break
    s.draw(surf)
    assert s.counter.served > 10 and s.counter.lost == 0 and ears.heard
    b = s.buttons[0]
    assert b.key == "serve:done" and not s.click(b.rect.center)
    b.on_click()
    assert got == [1.0]


def test_the_number_keys_and_mistakes():
    s, _, _ = scene("laundry")
    for _ in range(60):
        s.step(1 / 30)
    want = s.counter.customers[0].want
    n = goods_of("laundry").index(want)
    s.key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1 + n))
    assert s.counter.served == 1
    s.key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1 + n))
    assert s.counter.mistakes == 1 and s.flash


def test_customers_who_wait_too_long_leave():
    s, got, _ = scene("store")
    for _ in range(30 * 61):
        s.step(1 / 30)
    assert s.counter.done and s.counter.lost > 0
    s.draw(pygame.Surface((1280, 720)))
    s.buttons[0].on_click()
    assert got == [0.0]


@pytest.mark.parametrize("theme", list(THEMES))
def test_every_theme_draws_its_goods(theme):
    s, _, _ = scene(theme)
    surf = pygame.Surface((1280, 720))
    for _ in range(90):
        s.step(1 / 30)
    s.draw(surf)
    assert len(goods_of(theme)) == 4
    for key in goods_of(theme):
        tile = pygame.Surface((100, 100))
        tile.fill((0, 0, 0))
        draw_good(tile, key, tile.get_rect())
        assert pygame.transform.average_color(tile) != (0, 0, 0, 255)    # something drawn
