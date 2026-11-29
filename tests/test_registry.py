import importlib
import subprocess
import sys

import pytest

from dobrowney import __main__ as entry
from dobrowney import games
from dobrowney.core import assets


def test_every_game_has_a_package_an_icon_and_tests():
    for g in games.GAMES:
        assert callable(importlib.import_module(f"dobrowney.games.{g.id}").main), g.id
        assert assets.asset(g.id, "icon.png").is_file(), g.id
        assert (assets.ROOT / "tests" / g.id).is_dir(), g.id
    assert assets.asset("launchpad", "icon.png").is_file()


def test_kidgames_file_lists_every_game():
    lines = dict(l.split("=", 1) for l in (assets.ROOT / "kidgames.game").read_text().splitlines()
                 if "=" in l and not l.startswith("#"))
    assert lines["games"].split() == ["launchpad"] + [g.id for g in games.GAMES]
    assert lines["run"] == "python3 -m dobrowney"
    assert lines["title.launchpad"] == "Dobrowney Games"
    for g in games.GAMES:
        assert lines[f"title.{g.id}"] == g.title


def test_ids_are_kidgames_names():
    import re
    for g in games.GAMES:
        assert re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", g.id)


def test_list(capsys):
    entry.main(["--list"])
    assert "klondike\tKlondike Bound" in capsys.readouterr().out


def test_unknown_game_is_an_error():
    with pytest.raises(SystemExit):
        entry.main(["nope"])


def test_runs_as_a_module():
    out = subprocess.run([sys.executable, "-m", "dobrowney", "--list"], cwd=assets.ROOT,
                         capture_output=True, text=True, check=True).stdout
    assert out.startswith("klondike")
