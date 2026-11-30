"""Make assets/klondike/voices/*.ogg: people speaking their words (Piper text-to-speech).

Developer tool, not part of the game. Needs Piper (`pip install piper-tts`, in its own
virtual environment; it is GPL software used only to make the clips, never shipped),
ffmpeg, and the voice models listed in dobrowney/games/klondike/voices.py, downloaded
into one folder:

    python -m piper.download_voices en_GB-cori-high en_US-kristin-medium ...   (in VOICE_DIR)
    VOICE_DIR/python tools/make_klondike_voices.py VOICE_DIR

Only voices trained on public-domain or CC0 recordings are used (CREDITS.md lists them).
Clips that already exist are kept (Piper never says a line exactly the same way twice);
clips nothing uses any more are deleted. Delete a clip to make it again.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dobrowney.games.klondike import voices  # noqa: E402

OUT = ROOT / "assets" / "klondike" / "voices"


def synthesize(models: dict, voice_dir: Path, speaker: str, words: str, out: Path) -> None:
    from piper import PiperVoice, SynthesisConfig
    model, speed, semitones = voices.VOICES[speaker]
    if model not in models:
        models[model] = PiperVoice.load(str(voice_dir / f"{model}.onnx"))
    pv = models[model]
    rate = pv.config.sample_rate
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.wav"
        with wave.open(str(raw), "wb") as wav:
            pv.synthesize_wav(words, wav, syn_config=SynthesisConfig(length_scale=speed))
        shift = 2 ** (semitones / 12)
        chain = (f"asetrate={rate * shift:.0f},aresample={rate},atempo={1 / shift:.5f},"
                 "highpass=f=70,loudnorm=I=-18:TP=-2:LRA=7,"
                 "afade=t=in:d=0.02,apad=pad_dur=0.25")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-af", chain,
                        "-ac", "1", "-ar", "22050", "-map_metadata", "-1",
                        "-fflags", "+bitexact", "-flags:a", "+bitexact",
                        "-c:a", "libvorbis", "-q:a", "1", str(out)], check=True)


def main(voice_dir: Path) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = voices.all_clips()
    for old in OUT.glob("*.ogg"):
        if old.stem not in wanted:
            old.unlink()
            print(f"removed {old.name}")
    models: dict = {}
    for name, (speaker, words) in sorted(wanted.items()):
        path = OUT / f"{name}.ogg"
        if path.exists():
            continue
        synthesize(models, voice_dir, speaker, words, path)
        print(f"{path.name}  {path.stat().st_size // 1024} KB  ({speaker})")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
