"""Stacking firewood, drawn and played (core/woodpile.py has the rules): any game can use it.

Move the mouse along the rack to choose where the log goes and click to lay it (or the
left and right arrow keys, and Space). The shadow shows where it will land. Fill the rack
before the time runs out, without gaps.

    scene = StackScene(Stack(rng), audio, on_done, place="by the Yukon River")
    scene.step(dt, mouse); scene.draw(surf); scene.buttons; scene.click(pos); scene.key(e)
"""
from __future__ import annotations

import random
from typing import Callable

import pygame

from . import widgets as w
from .woodpile import Stack, pay_factor, verdict

W, H = 1280, 720
CELL_W, CELL_H = 72, 56
LIGHT = (250, 242, 220)
BARK = (112, 76, 46)
BARK_DARK = (78, 52, 32)
WOOD_END = (222, 184, 128)
RING = (184, 140, 86)


class StackScene:
    def __init__(self, stack: Stack, audio, on_done: Callable[[float], None], place: str = "",
                 done_label: str = "Back to work", sound: str | None = None):
        self.stack = stack
        self.audio = audio
        self.on_done = on_done
        self.place = place
        self.sound = sound
        self.rack = pygame.Rect(0, 0, stack.cols * CELL_W, stack.rows * CELL_H)
        self.rack.midbottom = (W // 2, 610)
        self.cursor = stack.cols // 2               # the column the player points at
        self.t = 0.0
        self.done_button = w.Button((W // 2 - 140, 214, 280, 50), done_label, self.finish,
                                    size=22, key="stack:done")
        self.stop_button = w.Button((W - 196, 16, 180, 40), "Stop here", self.stop, size=17,
                                    key="stack:stop")
        self.back = self.make_back()

    @property
    def buttons(self) -> list[w.Button]:
        return [self.done_button] if self.stack.done else [self.stop_button]

    def finish(self) -> None:
        self.on_done(self.stack.score())

    def stop(self) -> None:
        self.stack.time = self.stack.time_limit

    # ---- input ------------------------------------------------------------------------------
    def col_at(self, x: int) -> int:
        return max(0, min(self.stack.cols - 1, (x - self.rack.x) // CELL_W))

    def point(self, pos) -> None:
        self.cursor = self.col_at(pos[0])

    def click(self, pos) -> bool:
        """True: the scene used the click (False on a button: the app clicks it)."""
        if any(b.rect.collidepoint(pos) for b in self.buttons):
            return False
        if not self.stack.done:
            self.point(pos)
            self.lay()
        return True

    def lay(self) -> None:
        if self.stack.drop(self.stack.place_for(self.cursor)) and self.audio and self.sound:
            self.audio.play(self.sound, 0.8)

    def key(self, e: pygame.event.Event) -> None:
        if e.type != pygame.KEYDOWN or self.stack.done:
            return
        if e.key == pygame.K_LEFT:
            self.cursor = max(0, self.cursor - 1)
        elif e.key == pygame.K_RIGHT:
            self.cursor = min(self.stack.cols - 1, self.cursor + 1)
        elif e.key in (pygame.K_SPACE, pygame.K_DOWN, pygame.K_RETURN):
            self.lay()

    def step(self, dt: float, mouse=None) -> None:
        self.t += dt
        if mouse is not None and self.rack.x - CELL_W <= mouse[0] <= self.rack.right + CELL_W:
            self.point(mouse)
        self.stack.step(dt)

    # ---- drawing ------------------------------------------------------------------------------
    def make_back(self) -> pygame.Surface:
        s = pygame.Surface((W, H))
        for y in range(H):                                   # sky, then the river bank
            t = y / H
            if y < 330:
                s.fill((int(150 + 60 * t), int(186 + 40 * t), int(214 + 20 * t)), (0, y, W, 1))
            else:
                s.fill((int(98 + 40 * t), int(84 + 30 * t), int(60 + 14 * t)), (0, y, W, 1))
        rng = random.Random(7)
        for x in range(-20, W + 20, 26):                     # spruce trees on the far hill
            h = rng.randint(70, 130)
            base = 330 + rng.randint(-6, 6)
            g = rng.randint(60, 84)
            pygame.draw.polygon(s, (34, g, 46), [(x, base - h), (x - 18, base), (x + 18, base)])
        pygame.draw.rect(s, (120, 150, 168), (0, 322, W, 16))   # the Yukon, far off
        for _ in range(260):                                 # wood chips on the ground
            x, y = rng.randrange(W), rng.randrange(560, H)
            pygame.draw.ellipse(s, (196, 160, 110), (x, y, rng.randint(4, 10), rng.randint(2, 4)))
        r = self.rack                                        # the rack: posts and rails
        for x in (r.x - 18, r.right + 4):
            pygame.draw.rect(s, BARK_DARK, (x, r.y - 30, 14, r.h + 44))
        pygame.draw.rect(s, BARK_DARK, (r.x - 24, r.bottom, r.w + 48, 12))
        pygame.draw.rect(s, (72, 62, 48), r)                 # the shade inside the rack
        for c in range(1, self.stack.cols):                  # faint marks along the rails
            pygame.draw.line(s, (84, 72, 56), (r.x + c * CELL_W, r.y), (r.x + c * CELL_W, r.bottom))
        return s

    def cell(self, row: int, col: int) -> pygame.Rect:
        return pygame.Rect(self.rack.x + col * CELL_W, self.rack.bottom - (row + 1) * CELL_H,
                           CELL_W, CELL_H)

    def draw_log(self, surf, rect: pygame.Rect, ghost: bool = False) -> None:
        body = rect.inflate(-4, -8)
        if ghost:
            pygame.draw.rect(surf, (230, 220, 190), body, 2, border_radius=12)
            return
        pygame.draw.rect(surf, BARK, body, border_radius=12)
        for k in range(1, 4):                                # bark lines
            y = body.y + k * body.h // 4
            pygame.draw.line(surf, BARK_DARK, (body.x + 8, y), (body.right - 26, y), 2)
        end = pygame.Rect(0, 0, 28, body.h)
        end.midright = body.midright
        pygame.draw.ellipse(surf, WOOD_END, end)             # the cut end
        pygame.draw.ellipse(surf, RING, end.inflate(-12, -16), 2)
        pygame.draw.ellipse(surf, BARK_DARK, end, 2)

    def logs_rect(self, row: int, col: int, n: int) -> pygame.Rect:
        return self.cell(row, col).union(self.cell(row, col + n - 1))

    def draw(self, surf: pygame.Surface) -> None:
        surf.blit(self.back, (0, 0))
        s = self.stack
        for row, col, n in s.logs:
            self.draw_log(surf, self.logs_rect(row, col, n))
        w.text(surf, "Stacking firewood" + (f": {self.place}" if self.place else ""),
               (W // 2, 14), 26, LIGHT, bold=True, center=True)
        self.draw_meters(surf)
        if s.done:
            self.draw_result(surf)
            return
        col = s.place_for(self.cursor)
        row = s.landing(col)
        if row is not None:                                   # where it will land
            self.draw_log(surf, self.logs_rect(row, col, s.current), ghost=True)
        held = self.logs_rect(0, col, s.current)
        held.bottom = self.rack.y - 22
        self.draw_log(surf, held)
        nxt = pygame.Rect(40, 120, s.next * CELL_W * 0.6, CELL_H * 0.6)
        w.text(surf, "Next log:", (40, 92), 18, LIGHT, bold=True)
        self.draw_log(surf, nxt)
        w.text(surf, "Move the mouse along the rack and click to lay the log (or use the "
               "arrow keys and Space). Fill it up, with no gaps!", (W // 2, 664), 18, LIGHT,
               center=True)

    def draw_meters(self, surf) -> None:
        s = self.stack
        left = s.time_left
        w.text(surf, f"Time left: {left:.0f} s", (W // 2, 50), 20,
               (255, 210, 120) if left < 15 else LIGHT, center=True)
        for i, (label, v) in enumerate((("Full", s.fullness()), ("Neat", s.neatness()))):
            y = 220 + i * 70
            w.text(surf, f"{label}: {round(v * 100)}%", (W - 220, y), 20, LIGHT, bold=True)
            bar = pygame.Rect(W - 220, y + 28, 180, 16)
            pygame.draw.rect(surf, (60, 50, 40), bar)
            pygame.draw.rect(surf, (120, 190, 90), (bar.x, bar.y, int(bar.w * v), bar.h))
            pygame.draw.rect(surf, (30, 26, 22), bar, 2)

    def draw_result(self, surf) -> None:
        score = self.stack.score()
        panel = pygame.Rect(W // 2 - 320, 80, 640, 126)
        w.panel(surf, panel, LIGHT)
        more = round((pay_factor(score) - 1) * 100)
        pay = (f"The buyer pays {more}% more than usual." if more > 0 else
               "The buyer pays the usual price." if more == 0 else
               f"The buyer pays {-more}% less than usual.")
        w.text(surf, verdict(score), (W // 2, panel.y + 24), 21, w.ACCENT, bold=True, center=True)
        w.text(surf, pay, (W // 2, panel.y + 68), 20, center=True)
