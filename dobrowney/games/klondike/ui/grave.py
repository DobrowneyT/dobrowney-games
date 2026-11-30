"""The graveside: when a traveller dies, a quiet hillside with a stone carrying their name.
The player may write a few words for the stone. Drawn in code (our own picture); the
scene is drawn once and kept, the words are drawn as they are typed.
"""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

import pygame

from .. import engine
from ..engine import Message
from dobrowney.core import widgets as w

if TYPE_CHECKING:
    from .app import App

STONE = (178, 176, 168)
STONE_DARK = (128, 124, 116)
CARVED = (70, 66, 60)


def _scene(size: tuple[int, int]) -> pygame.Surface:
    """Evening light, mountains, pines and a grassy hill (the stone is added later)."""
    sw, sh = size
    s = pygame.Surface(size)
    for y in range(sh):                                     # warm evening sky
        t = y / sh
        s.fill((int(236 + 14 * t), int(206 + 30 * t), int(170 + 40 * t)), (0, y, sw, 1))
    pygame.draw.circle(s, (250, 226, 170), (int(sw * 0.78), int(sh * 0.42)), 34)
    far = [(0, 170), (90, 100), (170, 150), (260, 80), (360, 140), (450, 90), (560, 150),
           (640, 110), (sw, 140), (sw, sh), (0, sh)]
    pygame.draw.polygon(s, (196, 184, 172), far)
    for px, py in far[1:-3]:
        if py < 120:
            pygame.draw.polygon(s, (244, 240, 232), [(px, py), (px - 22, py + 26), (px + 22, py + 26)])
    pygame.draw.polygon(s, (150, 160, 120), [(0, 210), (200, 180), (420, 200), (sw, 175),
                                            (sw, sh), (0, sh)])
    for x, h in ((30, 120), (75, 90), (110, 140), (sw - 40, 130), (sw - 90, 100),
                 (sw - 130, 150), (sw - 175, 80)):                         # pines
        base = 235
        pygame.draw.rect(s, (90, 70, 50), (x - 3, base - 12, 6, 14))
        for k in range(3):
            top = base - h + k * h // 4
            half = 14 + k * 9
            pygame.draw.polygon(s, (60 + k * 8, 92 + k * 6, 66),
                                [(x, top), (x - half, top + h // 2), (x + half, top + h // 2)])
    pygame.draw.ellipse(s, (122, 146, 92), (-80, 228, sw + 160, 160))     # the hill
    for i in range(26):                                     # small wild flowers
        fx = (i * 97) % (sw - 40) + 20
        fy = 262 + (i * 37) % 26
        pygame.draw.circle(s, ((230, 200, 80), (240, 240, 235), (200, 140, 200))[i % 3],
                           (fx, fy), 3)
    return s


class GravePopup:
    title = "In memory"
    SIZE = (760, 610)
    SCENE = (680, 290)

    def __init__(self, app: "App", msg: Message, screen: tuple[int, int] = (1280, 720)):
        self.app = app
        self.msg = msg
        self.grave = app.game.graves[msg.grave]
        self.screen = screen
        self.rect = pygame.Rect(0, 0, *self.SIZE)
        self.rect.center = (screen[0] // 2, screen[1] // 2)
        self.scene = _scene(self.SCENE)
        self.field = w.TextField((0, 0, self.SCENE[0], 40), limit=engine.EPITAPH_LIMIT, size=19)
        self.buttons: list[w.Button] = []
        self.layout()

    def layout(self) -> None:
        x = self.rect.x + 40
        y = self.rect.y + 58 + self.SCENE[1] + 10
        y += w.text_height(self.msg.text, 17, self.SCENE[0]) + 10
        self.label_y = y
        self.field.rect.topleft = (x, y + w.font(15).get_linesize() + 2)
        by = self.field.rect.bottom + 14
        self.buttons = [w.Button((self.rect.centerx - 230, by, 460, 46),
                                 f"Goodbye, {self.grave.name}", self.goodbye, size=20,
                                 key="grave:goodbye")]

    def goodbye(self) -> None:
        engine.carve(self.app.game, self.msg.grave, self.field.value)
        self.app.save()
        self.app.close_popup()

    def typing(self) -> bool:
        return self.field.focus

    def event(self, e: pygame.event.Event) -> bool:
        """Typing goes to the words; Enter says goodbye."""
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.field.event(e)
            return False                    # buttons still get the click
        if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.goodbye()
            return True
        if self.field.focus and e.type in (pygame.KEYDOWN, pygame.TEXTINPUT):
            self.field.event(e)
            return True                     # (a space is a space, not "OK")
        return False

    def draw(self, surf: pygame.Surface) -> None:
        self.layout()                       # text size may have changed
        shade = pygame.Surface(self.screen, pygame.SRCALPHA)
        shade.fill((40, 30, 20, 120))
        surf.blit(shade, (0, 0))
        w.panel(surf, self.rect, (250, 242, 220))
        w.text(surf, f"In memory of {self.grave.name}", (self.rect.centerx, self.rect.y + 14),
               28, w.INK, bold=True, center=True)
        sx, sy = self.rect.x + 40, self.rect.y + 58
        surf.blit(self.scene, (sx, sy))
        pygame.draw.rect(surf, w.EDGE, (sx, sy, *self.SCENE), 2)
        self.draw_stone(surf, sx + self.SCENE[0] // 2, sy + self.SCENE[1] - 18)
        w.text(surf, self.msg.text, (sx, sy + self.SCENE[1] + 10), 17, width=self.SCENE[0])
        w.text(surf, "Words for the stone, if you like (click the box to write):",
               (sx, self.label_y), 15, w.MUTED)
        self.field.draw(surf)

    def draw_stone(self, surf: pygame.Surface, cx: int, bottom: int) -> None:
        sw, sh = 180, 120                   # a straight body under a round top
        body = pygame.Rect(cx - sw // 2, bottom - sh, sw, sh)
        top = pygame.Rect(body.x, body.y - sw // 2, sw, sw)
        pygame.draw.ellipse(surf, STONE, top)
        pygame.draw.rect(surf, STONE, body)
        pygame.draw.arc(surf, STONE_DARK, top, 0, 3.1416, 3)
        pygame.draw.line(surf, STONE_DARK, (body.x, body.y), (body.x, bottom), 3)
        pygame.draw.line(surf, STONE_DARK, (body.right - 1, body.y), (body.right - 1, bottom), 3)
        pygame.draw.rect(surf, (104, 124, 78), (body.x - 26, bottom - 6, sw + 52, 16),
                         border_radius=8)                                  # the grassy mound
        # carved words
        name = self.grave.name
        size = 26
        while w.font(size, True).size(name)[0] > sw - 24 and size > 14:
            size -= 2
        y = body.y - 50
        y += w.text(surf, name, (cx, y), size, CARVED, bold=True, center=True)
        d = date.fromisoformat(self.grave.day)
        y += w.text(surf, f"{d:%B} {d.day}, {d.year}", (cx, y + 2), 15, CARVED, center=True) + 8
        words = self.field.value or self.grave.words
        if words:
            w.text(surf, words, (cx, y), 15, CARVED, center=True, width=sw - 28)
