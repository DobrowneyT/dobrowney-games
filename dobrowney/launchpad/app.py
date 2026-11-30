"""The launch pad: a card for every game; click one to play it.

Each game runs as its own process, so a crash in one game never takes the launch pad
down, and kidnet's play-time tracking (which recognises kidgames' per-game launcher
scripts) counts the time against the right game. When kidgames installed the games,
DOBROWNEY_PLAY_DIR points at its game folders and the launch pad uses their `play`
scripts; otherwise it runs `python3 -m dobrowney GAME`.

Installed by kidgames, it also offers new versions (see updates.py): Yes asks kidgames
to update, and the launch pad then restarts itself through its own play script.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Callable

import pygame

from dobrowney import games
from dobrowney.core import assets, audio, settings_screen
from dobrowney.core import widgets as w

from . import updates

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
                 runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
                 updater: updates.Updater | None = None,
                 restart: Callable[[], None] | None = None):
        self.window = window
        self.runner = runner
        self.running = True
        self.message = ""
        if updater is None and os.environ.get("DOBROWNEY_PLAY_DIR"):
            updater = updates.Updater()         # only on the laptop, installed by kidgames
        self.updater = updater
        self.restart = restart or self.restart_self
        if self.updater:
            self.updater.start()
        pygame.init()
        w._fonts.clear()
        settings_screen.apply_saved()
        self.audio = audio.Audio("launchpad")
        self.panel: settings_screen.SettingsPanel | None = None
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
        self.buttons = [w.Button((W - 220, H - 76, 180, 50), "Quit", self.quit, size=22, key="quit"),
                        w.Button((W - 420, H - 76, 180, 50), "Settings", self.open_settings,
                                 size=22, key="settings")]

    def open_settings(self) -> None:
        self.panel = settings_screen.SettingsPanel(self.audio, self.close_settings,
                                                   screen=(W, H))

    def close_settings(self) -> None:
        self.panel = None

    BANNER = pygame.Rect(40, H - 150, W - 80, 60)

    def banner_buttons(self) -> list[w.Button]:
        if not self.updater or self.updater.phase != updates.OFFER:
            return []
        r = self.BANNER
        return [w.Button((r.right - 330, r.y + 8, 150, 44), "Yes", self.updater.accept,
                         size=20, key="update:yes"),
                w.Button((r.right - 170, r.y + 8, 150, 44), "Not now", self.updater.decline,
                         size=20, key="update:no")]

    @property
    def updating(self) -> bool:
        return bool(self.updater) and self.updater.phase in (updates.UPDATING, updates.UPDATED)

    def tick(self) -> None:
        """Once a frame: look for kidgames' answer; restart once the update is in."""
        if self.updater:
            self.updater.poll()
            if self.updater.phase == updates.UPDATED:
                self.restart()

    def restart_self(self) -> None:
        cmd = game_command("launchpad", self.window)
        pygame.display.quit()
        try:
            os.execv(cmd[0], cmd)
        except OSError:
            self.updater.phase = updates.IDLE       # couldn't: carry on as we are
            self.open_window()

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
        if e.type == pygame.QUIT:
            self.quit()
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            if self.panel:
                self.close_settings()
            else:
                self.quit()
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
            settings_screen.toggle_fullscreen()
        elif self.audio.handle_key(e):
            pass
        elif self.panel:
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for b in list(self.panel.buttons):
                    if b.click(e.pos):
                        return
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in self.banner_buttons() + self.buttons:
                if b.click(e.pos):
                    return
            if self.updating:
                return                          # no games while the files are changing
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
            y = r.y + 22 + w.text(s, g.title, (r.x + 132, r.y + 22), 26, bold=True,
                                  width=r.w - 150) + 6
            y = max(r.y + 126, y + w.text(s, g.tagline, (r.x + 132, y), 17, w.MUTED,
                                          width=r.w - 150) + 8)
            w.text(s, f"Ages {g.ages}", (r.x + 20, y), 16, w.ACCENT, bold=True)
            w.text(s, g.subjects, (r.x + 20, y + 26), 16, width=r.w - 40)
            if self.updating:
                w.text(s, "Please wait", (r.right - 140, r.bottom - 34), 16, w.MUTED, bold=True)
            else:
                w.text(s, "Click to play", (r.right - 140, r.bottom - 34), 16, w.GOOD, bold=True)
        for b in self.buttons:
            b.draw(s, mouse)
        note = self.updater.banner() if self.updater else ""
        if note:
            w.panel(s, self.BANNER, (255, 248, 230))
            if self.updating:
                note += "  Please wait, the games will be back in a moment."
            w.text(s, note, (self.BANNER.x + 20, self.BANNER.y + 17), 22, w.INK, bold=True)
            for b in self.banner_buttons():
                b.draw(s, mouse)
        if self.message:
            w.text(s, self.message, (40, H - 64), 18, w.BAD, width=W - 460)
        w.text(s, "Esc: quit   F11: full screen   M: sound on/off", (40, H - 30), 14, w.MUTED)
        if self.panel:
            self.panel.draw(s)
            for b in self.panel.buttons:
                b.draw(s, mouse)

    def run(self) -> None:
        clock = pygame.time.Clock()
        while self.running:
            for e in pygame.event.get():
                self.handle(e)
            self.tick()
            if self.running:
                self.draw()
                pygame.display.flip()
                clock.tick(30)
        pygame.quit()


def main(window: bool = False) -> None:
    Launchpad(window=window).run()
