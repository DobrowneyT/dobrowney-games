"""Klondike's hunting trip: the shared hunting mini-game (core/hunt_scene.py) set where
the party is, and its result brought back to the journey."""
from __future__ import annotations

import random

import pygame

from .. import engine, sounds, world
from dobrowney.core.hunt_scene import HuntScene
from dobrowney.core.hunting import VIEW_H
from .screens import JourneyScreen, Screen


class HuntScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        g = self.g
        where = world.PLACES[g.place].name if g.place else \
            f"the trail to {world.PLACES[g.leg[1]].name}"
        self.scene = HuntScene(engine.hunt_setup(g), app.audio, self.done,
                               rng=random.Random(app.rng.random()), place=where)
        self.ticks = pygame.time.get_ticks()
        self.buttons = self.scene.buttons

    def layout(self):
        self.buttons = self.scene.buttons

    def event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            return self.scene.click(e.pos)          # False on a button: the app clicks it
        self.scene.key(e)
        return False

    def update(self):
        now = pygame.time.get_ticks()
        dt, self.ticks = (now - self.ticks) / 1000, now
        if self.app.popups:                         # the Esc menu pauses the hunt
            return
        mouse = pygame.mouse.get_pos()
        self.scene.step(dt, mouse)
        self.buttons = self.scene.buttons
        aiming = not self.scene.hunt.over and 80 < mouse[1] < VIEW_H and \
            not any(b.rect.collidepoint(mouse) for b in self.buttons)
        pygame.mouse.set_visible(not aiming)        # the crosshair instead of the arrow

    def draw(self, surf):
        self.scene.draw(surf)

    def done(self, result):
        pygame.mouse.set_visible(True)
        before = sounds.before(self.g)
        try:
            msgs = engine.hunted(self.g, self.app.rng, result)
        except engine.Refused:
            msgs = []
        self.app.set_screen(JourneyScreen(self.app))
        self.app.after_turn(msgs, before)


def hunting_choice(app) -> None:
    """'Hunt and fish': go yourself (the mini-game) or let the game do it."""
    g = app.game
    bullets = g.supplies["ammo"]

    def go_yourself():
        app.close_popup()
        app.set_screen(HuntScreen(app))

    def quick():
        app.close_popup()
        app.screen.run(engine.do, g, "hunt", app.rng)

    buttons = []
    if engine.can_hunt_yourself(g):
        buttons.append((f"Go hunting yourself ({bullets} bullets)", go_yourself))
    buttons += [("Let the others hunt and fish (quick)", quick), ("Not now", app.close_popup)]
    text = ("Go hunting yourself: look around and aim with the mouse. Or let the others "
            "hunt and fish for the day.")
    if not bullets:
        text += " You have no bullets left: buy some at a store to go hunting yourself."
    app.popup("Hunting and fishing", text, buttons)
