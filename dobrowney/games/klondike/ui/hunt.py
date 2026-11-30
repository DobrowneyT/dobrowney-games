"""Klondike's hunting and fishing trips: the shared mini-games (core/hunt_scene.py,
core/fish_scene.py) set where the party is, and their results brought back to the journey."""
from __future__ import annotations

import random

import pygame

from .. import engine, sounds, world
from dobrowney.core.fish_scene import FishScene
from dobrowney.core.hunt_scene import HuntScene
from dobrowney.core.hunting import VIEW_H
from .screens import JourneyScreen, Screen


def where(g) -> str:
    return world.PLACES[g.place].name if g.place else f"the trail to {world.PLACES[g.leg[1]].name}"


class TripScreen(Screen):
    """A mini-game scene on a screen of its own; `scene` and `bring_back` come from below."""
    bring_back = staticmethod(engine.hunted)

    def __init__(self, app):
        super().__init__(app)
        self.scene = self.make_scene()
        self.ticks = pygame.time.get_ticks()
        self.buttons = self.scene.buttons

    def make_scene(self):
        raise NotImplementedError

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
        if self.app.popups:                         # the Esc menu pauses the trip
            return
        self.step(dt, pygame.mouse.get_pos())
        self.buttons = self.scene.buttons

    def step(self, dt, mouse):
        self.scene.step(dt, mouse)

    def draw(self, surf):
        self.scene.draw(surf)

    def done(self, result):
        pygame.mouse.set_visible(True)
        before = sounds.before(self.g)
        try:
            msgs = self.bring_back(self.g, self.app.rng, result)
        except engine.Refused:
            msgs = []
        self.app.set_screen(JourneyScreen(self.app))
        self.app.after_turn(msgs, before)


class HuntScreen(TripScreen):
    bring_back = staticmethod(engine.hunted)

    def make_scene(self):
        return HuntScene(engine.hunt_setup(self.g), self.app.audio, self.done,
                         rng=random.Random(self.app.rng.random()), place=where(self.g))

    def step(self, dt, mouse):
        self.scene.step(dt, mouse)
        aiming = not self.scene.hunt.over and 80 < mouse[1] < VIEW_H and \
            not any(b.rect.collidepoint(mouse) for b in self.scene.buttons)
        pygame.mouse.set_visible(not aiming)        # the crosshair instead of the arrow


class FishScreen(TripScreen):
    bring_back = staticmethod(engine.fished)

    def make_scene(self):
        g = self.g
        return FishScene(engine.fish_setup(g), self.app.audio, self.done,
                         rng=random.Random(self.app.rng.random()), place=where(g),
                         red_salmon=engine.red_salmon(g))

    def step(self, dt, mouse):
        self.scene.step(dt, mouse, pressed=pygame.mouse.get_pressed()[0])


def hunting_choice(app) -> None:
    """'Hunt and fish': go yourself (the mini-game) or let the game do it."""
    g = app.game
    bullets = g.supplies["ammo"]

    def go_yourself():
        app.close_popup()
        app.set_screen(HuntScreen(app))

    def go_fishing():
        app.close_popup()
        app.set_screen(FishScreen(app))

    def quick():
        app.close_popup()
        app.screen.run(engine.do, g, "hunt", app.rng)

    buttons = []
    if engine.can_hunt_yourself(g):
        buttons.append((f"Go hunting yourself ({bullets} bullets)", go_yourself))
    if engine.can_fish_yourself(g):
        buttons.append(("Go fishing yourself" if not engine.world.is_winter(g.day)
                        else "Go ice fishing yourself", go_fishing))
    buttons += [("Let the others hunt and fish (quick)", quick), ("Not now", app.close_popup)]
    text = ("Go hunting or fishing yourself, with the mouse. Or let the others hunt and "
            "fish for the day.")
    if not bullets:
        text += " You have no bullets left: buy some at a store to go hunting yourself."
    app.popup("Hunting and fishing", text, buttons)
