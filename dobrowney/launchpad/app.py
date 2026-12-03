"""The launch pad: a card for every game; click one to play it.

Each game runs as its own process, so a crash in one game never takes the launch pad
down, and kidnet's play-time tracking (which recognises kidgames' per-game launcher
scripts) counts the time against the right game. When kidgames installed the games,
DOBROWNEY_PLAY_DIR points at its game folders and the launch pad uses their `play`
scripts; in a downloaded copy (#40) it runs its own executable with the game's id;
otherwise it runs `python3 -m dobrowney GAME`.

Installed by kidgames, it also offers new versions (see updates.py): Yes asks kidgames
to update, and the launch pad then restarts itself through its own play script. A
downloaded copy says when a newer one is on the downloads page (releases.py).
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable

import pygame

from dobrowney import games, version
from dobrowney.core import assets, audio, saves, settings_screen
from dobrowney.core import widgets as w

from . import releases, updates

W, H = 1280, 720


def card_size(n: int) -> tuple[int, int]:
    """Bigger cards when there are only a few games."""
    return {1: (560, 340), 2: (500, 310)}.get(n, (380, 250))


# what the launch pad remembers between visits: the games it has shown, the last one played
def state_path() -> Path:
    return saves.game_dir("launchpad") / "state.json"


def load_state() -> dict | None:
    try:
        d = json.loads(state_path().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def save_state(d: dict) -> None:
    try:
        state_path().parent.mkdir(parents=True, exist_ok=True)
        state_path().write_text(json.dumps(d), encoding="utf-8")
    except OSError:
        pass


def game_command(game_id: str, window: bool) -> list[str]:
    extra = ["--window"] if window else []
    play_dir = os.environ.get("DOBROWNEY_PLAY_DIR")
    if play_dir:
        script = Path(play_dir) / game_id / "play"
        if script.is_file() and os.access(script, os.X_OK):
            return [str(script)] + extra
    if version.frozen():                        # the downloaded executable starts the game
        return [sys.executable, game_id] + extra
    return [sys.executable, "-m", "dobrowney", game_id] + extra


class Launchpad:
    def __init__(self, window: bool = False,
                 runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
                 updater: updates.Updater | None = None,
                 restart: Callable[[], None] | None = None,
                 release: releases.Checker | None = None,
                 open_page: Callable[[str], object] = releases.open_page):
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
        elif release is None:
            release = releases.for_this_copy()   # a downloaded copy: any newer version?
        self.release = None if self.updater else release
        self.open_page = open_page
        pygame.init()
        w._fonts.clear()
        settings_screen.apply_saved()
        self.audio = audio.Audio("launchpad")
        self.audio.music("title")
        self.panel: settings_screen.SettingsPanel | None = None
        # "New!" on games added since the last visit (none on the very first visit)
        old = load_state()
        ids = [g.id for g in games.GAMES]
        self.new = set(ids) - set(old.get("seen", [])) if old else set()
        self.last: str | None = old.get("last") if old else None
        if self.last not in ids:
            self.last = None
        save_state({"seen": ids, "last": self.last})
        self._title: tuple | None = None
        self.open_window()
        self.icons = {g.id: self._icon(g.id) for g in games.GAMES}
        self.layout()
        if self.release:
            self.release.start()                # in the background, once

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
        cw, ch = card_size(len(games.GAMES))
        per_row = max(1, min(3, len(games.GAMES)))
        x0 = (W - per_row * cw - (per_row - 1) * 30) // 2
        for i, g in enumerate(games.GAMES):
            r = pygame.Rect(x0 + (i % per_row) * (cw + 30), 170 + (i // per_row) * (ch + 30),
                            cw, ch)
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
        r = self.BANNER
        if self.release and self.release.banner():
            return [w.Button((r.right - 400, r.y + 8, 220, 44), "Open the page", self.show_release,
                             size=20, key="release:open"),
                    w.Button((r.right - 170, r.y + 8, 150, 44), "Not now", self.release.hide,
                             size=20, key="release:no")]
        if not self.updater or self.updater.phase != updates.OFFER:
            return []
        return [w.Button((r.right - 330, r.y + 8, 150, 44), "Yes", self.updater.accept,
                         size=20, key="update:yes"),
                w.Button((r.right - 170, r.y + 8, 150, 44), "Not now", self.updater.decline,
                         size=20, key="update:no")]

    def show_release(self) -> None:
        try:
            self.open_page(self.release.link)
            if pygame.display.get_surface():
                pygame.display.iconify()        # out of the way, so the web browser shows
        except Exception:
            pass
        self.release.hide()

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
        self.audio.close()                  # the game gets the sound device
        pygame.display.quit()
        self.last = game_id
        save_state({"seen": [g.id for g in games.GAMES], "last": game_id})
        try:
            result = self.runner(cmd, cwd=str(assets.ROOT))
            ok = getattr(result, "returncode", 0) == 0
            self.message = "" if ok else f"{games.get(game_id).title} stopped because of a problem. Tell a grown-up!"
        except OSError as err:
            self.message = f"Couldn't start the game: {err}"
        finally:
            self.open_window()
            self.audio = audio.Audio("launchpad")
            self.audio.music("title")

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
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN and not self.panel \
                and not self.updating and games.GAMES:
            self.play(self.last or games.GAMES[0].id)      # Enter: the last game again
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
        self.draw_title(s)
        w.text(s, "Pick a game!", (W // 2, 116), 24, w.ACCENT, center=True)
        mouse = pygame.mouse.get_pos()
        for r, g in self.cards:
            w.panel(s, r, (255, 248, 230) if r.collidepoint(mouse) else w.PANEL)
            icon = self.icons.get(g.id)
            size = 128 if r.w >= 500 else 96
            if icon:
                s.blit(pygame.transform.smoothscale(icon, (size, size)), (r.x + 20, r.y + 20))
            tx = r.x + size + 40
            y = r.y + 22 + w.text(s, g.title, (tx, r.y + 22), 30 if size > 96 else 26,
                                  bold=True, width=r.right - tx - 18) + 6
            y = max(r.y + size + 30, y + w.text(s, g.tagline, (tx, y), 17, w.MUTED,
                                                width=r.right - tx - 18) + 8)
            w.text(s, f"Ages {g.ages}", (r.x + 20, y), 16, w.ACCENT, bold=True)
            w.text(s, g.subjects, (r.x + 20, y + 26), 16, width=r.w - 40)
            if g.id in self.new:
                badge = pygame.Rect(r.right - 86, r.y - 12, 78, 30)
                pygame.draw.rect(s, w.ACCENT, badge, border_radius=12)
                w.text(s, "New!", badge.move(0, 3).midtop, 18, (255, 248, 230), bold=True,
                       center=True)
            if g.id == self.last:
                w.text(s, "Played last time (Enter)", (r.x + 20, r.bottom - 34), 15, w.MUTED)
            if self.updating:
                w.text(s, "Please wait", (r.right - 140, r.bottom - 34), 16, w.MUTED, bold=True)
            else:
                w.text(s, "Click to play", (r.right - 140, r.bottom - 34), 16, w.GOOD, bold=True)
        for b in self.buttons:
            b.draw(s, mouse)
        note = self.updater.banner() if self.updater else ""
        news = self.release.banner() if self.release else ""
        if news:
            w.panel(s, self.BANNER, (255, 248, 230))
            w.text(s, news, (self.BANNER.x + 20, self.BANNER.y + 6), 20, w.INK, bold=True)
            w.text(s, self.release.link, (self.BANNER.x + 20, self.BANNER.y + 34), 15, w.MUTED)
            for b in self.banner_buttons():
                b.draw(s, mouse)
        elif note:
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

    def draw_title(self, s: pygame.Surface) -> None:
        """The title, its letters bobbing gently like a boat on the water."""
        key = (w.text_size(),)
        if not self._title or self._title[0] != key:
            f = w.font(56, bold=True)
            text = "DOBROWNEY GAMES"
            x = W // 2 - f.size(text)[0] // 2
            letters = []
            for i, ch in enumerate(text):
                letters.append((f.render(ch, True, w.INK), x + f.size(text[:i])[0]))
            self._title = (key, letters)
        t = pygame.time.get_ticks() / 1000
        for i, (img, x) in enumerate(self._title[1]):
            s.blit(img, (x, 40 + int(4 * math.sin(t * 2.2 - i * 0.45))))

    def run(self) -> None:
        clock = pygame.time.Clock()
        while self.running:
            for e in pygame.event.get():
                self.handle(e)
            self.tick()
            self.audio.update()
            if self.running:
                self.draw()
                pygame.display.flip()
                clock.tick(30)
        pygame.quit()


def main(window: bool = False) -> None:
    Launchpad(window=window).run()
