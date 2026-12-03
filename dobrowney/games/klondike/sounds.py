"""Which sound (and which music) goes with what just happened. Plain Python (no pygame), tested like the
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
COINS, PAGE, POPUP, SHOT, SPLASH = "coins", "page", "popup", "shot", "splash"
THUNK = "thunk"                     # a log laid on the woodpile (wages: stacking firewood)
EFFECTS = sorted({*LEAVE.values(), *ARRIVE.values(), COINS, PAGE, POPUP, SHOT, SPLASH, THUNK})

# loops while travelling
LOOPS = ["train", "steamer", "riverboat", "rowing", "walk", "climb", "walk_snow",
         "reel"]                     # (the fishing reel's clicking)
LOOP_FOR_MODE = {world.TRAIN: "train", world.STEAMER: "steamer",
                 world.RIVERBOAT: "riverboat", world.BOAT: "rowing",
                 world.UPRIVER: "rowing", world.PASS: "climb", world.TRAIL: "walk"}


# music (assets/klondike/music/NAME.ogg): one tune per part of the journey
MUSIC = ["title", "prairie", "coast", "passes", "river", "winter", "dawson", "ending"]
REGION = {
    "winnipeg": "prairie", "brandon": "prairie", "regina": "prairie",
    "medicine_hat": "prairie", "calgary": "prairie", "edmonton": "prairie",
    "athabasca_landing": "prairie", "peace_river": "prairie",
    "ashcroft": "coast", "vancouver": "coast", "skagway": "coast", "dyea": "coast",
    "wrangell": "coast", "quesnel": "coast", "hazelton": "coast",
    "white_pass": "passes", "chilkoot": "passes", "telegraph_creek": "passes",
    "fort_st_john": "passes", "fort_nelson": "passes", "wind_river": "passes",
    "bennett": "river", "miles_canyon": "river", "hootalinqua": "river",
    "five_finger": "river", "fort_selkirk": "river", "stewart_river": "river",
    "teslin": "river", "fort_smith": "river", "fort_simpson": "river",
    "fort_mcpherson": "river", "pelly_banks": "river",
    "dawson": "dawson",
}
RIVER_MODES = {world.BOAT, world.UPRIVER, world.RIVERBOAT}


def music_for(g: Game) -> str:
    """The tune for where the party is (or is going): by region, winter anywhere in
    the north from November to March, Dawson's own tune, and the ending."""
    if g.over:
        return "ending"
    if g.place == "dawson":
        return "dawson"
    if world.is_winter(g.day):
        return "winter"
    leg = g.current_leg()
    if leg is None:
        return REGION[g.place]
    if leg.mode == world.PASS:
        return "passes"
    if leg.mode in RIVER_MODES:
        return "river"
    return REGION[leg.end]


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
