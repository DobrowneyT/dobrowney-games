"""Running a business in Dawson (#37): set the price, buy stock, open for the week (serving
the busy hour yourself, core/serve_scene.py, or the quick way) or close to rest. The
account book shows each week's takings and costs.

The rules are in business.py.
"""
from __future__ import annotations

import random

import pygame

from .. import business as biz, engine, sounds
from ..dawson import dollars, food_day
from .screens import H, W, Screen
from .wages import LEFT, STREET_H, front_street
from dobrowney.core import widgets as w
from dobrowney.core.serve_scene import ServeScene, goods_of
from dobrowney.core.serving import Counter


def cap(s: str) -> str:
    return s[:1].upper() + s[1:]


class BusinessScreen(Screen):
    """The shop: the price, stock, and a week open or closed; the account book."""
    X = 800

    def __init__(self, app):
        super().__init__(app)
        self.street = front_street((LEFT.w, STREET_H), own=biz.kind(self.g).sign)

    def music(self):
        return sounds.music_for(self.g)

    # ---- actions
    def run(self, fn, *args):
        before = sounds.before(self.g)
        try:
            msgs = fn(*args)
        except engine.Refused as err:
            self.app.popup("Not now", str(err))
            return
        self.app.after_turn(msgs, before)

    def open_week(self, serve: float | None = None):
        self.run(engine.business_week, self.g, "open", self.app.rng, serve)

    def rest(self):
        self.run(engine.business_week, self.g, "rest", self.app.rng)

    def give_up(self):
        from .app import Popup
        self.app.push(Popup("Close the business?", "You'll sell your things for half what "
                            "they cost, pay the bank what you can, and work for wages for "
                            "the weeks that are left.",
                            [("Yes, close it", self.really_give_up),
                             ("No, keep it open", self.app.close_popup)]))

    def really_give_up(self):
        self.app.popups.pop(0)
        self.run(engine.business_give_up, self.g)

    def buy(self):
        self.run(engine.business_buy, self.g)

    def busy_hour(self):
        why = biz.can_open(self.g)
        if why:
            self.app.popup("Not now", why)
            return
        self.app.set_screen(ServeScreen(self.app))

    def price(self, steps: int):
        biz.nudge_price(self.g, steps)
        self.app.save()
        self.layout()

    def diary(self):
        from .screens import DiaryScreen
        self.app.set_screen(DiaryScreen(self.app, back=lambda: self.app.set_screen(
            BusinessScreen(self.app))))

    def layout(self):
        g, x, pw = self.g, self.X, W - self.X - 16
        if not g.shop:                                  # (closed: on to wages)
            self.buttons = []
            return
        k = biz.kind(g)
        bs = [w.Button((x, 286, 60, 40), "-", lambda: self.price(-1), size=24, key="price-"),
              w.Button((x + pw - 60, 286, 60, 40), "+", lambda: self.price(1), size=24,
                       key="price+")]
        y = 382
        if k.stock:
            why = biz.can_buy(g)
            bs.append(w.Button((x, y, pw, 44), f"Buy {biz.lot(g):,} lb of {k.stock} "
                               f"(${biz.lot_price(g):,.0f})", self.buy, enabled=not why,
                               hint=why, size=17, key="buy"))
        y += 56
        why = biz.can_open(g)
        bs.append(w.Button((x, y, pw, 48), "Open, and serve the busy hour yourself",
                           self.busy_hour, enabled=not why, hint=why, size=17, key="serve",
                           detail="good service brings more customers"))
        bs.append(w.Button((x, y + 54, pw, 48), "Open for the week (quick)", self.open_week,
                           enabled=not why, hint=why, size=17, key="open"))
        bs.append(w.Button((x, y + 108, pw, 48), "Close for a week and rest", self.rest,
                           size=17, key="rest", detail="no sales, but everyone gets stronger"))
        bs.append(w.Button((x, y + 166, pw, 36), "Close the business and work for wages",
                           self.give_up, size=15, key="give_up"))
        half = (pw - 10) // 2
        bs.append(w.Button((x, H - 60, half, 44), "Diary", self.diary, key="diary"))
        bs.append(w.Button((x + half + 10, H - 60, half, 44), "Menu", self.app.menu, key="menu"))
        self.buttons = bs

    # ---- drawing
    def draw(self, surf):
        surf.fill(w.PAPER)
        g, x, pw = self.g, self.X, W - self.X - 16
        s, k = g.shop, biz.kind(g)
        surf.blit(self.street, LEFT.topleft)
        self.draw_book(surf, pygame.Rect(LEFT.x, LEFT.y + STREET_H + 10, LEFT.w,
                                         LEFT.h - STREET_H - 10))
        week = min(s["week"], biz.SEASON_WEEKS)
        w.text(surf, f"Your {k.name.split(' ', 1)[1]}: week {week} of {biz.SEASON_WEEKS}",
               (x, 12), 22, w.ACCENT, bold=True)
        w.text(surf, f"{g.day:%A, %B} {g.day.day}, {g.day.year}", (x, 44), 17)
        w.text(surf, f"Money ${g.money:,.2f}", (x, 68), 18, w.GOOD, bold=True)
        weeks = g.supplies["food"] / max(1, food_day(g) * 7)
        lines = [f"Your own food: {g.supplies['food']:,} lb ({weeks:.0f} weeks)"]
        if k.stock:
            lines.append(f"{cap(k.stock)} in stock: {s['stock']:,.0f} lb (enough for "
                         f"{biz.in_stock(g):,} {k.units})")
        lines.append(f"You can make or serve about {biz.capacity(g):,} {k.units} a week.")
        y = 94
        for line in lines:
            w.text(surf, line, (x, y), 16, width=pw)
            y += w.text_height(line, 16, pw) + 2
        names = ", ".join(f"{p.name} {w.health_word(p.health)[0]}" for p in g.living)
        w.text(surf, names, (x, y + 2), 16, w.GOOD, width=pw)
        fair = biz.fair_price(g)
        w.text(surf, f"Most places charge ${fair:,.2f} a {k.unit}.", (x, 254), 17, bold=True,
               width=pw)
        w.text(surf, f"Your price: ${s['price']:,.2f}", (x + pw // 2, 288), 24, w.INK, bold=True,
               center=True)
        w.text(surf, f"({biz.price_words(g)})", (x + pw // 2, 334), 16, w.MUTED, center=True)

    def draw_book(self, surf, r: pygame.Rect):
        w.panel(surf, r, (246, 238, 214))
        g = self.g
        s, k = g.shop, biz.kind(g)
        w.text(surf, "Our account book", (r.centerx, r.y + 8), 22, w.INK, bold=True, center=True)
        cols = [(r.x + 20, "Week"), (r.x + 110, cap(k.units.split()[0]) + " sold"),
                (r.x + 300, "Takings"), (r.x + 440, "Costs"), (r.x + 580, "Kept")]
        y = r.y + 42
        for cx, head in cols:
            w.text(surf, head, (cx, y), 17, w.MUTED, bold=True)
        pygame.draw.line(surf, w.EDGE, (r.x + 14, y + 24), (r.right - 14, y + 24), 2)
        y += 30
        rows = [("", "Setting up", "", dollars(k.setup), dollars(-k.setup))] + biz.book_rows(g)
        for row in rows[-(biz.SEASON_WEEKS + 1):]:
            for (cx, _), cell in zip(cols, row):
                w.text(surf, cell, (cx, y), 16, w.BAD if cell.startswith("-$") else w.INK)
            y += 22
        y = r.bottom - 34
        pygame.draw.line(surf, w.EDGE, (r.x + 14, y - 6), (r.right - 14, y - 6), 2)
        kept = s["takings"] - s["costs"]
        for (cx, _), cell in zip(cols, ["", "So far", dollars(s["takings"]), dollars(s["costs"]),
                                        dollars(kept)]):
            w.text(surf, cell, (cx, y), 17, w.BAD if cell.startswith("-$") else w.INK, bold=True)


class ServeScreen(Screen):
    """The busy hour: serving customers yourself."""

    def __init__(self, app):
        super().__init__(app)
        theme = app.game.shop["kind"]
        self.scene = ServeScene(theme, Counter(goods_of(theme), random.Random(app.rng.random())),
                                app.audio, self.done, sound=sounds.COINS)
        self.ticks = pygame.time.get_ticks()
        self.buttons = self.scene.buttons

    def music(self):
        return sounds.music_for(self.g)

    def layout(self):
        self.buttons = self.scene.buttons

    def event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            return self.scene.click(e.pos)
        self.scene.key(e)
        return False

    def update(self):
        now = pygame.time.get_ticks()
        dt, self.ticks = min(0.1, (now - self.ticks) / 1000), now
        if self.app.popups:
            return
        self.scene.step(dt)
        self.buttons = self.scene.buttons

    def draw(self, surf):
        self.scene.draw(surf)

    def done(self, score: float):
        screen = BusinessScreen(self.app)
        self.app.set_screen(screen)
        screen.open_week(score)
