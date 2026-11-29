"""The launch pad: a card for every game; click one to play it.

Each game runs as its own process, so a crash in one game never takes the launch pad
down, and kidnet's play-time tracking (which recognises kidgames' per-game launcher
scripts) counts the time against the right game. When kidgames installed the games,
DOBROWNEY_PLAY_DIR points at its game folders and the launch pad uses their `play`
scripts; otherwise it runs `python3 -m dobrowney GAME`.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Callable

import pygame

from dobrowney import games
from dobrowney.core import assets
from dobrowney.core import widgets as w

W, H = 1280, 720
CARD_W, CARD_H = 380, 250


def game_command(game_id: str, window: bool) -> list[str]:
    extra = ["--window"] if window else []
    play_dir = os.environ.get("DOBROWNEY_PLAY_DIR")
    if play_dir:
        script = Path(play_dir) / game_id / "play"
        if script.is_file() and os.access(script, os.X_OK):
            return [str(script)] + extra
    return [sys.executable, "-m", "dobrowney", game_id] + extra


class Launchpad:
    def __init__(self, window: bool = False,
                 runner: Callable[..., subprocess.CompletedProcess] = subprocess.run):
        self.window = window
        self.runner = runner
        self.running = True
        self.message = ""
        pygame.init()
        w._fonts.clear()
        self.open_window()
        self.icons = {g.id: self._icon(g.id) for g in games.GAMES}
        self.layout()

    def open_window(self) -> None:
        pygame.display.init()
        pygame.display.set_caption("Dobrowney Games")
        flags = pygame.SCALED | (0 if self.window else pygame.FULLSCREEN)
        self.surf = pygame.display.set_mode((W, H), flags)

    def _icon(self, game_id: str) -> pygame.Surface | None:
        try:
            return pygame.image.load(str(assets.asset(game_id, "icon.png")))
        except (pygame.error, FileNotFoundError):
            return None

    def layout(self) -> None:
        self.cards: list[tuple[pygame.Rect, games.GameInfo]] = []
        per_row = max(1, min(3, len(games.GAMES)))
        x0 = (W - per_row * CARD_W - (per_row - 1) * 30) // 2
        for i, g in enumerate(games.GAMES):
            r = pygame.Rect(x0 + (i % per_row) * (CARD_W + 30), 170 + (i // per_row) * (CARD_H + 30),
                            CARD_W, CARD_H)
            self.cards.append((r, g))
        self.buttons = [w.Button((W - 220, H - 76, 180, 50), "Quit", self.quit, size=22, key="quit")]

    def play(self, game_id: str) -> None:
        cmd = game_command(game_id, self.window)
        pygame.display.quit()
        try:
            result = self.runner(cmd, cwd=str(assets.ROOT))
            ok = getattr(result, "returncode", 0) == 0
            self.message = "" if ok else f"{games.get(game_id).title} stopped because of a problem. Tell a grown-up!"
        except OSError as err:
            self.message = f"Couldn't start the game: {err}"
        finally:
            self.open_window()

    def quit(self) -> None:
        self.running = False

    def handle(self, e: pygame.event.Event) -> None:
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            self.quit()
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in self.buttons:
                if b.click(e.pos):
                    return
            for r, g in self.cards:
                if r.collidepoint(e.pos):
                    self.play(g.id)
                    return

    def draw(self) -> None:
        s = self.surf
        s.fill(w.PAPER_DARK)
        w.text(s, "DOBROWNEY GAMES", (W // 2, 44), 56, w.INK, bold=True, center=True)
        w.text(s, "Pick a game!", (W // 2, 116), 24, w.ACCENT, center=True)
        mouse = pygame.mouse.get_pos()
        for r, g in self.cards:
            w.panel(s, r, (255, 248, 230) if r.collidepoint(mouse) else w.PANEL)
            icon = self.icons.get(g.id)
            if icon:
                s.blit(pygame.transform.smoothscale(icon, (96, 96)), (r.x + 20, r.y + 20))
            w.text(s, g.title, (r.x + 132, r.y + 26), 26, bold=True, width=r.w - 150)
            w.text(s, g.tagline, (r.x + 132, r.y + 92), 17, w.MUTED, width=r.w - 150)
            w.text(s, f"Ages {g.ages}", (r.x + 20, r.y + 140), 16, w.ACCENT, bold=True)
            w.text(s, g.subjects, (r.x + 20, r.y + 166), 16, width=r.w - 40)
            w.text(s, "Click to play", (r.right - 140, r.bottom - 34), 16, w.GOOD, bold=True)
        for b in self.buttons:
            b.draw(s, mouse)
        if self.message:
            w.text(s, self.message, (40, H - 64), 18, w.BAD, width=W - 300)
        w.text(s, "Esc: quit   F11: full screen", (40, H - 30), 14, w.MUTED)

    def run(self) -> None:
        clock = pygame.time.Clock()
        while self.running:
            for e in pygame.event.get():
                self.handle(e)
            if self.running:
                self.draw()
                pygame.display.flip()
                clock.tick(30)
        pygame.quit()


def main(window: bool = False) -> None:
    Launchpad(window=window).run()
