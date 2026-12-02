"""Who speaks, with which voice, and the names of the clips (plain Python, no pygame).

People's words (people.py `says`) and a few lines of dialogue in pop-ups are spoken.
The clips are made in advance by tools/make_klondike_voices.py with Piper text-to-speech,
using only voices trained on public-domain or CC0 recordings (CREDITS.md), and shipped
in assets/klondike/voices/. A clip's name comes from the words and the voice, so changing
either needs a new clip (a test checks every clip is there).
"""
from __future__ import annotations

import hashlib

from .cutscenes import SCENES
from .professions import COMPANIONS
from .people import PEOPLE

# the only Piper voices allowed: their recordings are public domain or CC0 (checked on
# 2026-11-29 in each voice's MODEL_CARD at huggingface.co/rhasspy/piper-voices)
ALLOWED = {
    "en_GB-cori-high": "public domain (LibriVox recordings)",
    "en_US-kristin-medium": "public domain (LibriVox recordings)",
    "en_US-ljspeech-medium": "public domain (LJ Speech dataset)",
    "en_US-kathleen-medium": "CC0",
    "en_US-john-medium": "public domain (LibriVox recordings)",
    "en_US-norman-medium": "public domain (LibriVox recordings)",
    "en_US-bryce-medium": "public domain",
    "en_US-joe-medium": "CC0",
    "en_US-mike-medium": "CC0",
}

# speaker -> (Piper voice, speed: >1 is slower, pitch change in semitones)
VOICES: dict[str, tuple[str, float, float]] = {
    "clerk": ("en_US-john-medium", 1.0, 0),
    "conductor": ("en_US-joe-medium", 1.0, -1),
    "homesteader": ("en_US-kristin-medium", 1.08, -1.5),
    "guide_seller": ("en_US-mike-medium", 0.95, 1.5),
    "lunch": ("en_US-kathleen-medium", 0.98, 0),
    "rancher": ("en_US-kathleen-medium", 1.05, 1),
    "teamster": ("en_US-norman-medium", 1.1, -1.5),
    "sailor": ("en_GB-cori-high", 1.0, -0.5),
    "soapy": ("en_US-mike-medium", 1.15, 0),
    "packer": ("en_US-bryce-medium", 1.05, -1),
    "mountie_wp": ("en_US-joe-medium", 1.06, -0.5),
    "martha": ("en_US-kristin-medium", 1.0, 0),
    "steele": ("en_US-norman-medium", 1.1, -2.5),
    "pilot": ("en_US-ljspeech-medium", 1.0, -0.5),
    "trader_h": ("en_US-john-medium", 1.05, -1.5),
    "five": ("en_US-mike-medium", 1.15, 1),
    "selkirk": ("en_GB-cori-high", 1.05, 0.8),
    "london": ("en_US-bryce-medium", 0.97, 1),
    "miner_q": ("en_US-norman-medium", 1.15, -1),
    "gitxsan": ("en_US-joe-medium", 1.08, -1.5),
    "wrangell": ("en_US-john-medium", 1.0, 1),
    "telegraph": ("en_US-kathleen-medium", 1.0, -0.8),
    "teslin": ("en_US-mike-medium", 1.06, -1.5),
    "merchant": ("en_US-john-medium", 0.93, -0.5),
    "scow": ("en_US-ljspeech-medium", 1.05, -1.5),
    "hbc": ("en_US-norman-medium", 1.07, 0.5),
    "simpson": ("en_US-kristin-medium", 1.0, -1),
    "gwichin": ("en_US-bryce-medium", 1.1, -2),
    "destruction": ("en_US-joe-medium", 0.97, 1),
    "priest": ("en_US-norman-medium", 1.12, -0.5),
    "stjohn": ("en_US-bryce-medium", 1.08, -0.5),
    "nelson": ("en_US-mike-medium", 1.06, -0.5),
    "pelly": ("en_US-joe-medium", 0.9, 0.5),
    "jim": ("en_US-bryce-medium", 1.1, -1.5),
    "isaac": ("en_US-norman-medium", 1.12, -2),
    "belinda": ("en_GB-cori-high", 1.02, 0.5),
    # speakers in pop-ups
    "mountie": ("en_US-joe-medium", 1.05, -1.5),
    "cat_seller": ("en_US-john-medium", 0.92, 2),
    "conman": ("en_US-john-medium", 0.95, -1),
    # the cut-scenes' narrator
    "narrator": ("en_US-ljspeech-medium", 1.1, 0),
    # companions waiting in towns (professions.COMPANIONS)
    "mabel": ("en_US-kathleen-medium", 1.0, 0.5),
    "louis": ("en_US-joe-medium", 1.02, 0.8),
    "nils": ("en_US-norman-medium", 1.12, -1),
    "baptiste": ("en_US-bryce-medium", 1.04, 0.5),
    "hattie": ("en_US-kristin-medium", 0.98, 1.5),
    "dr_price": ("en_GB-cori-high", 1.06, -1),
    "clara": ("en_US-ljspeech-medium", 0.98, 0.8),
}

# lines of dialogue in pop-ups: id -> (speaker, words)
LINES: dict[str, tuple[str, str]] = {
    "mounties_ok": ("mountie", "That will do. Welcome to Canada!"),
    "mounties_stop": ("mountie", "You need a year's worth of food for each of you to enter "
                                 "the Yukon. Nobody starves in the Yukon on my watch."),
    "kitten": ("cat_seller", "Want one? Five dollars!"),
    "tickets": ("conductor", "Tickets, please! Thank you, folks. Next stop, Brandon. Sit back "
                             "and enjoy the prairie!"),
    "conman": ("conman", "I own a gold claim on Bonanza Creek, the richest creek in the "
                         "Klondike! But my poor mother is sick, and I must go home. I'll sell "
                         "you the deed for only forty dollars. What a bargain!"),
}
# the cut-scenes, told by the narrator: "scene_<key>"
LINES.update({f"scene_{k}": ("narrator", s.words) for k, s in SCENES.items()})
# companions asking to come along: "companion_<key>"
LINES.update({f"companion_{k}": (k, c.says) for k, c in COMPANIONS.items()})


def clip(speaker: str, words: str) -> str:
    """The clip's name (without .ogg): the speaker and a fingerprint of the words and the
    voice, so new words or a changed voice need a new clip."""
    key = f"{words}|{VOICES[speaker]}"
    return f"{speaker}-{hashlib.sha1(key.encode('utf-8')).hexdigest()[:10]}"


def person_clip(key: str) -> str:
    return clip(key, PEOPLE[key].says)


def line(line_id: str) -> str:
    speaker, words = LINES[line_id]
    return clip(speaker, words)


def words(line_id: str) -> str:
    return LINES[line_id][1]


def all_clips() -> dict[str, tuple[str, str]]:
    """Every clip the game can ask for: name -> (speaker, words)."""
    out = {person_clip(k): (k, p.says) for k, p in PEOPLE.items()}
    out.update({line(i): LINES[i] for i in LINES})
    return out
