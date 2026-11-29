"""The window, the main loop, pop-up messages and the Esc menu."""
from __future__ import annotations

import random
from pathlib import Path

import pygame

from .. import engine, state
from ..engine import Message
from . import screens
from dobrowney.core import widgets as w

W, H = screens.W, screens.H


class Popup:
    def __init__(self, title: str, body: str, buttons: list[tuple[str, callable]]):
        self.title, self.body = title, body
        self.buttons: list[w.Button] = []
        f = w.font(20)
        lines = w.wrap(body, f, 560)
        h = 120 + len(lines) * (f.get_linesize()) + 56 * len(buttons)
        self.rect = pygame.Rect(W // 2 - 320, max(20, H // 2 - h // 2), 640, h)
        y = self.rect.bottom - 56 * len(buttons) - 8
        for i, (label, fn) in enumerate(buttons):
            self.buttons.append(w.Button((self.rect.x + 40, y + i * 56, 560, 46), label, fn,
                                         size=19, key=f"popup:{i}"))

    def draw(self, surf):
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((40, 30, 20, 110))
        surf.blit(shade, (0, 0))
        w.panel(surf, self.rect, (250, 242, 220))
        w.text(surf, self.title, (self.rect.centerx, self.rect.y + 22), 28, w.ACCENT,
               bold=True, center=True)
        w.text(surf, self.body, (self.rect.x + 40, self.rect.y + 76), 20, width=560, line_gap=6)


class App:
    def __init__(self, fullscreen: bool = False, save_path: Path | None = None,
                 seed: int | None = None, day_ms: int = 250):
        pygame.init()
        w._fonts.clear()        # fonts from an earlier pygame.init() are invalid
        pygame.display.set_caption("Klondike Bound")
        flags = pygame.SCALED | (pygame.FULLSCREEN if fullscreen else 0)
        self.surf = pygame.display.set_mode((W, H), flags)
        pygame.key.start_text_input()
        self.save_path = save_path
        self.rng = random.Random(seed)
        self.day_ms = day_ms
        self.game: state.Game | None = None
        self.popups: list[Popup] = []
        self.running = True
        self.screen: screens.Screen = screens.TitleScreen(self)
        self.screen.layout()
        self.clock = pygame.time.Clock()

    # -- screens and messages
    def set_screen(self, s: screens.Screen) -> None:
        self.screen = s
        s.layout()

    def popup(self, title: str, body: str, buttons=None) -> None:
        self.popups.append(Popup(title, body, buttons or [("OK", self.close_popup)]))

    def close_popup(self) -> None:
        if self.popups:
            self.popups.pop(0)
        self.check_over()

    def show(self, msgs: list[Message]) -> None:
        for m in msgs:
            if m.choices:
                self.popups.append(Popup(m.title, m.text, [
                    (label, lambda k=key: self.choose(k)) for key, label in m.choices]))
            else:
                self.popup(m.title, m.text)

    def choose(self, key: str) -> None:
        self.popups.pop(0)
        try:
            msgs = engine.choose(self.game, key, self.rng)
        except engine.Refused as err:
            msgs = [Message("Not now", str(err))]
        self.after_turn(msgs)

    def after_turn(self, msgs: list[Message]) -> None:
        self.save()
        # a decision always comes last, after the news that led to it
        self.show([m for m in msgs if not m.choices] + [m for m in msgs if m.choices])
        self.screen.layout()
        self.check_over()

    def check_over(self) -> None:
        if self.game and self.game.over and not self.popups \
                and not isinstance(self.screen, (screens.EndScreen, screens.DiaryScreen)):
            self.set_screen(screens.EndScreen(self))

    # -- saving
    def save(self) -> None:
        if self.game:
            state.save(self.game, self.save_path)

    def saved_game(self) -> state.Game | None:
        g = state.load(self.save_path)
        return g if g and not g.over else None

    def continue_game(self) -> None:
        self.game = self.saved_game()
        if self.game:
            self.set_screen(screens.JourneyScreen(self))
            if self.game.pending:
                self.popup("Welcome back", "You have a decision to make.")
                self.resume_pending()

    def resume_pending(self) -> None:
        """Re-ask a decision that was waiting when the game was saved."""
        g = self.game
        choices = {"rapids": [("pilot", "Hire a pilot"), ("portage", "Carry everything around"),
                              ("run", "Run the rapids ourselves")],
                   "mounties": [("back", "Go back down and buy more food"),
                                ("home", "Give up and go home")],
                   "frozen": [("camp", "Build a cabin")],
                   "dawson": engine.dawson_choices(g),
                   "kitten": [("yes", "Buy a kitten ($5)"), ("no", "No, thank you")]}
        if g.pending == "rapids" and g.place != "miles_canyon":
            choices["rapids"] = choices["rapids"][1:]
        self.show([Message("Decide", "What will you do?", choices.get(g.pending, []))])

    def export_diary(self) -> Path:
        return screens.write_diary(self.game)

    # -- menu
    def menu(self) -> None:
        if self.popups:
            return
        buttons = [("Back to the game", self.close_popup)]
        if self.game and not self.game.over:
            buttons.append(("Save and go to the start screen", self.to_title))
        buttons.append(("Save and quit", self.quit))
        self.popups.append(Popup("Menu", "Your journey is saved automatically.", buttons))

    def to_title(self) -> None:
        self.save()
        self.popups.clear()
        self.set_screen(screens.TitleScreen(self))

    def quit(self) -> None:
        self.save()
        self.running = False

    # -- loop
    def handle(self, e: pygame.event.Event) -> None:
        if e.type == pygame.QUIT:
            self.quit()
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            if self.popups and self.popups[0].title == "Menu":
                self.close_popup()
            else:
                self.menu()
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif self.popups:
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for b in list(self.popups[0].buttons):
                    if b.click(e.pos):
                        break
            elif e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE) \
                    and len(self.popups[0].buttons) == 1:
                self.popups[0].buttons[0].on_click()
        elif not self.screen.event(e) and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in list(self.screen.buttons):
                if b.click(e.pos):
                    break

    def frame(self, events=None) -> None:
        for e in (pygame.event.get() if events is None else events):
            self.handle(e)
            if not self.running:
                return
        self.screen.update()
        self.draw()

    def draw(self) -> None:
        self.screen.draw(self.surf)
        mouse = pygame.mouse.get_pos()
        for b in self.screen.buttons:
            b.draw(self.surf, mouse if not self.popups else (-1, -1))
        if self.popups:
            p = self.popups[0]
            p.draw(self.surf)
            for b in p.buttons:
                b.draw(self.surf, mouse)

    def run(self) -> None:
        while self.running:
            self.frame()
            pygame.display.flip()
            self.clock.tick(30)
        pygame.quit()
