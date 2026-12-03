"""`dobrowney --self-test FILE`: a quick check that a build works (#40). The release
build runs it on every downloaded executable before publishing it.

It imports every game, finds their pictures and sounds (inside the bundle, for a
downloaded copy), loads a picture, a sound and the font without a screen or speakers,
then starts a copy of itself the way the launch pad starts a game. It writes "ok" (or
what went wrong) to FILE, since a Windows program without a console can't print.
"""
from __future__ import annotations

import importlib
import os
import subprocess
import sys
import traceback
from pathlib import Path


def child_command(out: Path) -> list[str]:
    from . import version
    me = [sys.executable] if version.frozen() else [sys.executable, "-m", "dobrowney"]
    return me + ["--self-test", str(out), "--no-child"]


def checks(child: bool) -> list[str]:
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    from . import games, version
    from .core import assets, widgets
    done = []
    for g in games.GAMES:
        importlib.import_module(f"dobrowney.games.{g.id}")
        icon = assets.asset(g.id, "icon.png")
        assert icon.is_file(), f"no {icon}"
        done.append(g.id)
    importlib.import_module("dobrowney.launchpad.app")
    pygame.init()
    pygame.display.set_mode((64, 64))
    pygame.image.load(str(assets.asset("launchpad", "icon.png")))
    music = assets.asset("launchpad", "music", "title.ogg")
    pygame.mixer.init()
    pygame.mixer.Sound(str(music))
    widgets.font(20).render("Dobrowney Games", True, (0, 0, 0))
    pygame.quit()
    done += ["pictures", "sound", "font", f"version {version.TAG or 'dev'}"]
    if child:
        out = Path(str(OUT) + ".child")
        subprocess.run(child_command(out), timeout=120, check=False)
        got = out.read_text(encoding="utf-8") if out.is_file() else "nothing"
        assert got.startswith("ok"), f"the copy started like a game said: {got}"
        done.append("starts games")
    return done


OUT = Path("self-test.txt")


def main(out: str, child: bool = True) -> int:
    global OUT
    OUT = Path(out)
    try:
        report, code = "ok: " + ", ".join(checks(child)), 0
    except BaseException:
        report, code = "FAILED\n" + traceback.format_exc(), 1
    OUT.write_text(report + "\n", encoding="utf-8")
    return code
