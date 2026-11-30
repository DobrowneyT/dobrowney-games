"""People speak: every clip is made, from allowed voices, and credited."""
from dobrowney.core import assets
from dobrowney.core.assets import ROOT
from dobrowney.games.klondike import engine, events, voices
from dobrowney.games.klondike.people import PEOPLE

VOICE_DIR = assets.asset("klondike", "voices")


def test_everyone_has_their_own_words_and_a_voice():
    for key, p in PEOPLE.items():
        assert p.says and p.says != p.story, key
        assert key in voices.VOICES, key
    for speaker, _ in voices.LINES.values():
        assert speaker in voices.VOICES


def test_every_clip_is_made_and_nothing_else():
    """Fails when words or a voice change: run tools/make_klondike_voices.py."""
    wanted = set(voices.all_clips())
    files = {p.stem for p in VOICE_DIR.glob("*.ogg")}
    assert wanted - files == set(), "missing clips: run tools/make_klondike_voices.py"
    assert files - wanted == set(), "unused clips: run tools/make_klondike_voices.py"
    assert sum(p.stat().st_size for p in VOICE_DIR.glob("*.ogg")) < 4_000_000


def test_only_public_domain_or_cc0_voices_and_all_credited():
    credits = (ROOT / "CREDITS.md").read_text()
    for model, speed, semitones in voices.VOICES.values():
        assert model in voices.ALLOWED, model
        assert 0.8 <= speed <= 1.3 and abs(semitones) <= 4
    for model in {m for m, _, _ in voices.VOICES.values()}:
        assert f"`{model}`" in credits, model


def test_a_changed_line_needs_a_new_clip():
    assert voices.clip("clerk", "Hello") != voices.clip("clerk", "Hello!")
    assert voices.clip("clerk", "Hello") != voices.clip("rancher", "Hello")


def test_the_mounties_and_the_cat_man_speak():
    import random
    from dobrowney.games.klondike import state
    g = state.new_game(["A", "B", "C"])
    g.place, g.leg, g.km_done = None, ("skagway", "white_pass"), 31.99
    g.supplies["food"] = 5000
    msgs = engine.arrive(g, random.Random(1))
    m = next(m for m in msgs if m.title == "The Mounties")
    assert m.voice == voices.line("mounties_ok") and voices.words("mounties_ok") in m.text
    g = state.new_game(["A", "B", "C"])
    g.place, g.leg, g.km_done = None, ("skagway", "white_pass"), 31.99
    m = next(m for m in engine.arrive(g, random.Random(1)) if m.choices)
    assert m.voice == voices.line("mounties_stop") and voices.words("mounties_stop") in m.text
    ev = events._kitten(g, random.Random(1))
    assert ev.voice == voices.line("kitten") and voices.words("kitten") in ev.text
