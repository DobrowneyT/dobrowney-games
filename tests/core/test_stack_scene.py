"""The firewood-stacking scene (core/stack_scene.py), driven like a player would."""
import os
import random

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame  # noqa: E402

from dobrowney.core.stack_scene import CELL_W, StackScene  # noqa: E402
from dobrowney.core.woodpile import Stack  # noqa: E402


class Ears:
    def __init__(self):
        self.heard = []

    def play(self, name, volume=1.0):
        self.heard.append(name)


def scene(**kw):
    pygame.init()
    got, ears = [], Ears()
    return StackScene(Stack(random.Random(2), **kw), ears, got.append, sound="thunk"), got, ears


def x_of(s, col):
    return s.rack.x + col * CELL_W + CELL_W // 2


def test_clicking_along_the_rack_lays_logs_and_fills_it():
    s, got, ears = scene(cols=6, rows=2)
    surf = pygame.Surface((1280, 720))
    for _ in range(40):
        if s.stack.done:
            break
        st = s.stack                     # the lowest place the log fits, like a tidy player
        col = min((c for c in range(st.cols - st.current + 1) if st.landing(c) is not None),
                  key=lambda c: (st.landing(c), c))
        pointer = (x_of(s, col + (st.current - 1) // 2), 400)
        s.step(1 / 30, pointer)
        s.draw(surf)
        assert s.click(pointer)
    assert s.stack.full and ears.heard and set(ears.heard) == {"thunk"}
    s.draw(surf)
    b = s.buttons[0]
    assert b.key == "stack:done"
    assert not s.click(b.rect.center)    # the app clicks the button
    b.on_click()
    assert got == [s.stack.score()] and got[0] > 0.5


def test_the_arrow_keys_and_space():
    s, _, _ = scene()
    s.cursor = 5
    s.key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT))
    s.key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT))
    assert s.cursor == 3
    want = s.stack.place_for(3)
    s.key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert s.stack.logs == [(0, want, s.stack.logs[0][2])]


def test_the_clock_runs_out_or_stop_here():
    s, got, _ = scene()
    for _ in range(30 * 80):
        s.step(1 / 30, (640, 400))
    assert s.stack.done and s.buttons[0].key == "stack:done"
    s.draw(pygame.Surface((1280, 720)))
    t, _, _ = scene()
    assert t.buttons[0].key == "stack:stop"
    t.buttons[0].on_click()
    assert t.stack.done and t.stack.score() == 0
