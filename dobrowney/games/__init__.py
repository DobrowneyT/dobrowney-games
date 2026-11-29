"""Every Dobrowney game. To add one: a package under dobrowney/games/ with a
main(window: bool) function, an entry here, assets/<id>/icon.png, tests/<id>/,
and its id in kidgames.game's games= line.
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass


@dataclass(frozen=True)
class GameInfo:
    id: str             # also the kidgames short name and the save folder name
    title: str
    tagline: str
    ages: str
    subjects: str


GAMES: list[GameInfo] = [
    GameInfo("klondike", "Klondike Bound", "Winnipeg to the gold fields, 1897", "8+",
             "history, geography, reading, money"),
]


def get(game_id: str) -> GameInfo:
    for g in GAMES:
        if g.id == game_id:
            return g
    raise KeyError(game_id)


def run(game_id: str, window: bool = False) -> None:
    get(game_id)
    importlib.import_module(f"dobrowney.games.{game_id}").main(window=window)
