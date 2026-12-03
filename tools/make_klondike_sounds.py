"""Build assets/klondike/sounds/*.ogg and music/*.ogg from CC0 / public-domain recordings.

Developer tool, not part of the game: it needs ffmpeg and python3-numpy (both apt
packages). The game only ever loads the finished .ogg files. CREDITS.md lists each
output file, the recordings it is made from and their licences.

Get the sources first (one folder, any location):

    SOURCES/kenney/   the unzipped Kenney packs "RPG Audio", "Impact Sounds" and
                      "Interface Sounds" (kenney.nl, CC0)
    SOURCES/commons/  these Wikimedia Commons files, saved under their file names with
                      spaces as underscores: Parovoz_sound.ogg, Steam_engine.ogg,
                      Cruise_ship_Albatros_ship_horn.ogg, Blümlisalp_Horn.ogg,
                      Howling_wind.ogg, Shallow_small_river_with_stony_riverbed.ogg
    SOURCES/music/    the Wikimedia Commons recordings named in MUSIC below, saved the
                      same way

    python3 tools/make_klondike_sounds.py SOURCES

Sounds marked "made here" in CREDITS.md (splashes, the steam hiss, the log's thunk) are generated below
from random noise with a fixed seed, so every run gives the same files.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

SR = 44100
OUT = Path(__file__).resolve().parents[1] / "assets" / "klondike" / "sounds"
MUSIC_OUT = OUT.parent / "music"

# music: name -> (Commons file, start, end in seconds). Each tune is levelled to the
# same loudness, faded out at the end and followed by a short pause, so when it loops
# it sounds like the tune starting again. Mono, 32 kHz, small.
MUSIC = {
    "title": ("Scott_Joplin_-_Maple_Leaf_Rag_(1899).ogg", 0, 150),
    "prairie": ("Anonimo,_«Red_River_Valley»_-_Versione_per_2_violini_e_strumenti_a_corde.ogg",
                0, 147),
    "coast": ("Musopen_-_Morning.ogg", 0, 155),
    "passes": ("Musopen_-_In_the_Hall_Of_The_Mountain_King.ogg", 0, 154.1),
    "river": ("Smetana,_Má_vlast_-_Vltava_-_The_Moldau.ogg", 55, 215),
    "winter": ("Gymnopedie_No._1..ogg", 0, 100),
    "dawson": ("Scott_Joplin_-_Peacherine_Rag_(1901).ogg", 0, 150),
    "ending": ("Goin'_Home_-_Concert_Band_-_United_States_Air_Force_Band.mp3", 0, 186.8),
}
rng = np.random.default_rng(1897)


# ---- reading, cutting, mixing ---------------------------------------------------------
def load(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1",
                          "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def cut(x: np.ndarray, a: float, b: float) -> np.ndarray:
    return x[int(a * SR):int(b * SR)].copy()


def fade(x: np.ndarray, fin: float = 0.01, fout: float = 0.05) -> np.ndarray:
    x = x.copy()
    n_in, n_out = int(fin * SR), int(fout * SR)
    if n_in:
        x[:n_in] *= np.linspace(0, 1, n_in)
    if n_out:
        x[-n_out:] *= np.linspace(1, 0, n_out)
    return x


def db(v: float) -> float:
    return 10 ** (v / 20)


def peak_to(x: np.ndarray, dbfs: float) -> np.ndarray:
    return x * (db(dbfs) / max(np.abs(x).max(), 1e-9))


def rms_to(x: np.ndarray, dbfs: float) -> np.ndarray:
    return x * (db(dbfs) / max(np.sqrt((x ** 2).mean()), 1e-9))


def silence(secs: float) -> np.ndarray:
    return np.zeros(int(secs * SR), np.float32)


def put(dst: np.ndarray, src: np.ndarray, t: float, gain: float = 1.0) -> None:
    """Mix src into dst at t seconds (wrapping round the end, for loops)."""
    i = int(t * SR) % len(dst)
    n = min(len(src), len(dst))
    first = min(n, len(dst) - i)
    dst[i:i + first] += src[:first] * gain
    dst[:n - first] += src[first:n] * gain


def loopify(x: np.ndarray, secs: float, xfade: float = 0.3) -> np.ndarray:
    """A seamless loop `secs` long: the bit after the end is cross-faded into the start."""
    n, c = int(secs * SR), int(xfade * SR)
    assert len(x) >= n + c, "source too short for this loop"
    out = x[:n].copy()
    t = np.linspace(0, np.pi / 2, c)
    out[:c] = x[:c] * np.sin(t) + x[n:n + c] * np.cos(t)
    return out


def band(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(spec, len(x)).astype(np.float32)


def slower(x: np.ndarray, factor: float) -> np.ndarray:
    """Play slower and lower, like a tape (factor 0.5 = half speed, an octave down)."""
    idx = np.arange(0, len(x) - 1, factor)
    return np.interp(idx, np.arange(len(x)), x).astype(np.float32)


def best_loop_length(x: np.ndarray, lo: float, hi: float) -> float:
    """The length between lo and hi seconds where the rhythm repeats best."""
    hop = 441
    env = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x) - hop, hop)])
    env -= env.mean()
    best, best_lag = -2.0, lo
    for lag in range(int(lo * SR / hop), int(hi * SR / hop)):
        a, b = env[:-lag], env[lag:]
        c = float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9))
        if c > best:
            best, best_lag = c, lag * hop / SR
    return best_lag


# ---- sounds made here ------------------------------------------------------------------
def noise(secs: float) -> np.ndarray:
    return rng.standard_normal(int(secs * SR)).astype(np.float32)


def envelope(secs: float, attack: float, decay: float) -> np.ndarray:
    t = np.arange(int(secs * SR)) / SR
    return (np.minimum(t / attack, 1) * np.exp(-np.maximum(t - attack, 0) / decay)).astype(np.float32)


def splash(secs: float = 0.5, lo: float = 350, hi: float = 3000, decay: float = 0.12) -> np.ndarray:
    """Water hit by an oar or a paddle-wheel bucket."""
    return peak_to(band(noise(secs), lo, hi) * envelope(secs, 0.015, decay), -1)


def shot(secs: float = 0.9) -> np.ndarray:
    """A hunting rifle far off: a muffled crack and a low thump, then the echo."""
    t = np.arange(int(secs * SR)) / SR
    own = np.random.default_rng(1898)          # its own noise: the other sounds stay the same
    n1, n2 = (own.standard_normal(len(t)).astype(np.float32) for _ in range(2))
    crack = band(n1, 300, 3500) * envelope(secs, 0.002, 0.035)
    thump = np.sin(2 * np.pi * 70 * t) * np.exp(-t / 0.09)
    echo = band(n2, 200, 1500) * envelope(secs, 0.12, 0.25) * 0.25
    return peak_to(crack + 0.8 * thump + echo, -3)


def plop(secs: float = 0.7) -> np.ndarray:
    """A lure (or a fish) landing in the water: a low bloop and a little spray."""
    t = np.arange(int(secs * SR)) / SR
    own = np.random.default_rng(1899)
    bloop = np.sin(2 * np.pi * (180 + 260 * np.exp(-t / 0.05)) * t) * np.exp(-t / 0.09)
    spray = band(own.standard_normal(len(t)).astype(np.float32), 1500, 7000) * envelope(secs, 0.004, 0.08)
    return peak_to(bloop + 0.35 * spray, -4)


def reel(secs: float = 1.2) -> np.ndarray:
    """A fishing reel's ratchet, clicking evenly (a loop)."""
    out = silence(secs)
    own = np.random.default_rng(1900)
    click = band(own.standard_normal(int(0.012 * SR)).astype(np.float32), 2000, 8000) \
        * envelope(0.012, 0.0005, 0.003)
    for i in range(int(secs / 0.05)):
        put(out, peak_to(click, -10 + own.uniform(-2, 0)), i * 0.05)
    return out


def thunk(secs: float = 0.35) -> np.ndarray:
    """A split log laid on a woodpile: a hollow wooden knock."""
    t = np.arange(int(secs * SR)) / SR
    own = np.random.default_rng(1901)
    knock = (np.sin(2 * np.pi * 190 * t) + 0.6 * np.sin(2 * np.pi * 410 * t)
             + 0.3 * np.sin(2 * np.pi * 870 * t)) * np.exp(-t / 0.045)
    tap = band(own.standard_normal(len(t)).astype(np.float32), 800, 5000) * envelope(secs, 0.001, 0.012)
    return peak_to(knock + 0.5 * tap, -4)


def hiss(secs: float = 1.6) -> np.ndarray:
    """Steam let out of the engine as the train stops."""
    return peak_to(band(noise(secs), 2500, 9000) * envelope(secs, 0.06, 0.45), -1)


# ---- building --------------------------------------------------------------------------
def save(name: str, x: np.ndarray) -> None:
    x = np.clip(x, -1, 1)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "x.wav"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((x * 32767).astype("<i2").tobytes())
        OUT.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-fflags", "+bitexact",
                        "-flags:a", "+bitexact", "-map_metadata",
                        "-1", "-c:a", "libvorbis", "-q:a", "4", str(OUT / f"{name}.ogg")],
                       check=True)
    print(f"{name}.ogg  {len(x) / SR:.1f}s")


def steps(files: list[np.ndarray], secs: float, every: float, gain_db: float,
          jitter: float = 0.03) -> np.ndarray:
    out = silence(secs)
    for i in range(int(round(secs / every))):
        s = peak_to(files[i % len(files)], gain_db + rng.uniform(-2, 1))
        put(out, s, i * every + rng.uniform(-jitter, jitter) + jitter)
    return out


def make_music(src: Path, table: dict = MUSIC, out: Path = MUSIC_OUT) -> None:
    """Cut, level and fade each tune in `table` (name -> (file in src/music, start, end))."""
    out.mkdir(parents=True, exist_ok=True)
    for name, (file, a, b) in table.items():
        secs = b - a
        fade_in = 0.3 if a == 0 else 2.0
        chain = (f"loudnorm=I=-21:TP=-3:LRA=9,afade=t=in:d={fade_in},"
                 f"afade=t=out:st={secs - 5:.2f}:d=5,apad=pad_dur=1.5")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(a), "-to", str(b),
                        "-i", str(src / "music" / file), "-af", chain, "-ac", "1",
                        "-ar", "32000", "-map_metadata", "-1", "-fflags", "+bitexact",
                        "-flags:a", "+bitexact", "-c:a", "libvorbis",
                        "-q:a", "0", str(out / f"{name}.ogg")], check=True)
        print(f"{out.parent.name}/music/{name}.ogg  {secs + 1.5:.0f}s")


def main(src: Path) -> None:
    make_music(src)
    k, c = src / "kenney", src / "commons"
    rpg = k / "rpg-audio" / "Audio"
    impact = k / "impact-sounds" / "Audio"
    ui = k / "interface-sounds" / "Audio"

    # -- leaving and arriving
    whistle = load(c / "Parovoz_sound.ogg")
    engine = load(c / "Steam_engine.ogg")
    toot = fade(cut(whistle, 0.05, 0.42), 0.02, 0.08)
    out = silence(3.9)
    put(out, peak_to(toot, -2), 0.0)
    put(out, peak_to(toot, -2), 0.55)
    put(out, rms_to(fade(cut(engine, 20, 22.6), 0.4, 1.2), -22), 1.3)
    save("train_leave", out)

    out = silence(4.6)
    put(out, peak_to(fade(cut(whistle, 0.05, 2.9), 0.03, 0.5), -2), 0.0)
    put(out, hiss() * db(-10), 2.7)
    save("train_arrive", out)

    horn = load(c / "Cruise_ship_Albatros_ship_horn.ogg")
    save("ship_leave", peak_to(fade(cut(horn, 5.35, 9.6), 0.12, 1.4), -6))
    save("ship_arrive", peak_to(fade(cut(horn, 13.0, 16.6), 0.12, 1.4), -6))

    hoot = peak_to(fade(cut(load(c / "Blümlisalp_Horn.ogg"), 0.0, 1.35), 0.02, 0.3), -2)
    out = silence(2.9)
    put(out, hoot, 0.0)
    put(out, hoot, 1.45)
    save("riverboat_leave", out)
    save("riverboat_arrive", np.concatenate([hoot, silence(0.2)]))

    # -- small sounds
    save("coins", peak_to(load(rpg / "handleCoins.ogg"), -3))
    save("page", peak_to(load(rpg / "bookFlip2.ogg"), -4))
    save("popup", peak_to(load(ui / "maximize_009.ogg"), -8))
    save("shot", shot())
    save("splash", plop())
    save("reel", reel())
    save("thunk", thunk())

    # -- loops while travelling
    river = load(c / "Shallow_small_river_with_stony_riverbed.ogg")
    straps = [load(rpg / "beltHandle1.ogg"), load(rpg / "beltHandle2.ogg")]

    grass = [load(impact / f"footstep_grass_00{i}.ogg") for i in range(5)]
    out = steps(grass, 4.4, 0.55, -6)
    put(out, peak_to(straps[0], -20), 0.3)
    put(out, peak_to(straps[1], -22), 2.5)
    save("walk", out)

    gravel = [load(rpg / f"footstep0{i}.ogg") for i in range(10)]
    out = steps(gravel, 4.8, 0.8, -5)
    put(out, peak_to(straps[1], -16), 0.5)
    put(out, peak_to(straps[0], -17), 2.9)
    save("climb", out)

    snow = [load(impact / f"footstep_snow_00{i}.ogg") for i in range(5)]
    wind = load(c / "Howling_wind.ogg")
    out = rms_to(loopify(band(cut(wind, 36, 47), 80, 5000), 9.6, 1.0), -30)
    out += steps(snow, 9.6, 0.6, -7)
    save("walk_snow", out)

    water = loopify(cut(river, 1.0, 9.0), 6.0, 0.8)
    out = rms_to(water, -32)
    creak = load(rpg / "creak1.ogg")
    for i in range(3):                       # an oar stroke every 2 seconds
        put(out, peak_to(creak, -20), i * 2.0)
        put(out, splash(0.6, 300, 2500, 0.16) * db(-9), i * 2.0 + 0.3)
    save("rowing", out)

    beat = best_loop_length(cut(engine, 20, 34), 5.5, 6.2)
    save("train", rms_to(loopify(cut(engine, 20, 20 + beat + 0.4), beat, 0.25), -20))

    thrum = band(slower(cut(engine, 20, 36), 0.5), 30, 700)
    beat2 = best_loop_length(thrum, 7.0, 8.5)
    out = rms_to(loopify(thrum, beat2, 0.4), -26)
    put(out, rms_to(band(loopify(cut(river, 1.0, 11.0), beat2, 1.0), 60, 1500), -28), 0)
    save("steamer", out)

    out = rms_to(loopify(thrum, beat2, 0.4), -30)
    out += rms_to(loopify(cut(river, 2.0, 12.0), beat2, 1.0), -31)
    paddles = int(round(beat2 / 0.6))
    for i in range(paddles):                 # the stern wheel's buckets hitting the water
        put(out, splash(0.45, 250, 2200, 0.10) * db(-13 + rng.uniform(-2, 1)),
            i * beat2 / paddles)
    save("riverboat", out)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
