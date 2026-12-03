"""The window, the main loop, pop-up messages and the Esc menu."""
from __future__ import annotations

import random
from pathlib import Path

import pygame

from .. import business, cutscenes, engine, goldfields, sounds, state, train, wages
from ..engine import Message
from . import pictures, screens
from .cutscene import CutsceneScreen
from .goldfields import GoldfieldsScreen
from .grave import GravePopup
from .wages import WagesScreen
from .business import BusinessScreen
from dobrowney.core import audio
from dobrowney.core import settings_screen
from dobrowney.core import widgets as w

W, H = screens.W, screens.H


class Popup:
    def __init__(self, title: str, body: str, buttons: list[tuple[str, callable]],
                 voice: str = "", portrait: str = ""):
        self.title, self.body = title, body
        self.voice = voice          # a clip of the quoted words, played while it's shown
        self.portrait = portrait    # the speaker's picture, beside the words
        self.text_w = 430 if portrait else 560
        self.buttons: list[w.Button] = []
        f = w.font(20)
        lines = w.wrap(body, f, self.text_w)
        h = 120 + max(len(lines) * f.get_linesize(), 150 if portrait else 0) + 56 * len(buttons)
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
        x = self.rect.x + 40
        if self.portrait:
            pictures.framed(surf, self.portrait, pygame.Rect(x, self.rect.y + 76, 112, 140))
            x += 130
        w.text(surf, self.body, (x, self.rect.y + 76), 20, width=self.text_w, line_gap=6)


class App:
    def __init__(self, fullscreen: bool = False, save_path: Path | None = None,
                 seed: int | None = None, day_ms: int = 250):
        audio.pre_init()
        pygame.init()
        w._fonts.clear()        # fonts from an earlier pygame.init() are invalid
        settings_screen.apply_saved()
        pygame.display.set_caption("Klondike Bound")
        flags = pygame.SCALED | (pygame.FULLSCREEN if fullscreen else 0)
        self.surf = pygame.display.set_mode((W, H), flags)
        pygame.key.start_text_input()
        self.audio = audio.Audio("klondike")
        self.save_path = save_path
        self.rng = random.Random(seed)
        self.day_ms = day_ms
        self.game: state.Game | None = None
        self.popups: list[Popup] = []
        self.map_whole = False          # the journey map: whole journey or a close-up
        self.prefer_map = False         # while travelling: the map instead of the scene
        self.fast_scenes = False        # tests: cut-scenes end at once
        self._voiced = None             # the pop-up whose words are being spoken
        self.running = True
        self.screen: screens.Screen = screens.TitleScreen(self)
        self.screen.layout()
        self.clock = pygame.time.Clock()

    # -- screens and messages
    def set_screen(self, s: screens.Screen) -> None:
        self.screen = s
        self.audio.loop(None)
        self.audio.hush()
        s.layout()

    def push(self, p: Popup, pop: bool = True) -> None:
        if pop and not self.popups:
            self.audio.play(sounds.POPUP, 0.7)
        self.popups.append(p)

    def popup(self, title: str, body: str, buttons=None, pop: bool = True) -> None:
        self.push(Popup(title, body, buttons or [("OK", self.close_popup)]), pop)

    def close_popup(self) -> None:
        if self.popups:
            self.popups.pop(0)
        self.check_over()

    def show(self, msgs: list[Message], pop: bool = True) -> None:
        for m in msgs:
            if m.grave is not None:
                self.push(GravePopup(self, m, screen=(W, H)), pop=False)
            elif m.choices:
                self.push(Popup(m.title, m.text, [
                    (label, lambda k=key: self.choose(k)) for key, label in m.choices],
                    voice=m.voice, portrait=m.portrait), pop)
            else:
                self.push(Popup(m.title, m.text, [("OK", self.close_popup)], voice=m.voice,
                                portrait=m.portrait), pop)

    def choose(self, key: str) -> None:
        self.popups.pop(0)
        if key == "steer" and self.game.pending == "rapids":     # the mini-game
            from .rapids import RapidsScreen
            self.set_screen(RapidsScreen(self))
            return
        before = sounds.before(self.game)
        try:
            msgs = engine.choose(self.game, key, self.rng)
        except engine.Refused as err:
            msgs = [Message("Not now", str(err))]
        self.after_turn(msgs, before)

    def play_sounds(self, before: sounds.Before) -> bool:
        """Play what goes with the move since `before`; True if anything played."""
        names = sounds.after(before, self.game)
        for name in names:
            self.audio.play(name)
        return bool(names)

    def after_turn(self, msgs: list[Message], before: sounds.Before | None = None) -> None:
        self.save()
        played = before is not None and self.play_sounds(before)
        # a decision always comes last, after the news that led to it
        msgs = [m for m in msgs if not m.choices] + [m for m in msgs if m.choices]
        scene = cutscenes.due(self.game) if self.game else None
        if scene:                                   # a cut-scene first, then the news
            self.game.scenes.append(scene.key)
            self.save()
            self.set_screen(CutsceneScreen(self, scene, lambda: self.after_scene(msgs)))
            return
        self.show(msgs, pop=not played)
        if goldfields.active(self.game) and isinstance(self.screen, screens.JourneyScreen):
            self.set_screen(GoldfieldsScreen(self))      # "Work a gold claim": to the creeks
        elif wages.active(self.game) and not isinstance(self.screen, WagesScreen):
            self.set_screen(WagesScreen(self))           # "Work for wages": the pay book
        elif business.active(self.game) and not isinstance(self.screen, BusinessScreen):
            self.set_screen(BusinessScreen(self))        # "Open a business": the shop
        self.screen.layout()
        self.check_over()

    def after_scene(self, msgs: list[Message]) -> None:
        self.set_screen(screens.JourneyScreen(self))
        self.show(msgs)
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
            self.set_screen(self.game_screen())
            if self.game.pending:
                self.popup("Welcome back", "You have a decision to make.")
                self.resume_pending()

    def game_screen(self) -> screens.Screen:
        """The screen for where the party is: the trail, the gold creeks or a job in town."""
        if goldfields.active(self.game):
            return GoldfieldsScreen(self)
        if wages.active(self.game):
            return WagesScreen(self)
        if business.active(self.game):
            return BusinessScreen(self)
        return screens.JourneyScreen(self)

    def resume_pending(self) -> None:
        """Re-ask a decision that was waiting when the game was saved."""
        g = self.game
        ev = train.again(g)
        if ev:
            self.show([Message(ev.title, ev.text, ev.choices, portrait=ev.portrait)])
            return
        choices = {"rapids": [("pilot", "Hire a pilot")] + engine.rapids_choices(),
                   "mounties": [("back", "Go back down and buy more food"),
                                ("home", "Give up and go home")],
                   "frozen": [("camp", "Build a cabin")],
                   "dawson": engine.dawson_choices(g),
                   "business": business.choices(g),
                   "kitten": [("yes", "Buy a kitten ($5)"), ("no", "No, thank you")],
                   "claim_offer": [("keep", "Keep the claim"),
                                   ("sell", f"Sell it for ${(g.mine or {}).get('offer', 0):,}")]}
        if g.pending == "rapids" and g.place != "miles_canyon":
            choices["rapids"] = choices["rapids"][1:]
        self.show([Message("Decide", "What will you do?", choices.get(g.pending, []))])

    def export_diary(self) -> Path:
        return screens.write_diary(self.game)

    # -- menu
    def menu(self) -> None:
        if self.popups:
            return
        buttons = [("Back to the game", self.close_popup), ("Settings", self.settings)]
        if self.game and not self.game.over:
            buttons.append(("Save and go to the start screen", self.to_title))
        buttons.append(("Save and quit", self.quit))
        self.push(Popup("Menu", "Your journey is saved automatically.", buttons))

    def settings(self) -> None:
        self.popups.pop(0)                      # the menu
        self.popups.insert(0, settings_screen.SettingsPanel(
            self.audio, self.close_popup, sample=sounds.COINS, screen=(W, H)))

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
        elif self.audio.handle_key(e, typing=self.typing()):
            pass
        elif self.popups and hasattr(self.popups[0], "event") and self.popups[0].event(e):
            pass
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            if self.popups and self.popups[0].title in ("Menu", "Settings"):
                self.close_popup()
            else:
                self.menu()
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
            settings_screen.toggle_fullscreen()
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

    def typing(self) -> bool:
        """A text box has the keyboard (on the screen or in the pop-up on top)."""
        if self.popups:
            return bool(getattr(self.popups[0], "typing", lambda: False)())
        return self.screen.typing()

    def frame(self, events=None) -> None:
        for e in (pygame.event.get() if events is None else events):
            self.handle(e)
            if not self.running:
                return
        self.screen.update()
        self.audio.music(self.screen.music())
        self.audio.update()
        self.draw()

    def sync_voice(self) -> None:
        """Speak the front pop-up's words when it appears; stop when it goes."""
        front = self.popups[0] if self.popups else None
        if front is self._voiced:
            return
        if self._voiced is not None:
            self.audio.hush()
        self._voiced = front if front is not None and getattr(front, "voice", "") else None
        if self._voiced:
            self.audio.say(front.voice)

    def draw(self) -> None:
        self.sync_voice()
        self.screen.draw(self.surf)
        mouse = pygame.mouse.get_pos()
        for b in self.screen.buttons:
            b.draw(self.surf, mouse if not self.popups else (-1, -1))
        if self.popups:
            p = self.popups[0]
            p.draw(self.surf)
            for b in p.buttons:
                b.draw(self.surf, mouse)
        if self.audio.muted:
            img = w.font(13).render("sound off (M)", True, w.MUTED)
            self.surf.blit(img, (W - img.get_width() - 8, 2))

    def run(self) -> None:
        while self.running:
            self.frame()
            pygame.display.flip()
            self.clock.tick(30)
        pygame.quit()
