"""Running the rapids yourself (#8): the steering mini-game (core/rapids_scene.py), set at
Miles Canyon or Five Finger Rapids, and what happened brought back to the journey."""
from __future__ import annotations

import pygame

from .. import engine, sounds
from .screens import JourneyScreen, Screen
from dobrowney.core.rapids import Run
from dobrowney.core.rapids_scene import RapidsScene


class RapidsScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        g = self.g
        setup = engine.rapids_setup(g, app.rng)
        hint = "A riverman shows you how to read the water." if setup.steer > 1 else ""
        self.scene = RapidsScene(Run(setup), app.audio, self.done, people=len(g.living),
                                 hint=hint, sound_knock="splash")
        self.ticks = pygame.time.get_ticks()
        self.buttons = self.scene.buttons

    def music(self):
        return sounds.music_for(self.g)

    def layout(self):
        self.buttons = self.scene.buttons

    def event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            return self.scene.click(e.pos)
        self.scene.key(e)
        return False

    def update(self):
        now = pygame.time.get_ticks()
        dt, self.ticks = min(0.1, (now - self.ticks) / 1000), now
        if self.app.popups:                          # the Esc menu pauses the river
            self.app.audio.loop(None)
            return
        self.app.audio.loop(None if self.scene.run.done else "rowing")
        self.scene.step(dt, pygame.mouse.get_pos())
        self.buttons = self.scene.buttons

    def draw(self, surf):
        self.scene.draw(surf)

    def done(self, result):
        before = sounds.before(self.g)
        try:
            msgs = engine.ran_rapids(self.g, self.app.rng, result)
        except engine.Refused:
            msgs = []
        self.app.set_screen(JourneyScreen(self.app))
        self.app.after_turn(msgs, before)
