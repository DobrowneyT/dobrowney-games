"""Which sound goes with what (plain rules), and that every sound is shipped and credited."""
import random
from datetime import date

from dobrowney.core import assets
from dobrowney.core.assets import ROOT
from dobrowney.games.klondike import engine, sounds, state, world

SOUNDS = assets.asset("klondike", "sounds")


def game(**kw):
    g = state.new_game(["A", "B", "C"])
    g.money = 5000
    for k, v in kw.items():
        setattr(g, k, v)
    return g


def test_every_sound_is_shipped_and_credited():
    credits = (ROOT / "CREDITS.md").read_text()
    names = set(sounds.EFFECTS) | set(sounds.LOOPS)
    files = {p.stem for p in SOUNDS.glob("*.ogg")}
    assert names == files                      # nothing missing, nothing unused
    for n in names:
        assert f"`{n}.ogg`" in credits, f"{n}.ogg is not in CREDITS.md"


def test_sounds_are_small():
    for p in SOUNDS.glob("*.ogg"):
        assert p.stat().st_size < 150_000, p.name


def test_the_train_whistles_leaving_and_arriving():
    g = game()
    b = sounds.before(g)
    engine.depart(g, "brandon")
    assert sounds.after(b, g) == ["train_leave"]        # not coins for the fare
    rng = random.Random(1)
    while g.leg:
        b = sounds.before(g)
        engine.travel_day(g, rng)
        while g.pending:
            engine.choose(g, "no", rng)
    assert sounds.after(b, g) == ["train_arrive"]


def test_ships_and_riverboats():
    g = game(place="vancouver", visited=["winnipeg", "vancouver"])
    b = sounds.before(g)
    engine.depart(g, "skagway")
    assert sounds.after(b, g) == ["ship_leave"]
    b = sounds.before(g)
    g.place, g.leg = "skagway", None
    assert sounds.after(b, g) == ["ship_arrive"]
    riverboat = next(l for l in world.LEGS if l.mode == world.RIVERBOAT)
    g = game(place=None, leg=(riverboat.start, riverboat.end))
    b = sounds.before(g)
    g.place, g.leg = riverboat.end, None
    assert sounds.after(b, g) == ["riverboat_arrive"]


def test_walking_off_is_quiet_but_buying_jingles():
    g = game(place="dyea", visited=["winnipeg", "dyea"])
    b = sounds.before(g)
    engine.depart(g, "chilkoot")
    assert sounds.after(b, g) == []                 # footsteps come from the loop
    g = game()
    b = sounds.before(g)
    engine.checkout(g, {"food": 100})
    assert sounds.after(b, g) == ["coins"]
    assert sounds.after(sounds.before(g), g) == []  # nothing happened


def test_the_loop_fits_the_way_you_travel():
    def on(start, end, day=date(1897, 9, 1), boat=False):
        return sounds.ambience(game(place=None, leg=(start, end), day=day, boat=boat))
    leg = {m: next(l for l in world.LEGS if l.mode == m) for m in
           (world.TRAIN, world.STEAMER, world.RIVERBOAT, world.TRAIL, world.PASS, world.BOAT)}
    assert on(leg[world.TRAIN].start, leg[world.TRAIN].end) == "train"
    assert on(leg[world.STEAMER].start, leg[world.STEAMER].end) == "steamer"
    assert on(leg[world.RIVERBOAT].start, leg[world.RIVERBOAT].end) == "riverboat"
    assert on(leg[world.TRAIL].start, leg[world.TRAIL].end) == "walk"
    assert on(leg[world.PASS].start, leg[world.PASS].end) == "climb"
    assert on(leg[world.BOAT].start, leg[world.BOAT].end, boat=True) == "rowing"
    # in winter, river legs are walked on the ice: snow and wind
    assert on(leg[world.BOAT].start, leg[world.BOAT].end, day=date(1898, 1, 10)) == "walk_snow"
    assert on(leg[world.PASS].start, leg[world.PASS].end, day=date(1898, 2, 1)) == "walk_snow"
    assert sounds.ambience(game()) is None          # in town: quiet


# ---- music ------------------------------------------------------------------------------
MUSIC = assets.asset("klondike", "music")


def test_every_tune_is_shipped_and_credited():
    credits = (ROOT / "CREDITS.md").read_text()
    assert {p.stem for p in MUSIC.glob("*.ogg")} == set(sounds.MUSIC)
    for n in sounds.MUSIC:
        assert f"`{n}.ogg`" in credits, f"{n}.ogg is not in CREDITS.md"
    total = sum(p.stat().st_size for p in MUSIC.glob("*.ogg"))
    assert total < 6_000_000, f"music is {total:,} bytes"


def test_every_place_has_a_region_with_a_tune():
    assert set(sounds.REGION) == set(world.PLACES)
    assert set(sounds.REGION.values()) <= set(sounds.MUSIC)


def test_the_music_follows_the_journey():
    autumn = date(1897, 9, 1)
    assert sounds.music_for(game(day=autumn)) == "prairie"                    # Winnipeg
    assert sounds.music_for(game(place=None, leg=("winnipeg", "brandon"), day=autumn)) == "prairie"
    assert sounds.music_for(game(place=None, leg=("calgary", "ashcroft"), day=autumn)) == "coast"
    assert sounds.music_for(game(place="vancouver", day=autumn)) == "coast"
    assert sounds.music_for(game(place=None, leg=("dyea", "chilkoot"), day=autumn)) == "passes"
    assert sounds.music_for(game(place=None, leg=("wrangell", "telegraph_creek"),
                                 day=autumn)) == "river"                   # by riverboat
    assert sounds.music_for(game(place=None, leg=("bennett", "miles_canyon"),
                                 day=date(1898, 6, 1))) == "river"
    assert sounds.music_for(game(place="bennett", day=date(1898, 1, 5))) == "winter"
    assert sounds.music_for(game(place="dawson", day=date(1898, 1, 5))) == "dawson"
    assert sounds.music_for(game(place="dawson", over="won")) == "ending"
    assert sounds.music_for(game(over="lost")) == "ending"
