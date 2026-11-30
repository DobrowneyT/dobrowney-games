"""Which sound goes with what just happened. Plain Python (no pygame), tested like the
rules; the screens play these names with dobrowney.core.audio. The files are in
assets/klondike/sounds/ (built by tools/make_klondike_sounds.py).
"""
from __future__ import annotations

from dataclasses import dataclass

from . import engine, world
from .state import Game

LEAVE = {world.TRAIN: "train_leave", world.STEAMER: "ship_leave",
         world.RIVERBOAT: "riverboat_leave"}
ARRIVE = {world.TRAIN: "train_arrive", world.STEAMER: "ship_arrive",
          world.RIVERBOAT: "riverboat_arrive"}
COINS, PAGE, POPUP = "coins", "page", "popup"
EFFECTS = sorted({*LEAVE.values(), *ARRIVE.values(), COINS, PAGE, POPUP})

# loops while travelling
LOOPS = ["train", "steamer", "riverboat", "rowing", "walk", "climb", "walk_snow"]
LOOP_FOR_MODE = {world.TRAIN: "train", world.STEAMER: "steamer",
                 world.RIVERBOAT: "riverboat", world.BOAT: "rowing",
                 world.UPRIVER: "rowing", world.PASS: "climb", world.TRAIL: "walk"}


@dataclass(frozen=True)
class Before:
    """What the sounds depend on, noted before a move."""
    leg: tuple[str, str] | None
    money: float


def before(g: Game) -> Before:
    return Before(g.leg, g.money)


def after(b: Before, g: Game) -> list[str]:
    """The sounds for what changed since `b`: the train or ship leaving or arriving
    (the fare is part of that), or else money changing hands."""
    if b.leg is None and g.leg:
        leg = g.current_leg()
        if leg and leg.mode in LEAVE:
            return [LEAVE[leg.mode]]
    elif b.leg and g.leg is None and g.place == b.leg[1]:
        leg = next(l for l in world.LEGS if (l.start, l.end) == b.leg)
        if leg.mode in ARRIVE:
            return [ARRIVE[leg.mode]]
    if abs(g.money - b.money) >= 0.005:
        return [COINS]
    return []


def ambience(g: Game) -> str | None:
    """The loop that goes with travelling today: the train, a ship, oars in the water,
    footsteps (slow and heavy on a pass, crunching in the snow with the wind in winter)."""
    leg = g.current_leg()
    if leg is None or g.over:
        return None
    mode = engine.mode_now(g, leg) or leg.mode
    if mode in world.FOOT_MODES and world.is_winter(g.day):
        return "walk_snow"
    return LOOP_FOR_MODE[mode]
