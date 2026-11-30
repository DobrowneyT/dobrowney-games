"""Short cut-scenes at key moments of the journey (plain Python, no pygame).

Each is a few old photographs, panned slowly in a frame, with a narrator's words (spoken:
voices.py makes a clip of each, and printed under the picture). They can't be skipped,
are short (about 15 seconds) and each plays once per game (Game.scenes).
ui/cutscene.py shows them; tools/make_klondike_scenes.py makes the pictures.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .state import Game

FRAME = (960, 540)          # the picture's frame on the screen (the pictures are bigger)
FADE = 1.0                  # seconds for one picture to fade into the next
EDGE_FADE = 0.7             # fading in from dark at the start and out at the end


@dataclass(frozen=True)
class Shot:
    picture: str                    # assets/klondike/scenes/<picture>.jpg
    start: tuple[float, float]      # where the frame is: 0..1 of the room to move in x, y
    end: tuple[float, float]        # (0, 0) top left, (1, 1) bottom right
    secs: float


@dataclass(frozen=True)
class Scene:
    key: str
    title: str
    words: str                      # the narrator's (voices.LINES["scene_<key>"])
    shots: tuple[Shot, ...]
    when: Callable[[Game], bool]

    @property
    def secs(self) -> float:
        return sum(s.secs for s in self.shots) - FADE * (len(self.shots) - 1)


SCENES: dict[str, Scene] = {s.key: s for s in [
    Scene("winnipeg", "Leaving Winnipeg",
          "The whistle blows, and the train pulls out of Winnipeg. Ahead lie days of flat "
          "prairie, then the mountains, then the sea. The Klondike is a long way off.",
          (Shot("winnipeg_view", (0, 0.5), (1, 0.5), 7.5),
           Shot("cpr_train", (0, 1), (1, 0), 7.5)),
          lambda g: g.leg == ("winnipeg", "calgary")),
    Scene("rockies", "Into the mountains",
          "The train climbs into the mountains. It crosses tall wooden bridges, curls around "
          "loops, and follows rivers of cold green water from the glaciers.",
          (Shot("bow_valley", (0.5, 1), (0.5, 0), 6),
           Shot("the_loop", (0, 0), (1, 1), 6),
           Shot("illecillewaet", (1, 0), (0, 1), 6)),
          lambda g: g.leg == ("calgary", "ashcroft")),
    Scene("skagway", "Skagway",
          "Skagway! Not long ago there was only one family's cabin here. Now thousands of "
          "gold seekers crowd the beach and the muddy streets, buying supplies for the trail.",
          (Shot("skagway_waterfront", (0, 0.5), (1, 0.5), 9),
           Shot("skagway_broadway", (0.5, 0), (0.5, 1), 7.5)),
          lambda g: g.place == "skagway"),
    Scene("golden_stairs", "The Golden Stairs",
          "The Golden Stairs: fifteen hundred steps cut into the snow. Each climber carries "
          "about fifty pounds at a time, so carrying a whole year of food takes dozens of "
          "trips.",
          (Shot("golden_stairs", (0, 1), (1, 0), 9),
           Shot("the_scales", (0, 0.3), (1, 0.7), 7.5)),
          lambda g: g.leg == ("dyea", "chilkoot")),
    Scene("bennett", "Lake Bennett",
          "At Lake Bennett, thousands of people camp by the shore. They saw logs into planks "
          "by hand and build boats for the long trip down the Yukon River.",
          (Shot("bennett_lake", (0, 0.5), (1, 0.5), 8),
           Shot("whipsawing", (0.3, 1), (0.7, 0), 5.5),
           Shot("bennett_boats", (1, 1), (0, 0.3), 5.5)),
          lambda g: g.place == "bennett"),
    Scene("dawson", "Dawson City",
          "Dawson City! Two years ago this was a swampy moose pasture. Now it is a busy town "
          "of stores, hotels and dance halls, all built on dreams of gold.",
          (Shot("dawson_landing", (0, 0.5), (1, 0.5), 7.5),
           Shot("dawson_front", (0, 0.5), (1, 0.5), 9)),
          lambda g: g.place == "dawson"),
]}


def due(g: Game) -> Scene | None:
    """The cut-scene for this moment, if there is one the player hasn't seen."""
    if g.over:
        return None
    return next((s for s in SCENES.values() if s.key not in g.scenes and s.when(g)), None)


def ease(t: float) -> float:
    """Start and stop gently (0..1 -> 0..1)."""
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def showing(scene: Scene, t: float) -> list[tuple[int, float, float]]:
    """What is on screen `t` seconds in: (shot number, how far through it 0..1, opacity
    0..1), the one underneath first. Two shots overlap while one fades into the next."""
    out, start = [], 0.0
    for i, shot in enumerate(scene.shots):
        end = start + shot.secs
        if start <= t < end or (i == len(scene.shots) - 1 and t >= end):
            alpha = 1.0
            if i > 0 and t < start + FADE:
                alpha = (t - start) / FADE
            out.append((i, min(1.0, (t - start) / shot.secs), alpha))
        start = end - FADE
    return out


def view(shot: Shot, progress: float) -> tuple[float, float]:
    """Where the frame is on the picture, 0..1 of the room in x and y."""
    k = ease(progress)
    return (shot.start[0] + (shot.end[0] - shot.start[0]) * k,
            shot.start[1] + (shot.end[1] - shot.start[1]) * k)


def brightness(scene: Scene, t: float) -> float:
    """Fading in from dark at the start and out at the end (0 dark, 1 full)."""
    return max(0.0, min(1.0, t / EDGE_FADE, (scene.secs - t) / EDGE_FADE))
