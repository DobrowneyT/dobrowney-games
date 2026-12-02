"""The cut-scenes between places (#11): when they play, how long, their pictures and words."""
import json
import os
from datetime import date
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame  # noqa: E402
import pytest  # noqa: E402

from dobrowney.core import assets  # noqa: E402
from dobrowney.games.klondike import cutscenes, voices  # noqa: E402
from dobrowney.games.klondike.cutscenes import FADE, FRAME, SCENES, due  # noqa: E402
from dobrowney.games.klondike.state import new_game  # noqa: E402

ROOT = assets.ROOT
PICS = assets.asset("klondike", "scenes")


def game(place=None, leg=None):
    g = new_game(["Ada", "Ben", "Cora"])
    g.place, g.leg, g.day = place, leg, date(1897, 8, 10)
    return g


@pytest.mark.parametrize("place, leg, key", [
    (None, ("winnipeg", "brandon"), "winnipeg"),
    (None, ("calgary", "ashcroft"), "rockies"),
    ("skagway", None, "skagway"),
    (None, ("dyea", "chilkoot"), "golden_stairs"),
    ("bennett", None, "bennett"),
    ("dawson", None, "dawson"),
])
def test_each_scene_at_its_moment_once(place, leg, key):
    g = game(place, leg)
    assert due(g).key == key
    g.scenes.append(key)
    assert due(g) is None                        # once per game
    g = game(place, leg)
    g.over = "lost"
    assert due(g) is None


@pytest.mark.parametrize("place, leg", [("winnipeg", None), ("calgary", None),
                                        (None, ("calgary", "edmonton")), ("dyea", None),
                                        (None, ("chilkoot", "bennett")), ("vancouver", None)])
def test_no_scene_elsewhere(place, leg):
    assert due(game(place, leg)) is None


def test_scenes_are_short():
    for s in SCENES.values():
        assert 12 <= s.secs <= 20, s.key
        assert 2 <= len(s.shots) <= 3 and all(shot.secs > 2 * FADE for shot in s.shots)
        assert len(s.words.split()) <= 35        # a young reader can follow along


def ogg_secs(path: Path) -> float:
    """An Ogg Vorbis file's length: the last page's sample count (22050 a second)."""
    data = path.read_bytes()
    last = data.rfind(b"OggS")
    return int.from_bytes(data[last + 6:last + 14], "little") / 22050


def test_the_narrator_finishes_before_the_pictures():
    from dobrowney.games.klondike.ui.cutscene import VOICE_AT
    for key, s in SCENES.items():
        clip = assets.asset("klondike", "voices", f"{voices.line(f'scene_{key}')}.ogg")
        assert clip.exists(), f"no clip for scene_{key}: run tools/make_klondike_voices.py"
        assert VOICE_AT + ogg_secs(clip) + 1.0 <= s.secs, key
        assert voices.LINES[f"scene_{key}"] == ("narrator", s.words)


def test_every_picture_is_there_big_enough_and_credited():
    pygame.init()
    credits = (ROOT / "CREDITS.md").read_text()
    used = {shot.picture for s in SCENES.values() for shot in s.shots}
    assert {p.stem for p in PICS.glob("*.jpg")} == used
    data = json.loads((ROOT / "tools" / "klondike_scenes.json").read_text())
    assert set(data) == used
    for name in used:
        img = pygame.image.load(str(PICS / f"{name}.jpg"))
        w, h = img.get_size()
        assert w >= FRAME[0] and h >= FRAME[1], name
        assert w <= 2600 and h <= 1000, name          # light on the old laptop
        assert (PICS / f"{name}.jpg").stat().st_size < 400_000, name
        assert f"`{name}.jpg`" in credits, name
        assert data[name]["licence"] in ("Public domain", "CC0"), name


def test_one_picture_fades_into_the_next():
    s = SCENES["rockies"]
    assert cutscenes.showing(s, 0) == [(0, 0.0, 1.0)]
    first = s.shots[0].secs
    mid_fade = first - FADE / 2
    (a, _, alpha_a), (b, _, alpha_b) = cutscenes.showing(s, mid_fade)
    assert (a, b) == (0, 1) and alpha_a == 1.0 and alpha_b == pytest.approx(0.5)
    assert [i for i, _, _ in cutscenes.showing(s, first + 0.5)] == [1]
    i, progress, alpha = cutscenes.showing(s, s.secs + 3)[-1]     # the end: the last one
    assert i == len(s.shots) - 1 and progress == 1.0 and alpha == 1.0
    for t in [x / 10 for x in range(int(s.secs * 10))]:
        assert cutscenes.showing(s, t), t                           # never a gap


def test_the_frame_pans_gently_from_start_to_end():
    shot = SCENES["golden_stairs"].shots[0]
    assert cutscenes.view(shot, 0) == shot.start
    assert cutscenes.view(shot, 1) == shot.end
    xs = [cutscenes.view(shot, k / 20)[0] for k in range(21)]
    assert xs == sorted(xs)
    assert xs[1] - xs[0] < xs[11] - xs[10]             # slow to start, faster in the middle


def test_fades_in_and_out_of_dark():
    s = SCENES["dawson"]
    assert cutscenes.brightness(s, 0) == 0
    assert cutscenes.brightness(s, s.secs / 2) == 1
    assert cutscenes.brightness(s, s.secs) == 0
