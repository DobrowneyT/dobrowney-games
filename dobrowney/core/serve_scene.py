"""The busy hour, drawn and played (core/serving.py has the rules): any game can use it.

Customers stand at the counter with a bubble showing what they want, and a bar showing
how long they'll wait. Click the right thing on the shelf below (or press 1 to 4) and it
goes to whoever has waited longest for it.

Five looks (THEMES): a bakery, a laundry, a general store, a roadhouse and a newspaper.

    scene = ServeScene("bakery", Counter(goods_of("bakery"), rng), audio, on_done)
    scene.step(dt); scene.draw(surf); scene.buttons; scene.click(pos); scene.key(e)
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable

import pygame

from . import widgets as w
from .serving import Counter, sales_factor, verdict

W, H = 1280, 720
LIGHT = (250, 242, 220)
SPOT_X = [250, 510, 770, 1030]
COUNTER_Y = 420
SHELF = pygame.Rect(140, 540, 1000, 120)


@dataclass(frozen=True)
class Theme:
    title: str
    goods: tuple[tuple[str, str], ...]      # (key, label)
    wall: tuple[int, int, int]


THEMES = {
    "bakery": Theme("The bakery", (("bread", "Bread"), ("pie", "Pie"), ("doughnut", "Doughnuts"),
                                   ("buns", "Buns")), (196, 150, 106)),
    "laundry": Theme("The laundry", (("shirt", "Shirts"), ("socks", "Socks"),
                                     ("trousers", "Trousers"), ("blanket", "Blankets")),
                     (150, 170, 176)),
    "store": Theme("The general store", (("beans", "Beans"), ("flour", "Flour"),
                                         ("candles", "Candles"), ("pick", "A pick")),
                   (170, 132, 90)),
    "roadhouse": Theme("The roadhouse", (("stew", "Stew"), ("coffee", "Coffee"),
                                         ("pancakes", "Pancakes"), ("bed", "A bed")),
                       (160, 110, 80)),
    "newspaper": Theme("The newspaper office", (("paper", "Today's paper"), ("extra", "An extra"),
                                                ("map", "A creek map"), ("letter", "Letter paper")),
                       (176, 166, 140)),
}


def goods_of(theme: str) -> list[str]:
    return [k for k, _ in THEMES[theme].goods]


# ---- the goods, drawn in code ----------------------------------------------------------------
BROWN, DARK = (176, 112, 52), (96, 60, 30)


def draw_good(surf: pygame.Surface, key: str, r: pygame.Rect) -> None:
    """Draw a good to fit in rect r (about square)."""
    cx, cy, s = r.centerx, r.centery, min(r.w, r.h)
    u = s / 10
    if key == "bread":                      # a tall loaf with a rounded top
        pygame.draw.rect(surf, BROWN, (cx - 4 * u, cy - 1 * u, 8 * u, 4 * u), border_radius=int(u))
        pygame.draw.ellipse(surf, (196, 130, 64), (cx - 4.4 * u, cy - 4 * u, 8.8 * u, 6 * u))
        for k in (-2, 0, 2):
            pygame.draw.line(surf, DARK, (cx + k * u - 0.6 * u, cy - 2.6 * u), (cx + k * u + 0.6 * u, cy - 0.6 * u), 2)
        pygame.draw.ellipse(surf, DARK, (cx - 4.4 * u, cy - 4 * u, 8.8 * u, 6 * u), 2)
    elif key == "pie":                      # a round pie in a tin, from above
        pygame.draw.circle(surf, (150, 150, 160), (cx, cy), int(4.4 * u))
        pygame.draw.circle(surf, (214, 160, 84), (cx, cy), int(3.8 * u))
        for k in (-2, 0, 2):
            half = math.sqrt(max(0.0, 3.6 ** 2 - k * k)) * u
            pygame.draw.line(surf, (160, 96, 40), (cx + k * u, cy - half), (cx + k * u, cy + half), 2)
            pygame.draw.line(surf, (160, 96, 40), (cx - half, cy + k * u), (cx + half, cy + k * u), 2)
        pygame.draw.circle(surf, (90, 90, 100), (cx, cy), int(4.4 * u), 2)
    elif key == "doughnut":
        pygame.draw.circle(surf, (196, 132, 64), (cx, cy), int(3.6 * u))
        pygame.draw.circle(surf, (236, 200, 210), (cx, cy - int(0.3 * u)), int(3.0 * u))
        pygame.draw.circle(surf, LIGHT, (cx, cy), int(1.2 * u))
        pygame.draw.circle(surf, DARK, (cx, cy), int(3.6 * u), 2)
    elif key == "buns":
        for dx in (-2.2, 2.2, 0):
            dy = -1.2 if dx == 0 else 1.0
            pygame.draw.circle(surf, (204, 150, 80), (cx + dx * u, cy + dy * u), int(2.2 * u))
            pygame.draw.circle(surf, DARK, (cx + dx * u, cy + dy * u), int(2.2 * u), 2)
    elif key == "shirt":
        pts = [(-1.5, -4), (-4, -3), (-4.5, -0.5), (-2.8, 0), (-2.8, 4), (2.8, 4), (2.8, 0),
               (4.5, -0.5), (4, -3), (1.5, -4), (0, -2.8)]
        poly = [(cx + x * u, cy + y * u) for x, y in pts]
        pygame.draw.polygon(surf, (236, 236, 230), poly)
        pygame.draw.polygon(surf, (90, 90, 100), poly, 2)
    elif key == "socks":
        for dx, col in ((-1.6, (150, 60, 50)), (1.6, (60, 80, 140))):
            leg = pygame.Rect(cx + (dx - 1) * u, cy - 4 * u, 2 * u, 6 * u)
            foot = pygame.Rect(cx + (dx - 1) * u, cy + 1 * u, 3.4 * u, 2.4 * u)
            pygame.draw.rect(surf, col, leg)
            pygame.draw.rect(surf, col, foot, border_radius=int(u))
            pygame.draw.rect(surf, LIGHT, (leg.x, leg.y, leg.w, u))
    elif key == "trousers":
        pts = [(-3, -4), (3, -4), (3.4, 4), (0.8, 4), (0, -1), (-0.8, 4), (-3.4, 4)]
        poly = [(cx + x * u, cy + y * u) for x, y in pts]
        pygame.draw.polygon(surf, (70, 80, 110), poly)
        pygame.draw.polygon(surf, (30, 34, 50), poly, 2)
    elif key == "blanket":
        body = pygame.Rect(cx - 4.5 * u, cy - 3 * u, 9 * u, 6 * u)
        pygame.draw.rect(surf, (200, 60, 50), body, border_radius=int(u))
        for k, col in ((-1.6, (240, 220, 120)), (0, (40, 110, 70)), (1.6, (40, 70, 140))):
            pygame.draw.rect(surf, col, (body.x, cy + k * u - 0.4 * u, body.w, 0.8 * u))
        pygame.draw.rect(surf, (90, 30, 20), body, 2, border_radius=int(u))
    elif key == "beans":
        can = pygame.Rect(cx - 3.2 * u, cy - 3.6 * u, 6.4 * u, 7.2 * u)
        pygame.draw.rect(surf, (170, 176, 184), can, border_radius=int(u))
        pygame.draw.rect(surf, (190, 60, 50), (can.x, cy - 1.6 * u, can.w, 3.2 * u))
        img = w.font(max(8, int(1.4 * u)), bold=True).render("BEANS", True, LIGHT)
        surf.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2))
        pygame.draw.rect(surf, (80, 84, 90), can, 2, border_radius=int(u))
    elif key == "flour":
        sack = pygame.Rect(cx - 3.4 * u, cy - 4 * u, 6.8 * u, 8 * u)
        pygame.draw.rect(surf, (236, 226, 200), sack, border_radius=int(2 * u))
        pygame.draw.line(surf, (120, 100, 70), (sack.x + u, sack.y + 1.4 * u),
                         (sack.right - u, sack.y + 1.4 * u), 2)
        img = w.font(max(9, int(1.7 * u)), bold=True).render("FLOUR", True, (120, 80, 40))
        surf.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2 + u))
        pygame.draw.rect(surf, (120, 100, 70), sack, 2, border_radius=int(2 * u))
    elif key == "candles":
        for dx in (-2.2, 0, 2.2):
            stick = pygame.Rect(cx + dx * u - 0.7 * u, cy - 2 * u, 1.4 * u, 6 * u)
            pygame.draw.rect(surf, (246, 240, 210), stick)
            pygame.draw.rect(surf, (150, 140, 110), stick, 1)
            pygame.draw.ellipse(surf, (250, 190, 60), (stick.centerx - 0.6 * u, stick.y - 2 * u, 1.2 * u, 1.8 * u))
    elif key == "pick":
        pygame.draw.line(surf, (130, 90, 50), (cx - 3 * u, cy + 4 * u), (cx + 2 * u, cy - 3 * u), max(3, int(0.8 * u)))
        pygame.draw.arc(surf, (110, 110, 120), (cx - 3 * u, cy - 6 * u, 10 * u, 8 * u), 2.0, 3.6, max(3, int(0.9 * u)))
    elif key == "stew":
        pygame.draw.ellipse(surf, (240, 236, 226), (cx - 4.5 * u, cy - 1.5 * u, 9 * u, 4.5 * u))
        pygame.draw.ellipse(surf, (150, 80, 40), (cx - 3.6 * u, cy - 1 * u, 7.2 * u, 2.6 * u))
        for dx in (-1.6, 0.2, 1.8):
            pygame.draw.circle(surf, (230, 150, 60), (cx + dx * u, cy + 0.2 * u), int(0.6 * u))
        for k in (-1, 1):
            pygame.draw.arc(surf, (200, 200, 200), (cx + k * 1.5 * u - u, cy - 5 * u, 2 * u, 3 * u), 0, math.pi, 2)
    elif key == "coffee":
        mug = pygame.Rect(cx - 2.6 * u, cy - 2.4 * u, 5.2 * u, 5.6 * u)
        pygame.draw.rect(surf, (90, 110, 150), mug, border_radius=int(0.6 * u))
        pygame.draw.circle(surf, (90, 110, 150), (mug.right + int(0.6 * u), cy + int(0.4 * u)), int(1.4 * u), max(2, int(0.6 * u)))
        pygame.draw.ellipse(surf, (80, 50, 30), (mug.x + 2, mug.y + 1, mug.w - 4, 1.4 * u))
        for k in (-1, 1):
            pygame.draw.arc(surf, (210, 210, 210), (cx + k * u - u, cy - 6 * u, 2 * u, 3 * u), 0, math.pi, 2)
    elif key == "pancakes":
        for k in range(3):
            pygame.draw.ellipse(surf, (220, 170, 90), (cx - 4 * u, cy + (1 - k * 1.3) * u, 8 * u, 2.4 * u))
            pygame.draw.ellipse(surf, (150, 100, 50), (cx - 4 * u, cy + (1 - k * 1.3) * u, 8 * u, 2.4 * u), 1)
        pygame.draw.rect(surf, (250, 230, 120), (cx - 0.8 * u, cy - 2.4 * u, 1.6 * u, 1.2 * u))
    elif key == "bed":
        frame = pygame.Rect(cx - 4.6 * u, cy - 1 * u, 9.2 * u, 3.4 * u)
        pygame.draw.rect(surf, (140, 96, 60), frame)
        pygame.draw.rect(surf, (170, 60, 60), (frame.x + 2 * u, frame.y - 1 * u, frame.w - 2 * u, 2.2 * u))
        pygame.draw.rect(surf, (240, 240, 232), (frame.x + 0.3 * u, frame.y - 1.2 * u, 2 * u, 1.6 * u), border_radius=3)
        pygame.draw.rect(surf, (110, 70, 40), (frame.x, frame.y - 3 * u, 0.8 * u, 6.4 * u))
    else:                                   # newspapers: paper, extra, map, letter
        sheet = pygame.Rect(cx - 3.6 * u, cy - 4.2 * u, 7.2 * u, 8.4 * u)
        pygame.draw.rect(surf, (244, 240, 226), sheet)
        pygame.draw.rect(surf, (110, 100, 80), sheet, 2)
        if key == "map":
            pygame.draw.lines(surf, (80, 120, 160), False, [(sheet.x + u, sheet.bottom - 2 * u),
                              (cx - u, cy), (cx + u, cy - u), (sheet.right - u, sheet.y + 2 * u)], 2)
            for k in range(4):
                pygame.draw.rect(surf, (200, 150, 40), (sheet.x + (1.4 + k * 1.4) * u, sheet.bottom - (2.6 + k * 1.5) * u, 0.9 * u, 0.9 * u))
        elif key == "letter":
            for k in range(5):
                y = sheet.y + (1.5 + k * 1.4) * u
                pygame.draw.line(surf, (150, 170, 200), (sheet.x + u, y), (sheet.right - u, y), 1)
        else:
            head = (190, 40, 40) if key == "extra" else (40, 40, 40)
            pygame.draw.rect(surf, head, (sheet.x + 0.6 * u, sheet.y + 0.6 * u, sheet.w - 1.2 * u, 1.6 * u))
            if key == "extra":
                img = w.font(max(9, int(1.4 * u)), bold=True).render("EXTRA!", True, LIGHT)
                surf.blit(img, (cx - img.get_width() // 2, sheet.y + 0.6 * u))
            for k in range(4):
                y = sheet.y + (3.2 + k * 1.2) * u
                pygame.draw.line(surf, (120, 120, 120), (sheet.x + u, y), (sheet.right - u, y), 2)


# ---- the scene -----------------------------------------------------------------------------
COATS = [(80, 60, 50), (60, 80, 110), (120, 50, 40), (70, 90, 60), (110, 100, 80), (50, 50, 60)]
HATS = [(60, 44, 34), (40, 40, 40), (120, 100, 70), (90, 30, 30)]
SKIN = [(236, 200, 170), (200, 150, 110), (150, 100, 70), (226, 184, 150)]


class ServeScene:
    def __init__(self, theme: str, counter: Counter, audio, on_done: Callable[[float], None],
                 done_label: str = "Back to the shop", sound: str | None = None):
        self.theme = THEMES[theme]
        self.counter = counter
        self.audio = audio
        self.on_done = on_done
        self.sound = sound
        self.t = 0.0
        self.flash: list[list] = []                 # [x, y, text, colour, seconds left]
        n = len(self.theme.goods)
        gap = 20
        bw = (SHELF.w - gap * (n - 1)) // n
        self.shelf = [w.Button((SHELF.x + i * (bw + gap), SHELF.y, bw, SHELF.h), "",
                               lambda k=k: self.serve(k), key=f"serve:{k}")
                      for i, (k, _) in enumerate(self.theme.goods)]
        self.done_button = w.Button((W // 2 - 150, 330, 300, 54), done_label, self.finish,
                                    size=22, key="serve:done")
        self.back = self.make_back()

    @property
    def buttons(self) -> list[w.Button]:
        return [self.done_button] if self.counter.done else []

    def finish(self) -> None:
        self.on_done(self.counter.score())

    def serve(self, good: str) -> None:
        who = self.counter.serve(good)
        if who:
            self.flash.append([SPOT_X[who.spot], 200, "Thank you!", (120, 230, 120), 1.0])
            if self.audio and self.sound:
                self.audio.play(self.sound, 0.6)
        else:
            self.flash.append([W // 2, 500, "Nobody wants that!", (255, 180, 120), 1.0])

    def click(self, pos) -> bool:
        """True: the scene used the click (False on a button: the app clicks it)."""
        if any(b.rect.collidepoint(pos) for b in self.buttons):
            return False
        if not self.counter.done:
            for b in self.shelf:
                if b.rect.collidepoint(pos):
                    b.on_click()
        return True

    def key(self, e: pygame.event.Event) -> None:
        if e.type == pygame.KEYDOWN and not self.counter.done:
            n = e.key - pygame.K_1
            if 0 <= n < len(self.shelf):
                self.shelf[n].on_click()

    def step(self, dt: float) -> None:
        self.t += dt
        self.counter.step(dt)
        for kind, c in self.counter.events:
            if kind == "left":
                self.flash.append([SPOT_X[c.spot], 200, "Too slow!", (255, 150, 120), 1.0])
        self.counter.events.clear()
        for f in self.flash:
            f[1] -= 30 * dt
            f[4] -= dt
        self.flash = [f for f in self.flash if f[4] > 0]

    # ---- drawing ------------------------------------------------------------------------------
    def make_back(self) -> pygame.Surface:
        s = pygame.Surface((W, H))
        wall = self.theme.wall
        for y in range(H):
            k = 1 - 0.25 * y / H
            s.fill(tuple(int(c * k) for c in wall), (0, y, W, 1))
        for x in range(0, W, 48):                               # boards on the wall
            pygame.draw.line(s, tuple(int(c * 0.82) for c in wall), (x, 0), (x, COUNTER_Y), 1)
        rng = random.Random(len(self.theme.title))
        for x in (40, W - 150):                                 # shelves on the wall
            for k in range(3):
                y = 90 + k * 80
                pygame.draw.rect(s, (110, 76, 46), (x, y + 40, 110, 8))
                for i in range(4):
                    col = rng.choice([(200, 160, 90), (170, 70, 60), (90, 110, 150), (230, 220, 190)])
                    pygame.draw.rect(s, col, (x + 6 + i * 26, y + 14, 20, 26), border_radius=3)
        pygame.draw.rect(s, (120, 84, 50), (0, COUNTER_Y, W, 50))           # the counter
        pygame.draw.rect(s, (150, 108, 66), (0, COUNTER_Y, W, 10))
        pygame.draw.rect(s, (84, 58, 36), (0, COUNTER_Y + 50, W, H - COUNTER_Y - 50))
        return s

    def draw_customer(self, surf, c) -> None:
        x = SPOT_X[c.spot]
        coat = COATS[c.look % len(COATS)]
        hat = HATS[(c.look // 7) % len(HATS)]
        skin = SKIN[(c.look // 3) % len(SKIN)]
        bonnet = c.look % 3 == 0
        pygame.draw.rect(surf, coat, (x - 46, 330, 92, COUNTER_Y - 330), border_radius=20)
        if bonnet:                                          # long hair under a bonnet
            hair = (70, 46, 30) if c.look % 2 else (150, 110, 60)
            pygame.draw.rect(surf, hair, (x - 34, 290, 68, 50), border_radius=14)
        pygame.draw.circle(surf, skin, (x, 300), 32)
        if bonnet:
            colour = [(210, 90, 90), (90, 130, 190), (230, 210, 150)][(c.look // 5) % 3]
            pygame.draw.ellipse(surf, colour, (x - 40, 258, 80, 40))
            pygame.draw.rect(surf, colour, (x - 40, 276, 12, 34), border_radius=5)
            pygame.draw.rect(surf, colour, (x + 28, 276, 12, 34), border_radius=5)
        else:
            pygame.draw.ellipse(surf, hat, (x - 46, 266, 92, 16))
            pygame.draw.rect(surf, hat, (x - 28, 238, 56, 34), border_radius=6)
        for dx in (-11, 11):
            pygame.draw.circle(surf, (40, 30, 20), (x + dx, 300), 4)
        bubble = pygame.Rect(x - 62, 96, 124, 110)
        pygame.draw.rect(surf, LIGHT, bubble, border_radius=16)
        pygame.draw.polygon(surf, LIGHT, [(x - 14, bubble.bottom - 2), (x + 10, bubble.bottom - 2), (x, 236)])
        pygame.draw.rect(surf, (90, 70, 50), bubble, 2, border_radius=16)
        draw_good(surf, c.want, bubble.inflate(-30, -30))
        left = c.left
        bar = pygame.Rect(x - 50, 70, 100, 12)
        pygame.draw.rect(surf, (60, 50, 40), bar)
        colour = (110, 190, 90) if left > 0.5 else (230, 180, 60) if left > 0.25 else (220, 80, 60)
        pygame.draw.rect(surf, colour, (bar.x, bar.y, int(bar.w * left), bar.h))
        pygame.draw.rect(surf, (30, 26, 22), bar, 2)

    def draw(self, surf: pygame.Surface) -> None:
        surf.blit(self.back, (0, 0))
        k = self.counter
        for c in k.customers:
            self.draw_customer(surf, c)
        mouse = pygame.mouse.get_pos()
        labels = dict(self.theme.goods)
        for i, b in enumerate(self.shelf):
            b.draw(surf, mouse if not k.done else (-1, -1))
            draw_good(surf, b.key.split(":")[1], pygame.Rect(b.rect.x + 10, b.rect.y + 6, b.rect.w - 20, 78))
            w.text(surf, f"{i + 1}. {labels[b.key.split(':')[1]]}", (b.rect.centerx, b.rect.bottom - 28),
                   17, w.INK, bold=True, center=True)
        w.text(surf, f"{self.theme.title}: the busy hour", (W // 2, 8), 24, LIGHT, bold=True,
               center=True)
        w.text(surf, f"Time left: {k.time_left:.0f} s    Served: {k.served}    Gave up: {k.lost}",
               (W // 2, 40), 19, LIGHT, center=True)
        for x, y, text, colour, _ in self.flash:
            w.text(surf, text, (int(x), int(y)), 22, colour, bold=True, center=True)
        if k.done:
            panel = pygame.Rect(W // 2 - 330, 150, 660, 170)
            w.panel(surf, panel, LIGHT)
            more = round((sales_factor(k.score()) - 1) * 100)
            sales = (f"This week you sell {more}% more than usual." if more > 0 else
                     "This week's sales are as usual." if more == 0 else
                     f"This week you sell {-more}% less than usual.")
            w.text(surf, verdict(k.score()), (W // 2, panel.y + 20), 21, w.ACCENT, bold=True,
                   center=True)
            w.text(surf, f"You served {k.served} customers; {k.lost} gave up.", (W // 2, panel.y + 66),
                   20, center=True)
            w.text(surf, sales, (W // 2, panel.y + 104), 20, center=True)
        else:
            w.text(surf, "Click what each customer wants (or press 1 to 4). Hurry before "
                   "they give up!", (W // 2, H - 44), 18, LIGHT, center=True)
