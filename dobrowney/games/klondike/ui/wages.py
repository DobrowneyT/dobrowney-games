"""Working for wages in Dawson (#36): pick a job each week; the pay book shows what came in
and what Dawson's bills took. Firewood can be stacked yourself (core/stack_scene.py).

The rules are in wages.py.
"""
from __future__ import annotations

import random

import pygame

from .. import engine, sounds, wages
from ..dawson import RENT_EACH, dollars, food_day
from .screens import H, W, Screen
from dobrowney.core import widgets as w
from dobrowney.core.stack_scene import StackScene
from dobrowney.core.woodpile import Stack

LEFT = pygame.Rect(16, 16, 768, H - 32)
STREET_H = 190
THUNK = sounds.THUNK


def front_street(size: tuple[int, int], own: str = "") -> pygame.Surface:
    """Dawson's Front Street in 1898, drawn once: wooden stores, the hill, the river.
    `own`: the sign of the party's own business, painted gold on the fourth building."""
    s = pygame.Surface(size)
    wd, ht = size
    for y in range(ht):
        t = y / ht
        s.fill((int(170 + 50 * t), int(196 + 30 * t), int(220 + 10 * t)), (0, y, wd, 1))
    pygame.draw.polygon(s, (120, 136, 112), [(0, 70), (160, 30), (330, 58), (520, 22),
                                             (wd, 64), (wd, ht), (0, ht)])   # the Midnight Dome
    pygame.draw.polygon(s, (226, 220, 200), [(470, 40), (520, 22), (560, 34), (520, 62)])  # the slide
    rng = random.Random(1898)
    x = 6
    signs = ["GENERAL STORE", "BAKERY", "HOTEL", "ASSAY OFFICE", "LAUNDRY", "OUTFITTERS",
             "POST OFFICE", "RESTAURANT"]
    signs = [t for t in signs if t != own]
    i = 0
    while x < wd - 40:
        bw, bh = rng.randint(70, 110), rng.randint(70, 110)
        colour = rng.choice([(150, 112, 76), (170, 132, 92), (132, 98, 66), (186, 160, 120)])
        top = ht - 34 - bh
        pygame.draw.rect(s, colour, (x, top, bw, bh))
        pygame.draw.rect(s, (90, 66, 44), (x, top, bw, bh), 2)
        ours = own and i == 3
        pygame.draw.rect(s, (250, 210, 110) if ours else (238, 228, 200),
                         (x + 6, top + 8, bw - 12, 16))                        # the sign
        sign = own if ours else signs[i % len(signs)]
        img = w.font(10, bold=True).render(sign, True, (70, 50, 36))
        if img.get_width() > bw - 16:                                       # too long: shorter
            img = w.font(10, bold=True).render(sign.split()[-1], True, (70, 50, 36))
        s.blit(img, (x + bw // 2 - img.get_width() // 2, top + 10))
        for k in range(2):                                                    # windows
            pygame.draw.rect(s, (70, 86, 96), (x + 10 + k * (bw - 34), top + 36, 14, 18))
        pygame.draw.rect(s, (70, 50, 36), (x + bw // 2 - 8, ht - 34 - 30, 16, 30))  # door
        x += bw + rng.randint(4, 14)
        i += 1
    pygame.draw.rect(s, (110, 86, 58), (0, ht - 34, wd, 8))                  # boardwalk
    pygame.draw.rect(s, (96, 80, 62), (0, ht - 26, wd, 26))                  # the mud
    for _ in range(40):
        pygame.draw.ellipse(s, (84, 70, 54), (rng.randrange(wd), ht - rng.randint(6, 24),
                                              rng.randint(10, 30), 5))
    w.text(s, "Dawson City, 1898", (wd // 2, 6), 18, (50, 40, 30), bold=True, center=True)
    pygame.draw.rect(s, w.EDGE, s.get_rect(), 2)
    return s


class WagesScreen(Screen):
    X = 800

    def __init__(self, app):
        super().__init__(app)
        self.street = front_street((LEFT.w, STREET_H))

    def music(self):
        return sounds.music_for(self.g)

    # ---- actions
    def work(self, job: str, stack: float | None = None):
        before = sounds.before(self.g)
        try:
            msgs = engine.wage_week(self.g, job, self.app.rng, stack)
        except engine.Refused as err:
            self.app.popup("Not now", str(err))
            return
        self.app.after_turn(msgs, before)

    def stack_wood(self):
        why = wages.can_do(self.g, "wood")
        if why:
            self.app.popup("Not now", why)
            return
        self.app.set_screen(StackScreen(self.app))

    def diary(self):
        from .screens import DiaryScreen
        self.app.set_screen(DiaryScreen(self.app, back=lambda: self.app.set_screen(
            WagesScreen(self.app))))

    def layout(self):
        g, x, pw = self.g, self.X, W - self.X - 16
        bs = []
        y = 236
        rows = [("shovel", "Shovel on a claim", None),
                ("wood_stack", "Cut firewood and stack it yourself", self.stack_wood),
                ("wood", "Cut firewood (quick)", None),
                ("freight", "Carry freight", None),
                ("cabins", "Build cabins", None),
                ("town", "A week in town", None),
                ("rest", "Rest", None)]
        for key, label, fn in rows:
            job = wages.JOBS["wood" if key == "wood_stack" else key]
            why = wages.can_do(g, job.key)
            bs.append(w.Button((x, y, pw, 48), label, fn or (lambda k=key: self.work(k)),
                               enabled=not why, hint=why, size=17, key=key, detail=job.about))
            y += 54
        half = (pw - 10) // 2
        bs.append(w.Button((x, H - 60, half, 44), "Diary", self.diary, key="diary"))
        bs.append(w.Button((x + half + 10, H - 60, half, 44), "Menu", self.app.menu, key="menu"))
        self.buttons = bs

    # ---- drawing
    def draw(self, surf):
        surf.fill(w.PAPER)
        g, x, pw = self.g, self.X, W - self.X - 16
        surf.blit(self.street, LEFT.topleft)
        self.draw_book(surf, pygame.Rect(LEFT.x, LEFT.y + STREET_H + 10, LEFT.w,
                                         LEFT.h - STREET_H - 10))
        week = min(g.work["week"], wages.SEASON_WEEKS)
        w.text(surf, f"Working for wages: week {week} of {wages.SEASON_WEEKS}", (x, 12), 22,
               w.ACCENT, bold=True)
        w.text(surf, f"{g.day:%A, %B} {g.day.day}, {g.day.year}", (x, 46), 18)
        weeks = g.supplies["food"] / max(1, food_day(g) * 7)
        w.text(surf, f"Money ${g.money:,.2f}", (x, 72), 18, w.GOOD, bold=True)
        w.text(surf, f"Your own food: {g.supplies['food']:,} lb ({weeks:.0f} weeks)", (x, 98), 17)
        w.text(surf, f"Food in Dawson: ${wages.price(g):.2f} a pound. Rent: "
               f"${RENT_EACH} a week each.", (x, 122), 16, w.MUTED, width=pw)
        names = ", ".join(f"{p.name} {w.health_word(p.health)[0]}" for p in g.living)
        w.text(surf, names, (x, 168), 16, w.GOOD, width=pw)
        w.text(surf, "Pick this week's job:", (x, 210), 17, bold=True)

    def draw_book(self, surf, r: pygame.Rect):
        w.panel(surf, r, (246, 238, 214))
        g = self.g
        w.text(surf, "Our pay book", (r.centerx, r.y + 8), 22, w.INK, bold=True, center=True)
        cols = [(r.x + 20, "Week"), (r.x + 90, "Job"), (r.x + 360, "Pay"), (r.x + 470, "Bill"),
                (r.x + 580, "Kept")]
        y = r.y + 42
        for cx, head in cols:
            w.text(surf, head, (cx, y), 17, w.MUTED, bold=True)
        pygame.draw.line(surf, w.EDGE, (r.x + 14, y + 24), (r.right - 14, y + 24), 2)
        y += 30
        book = g.work.get("book", [])
        for row in book[-wages.SEASON_WEEKS:]:
            kept = row["pay"] - row["bill"]
            cells = [str(row["week"]), wages.JOBS[row["job"]].name, dollars(row["pay"]),
                     dollars(row["bill"]), dollars(kept)]
            for (cx, _), cell in zip(cols, cells):
                colour = w.BAD if cell.startswith("-$") else w.INK
                w.text(surf, cell, (cx, y), 16, colour)
            y += 22
        if not book:
            w.text(surf, "Nothing yet. Each week's pay and bills will be written here.",
                   (r.x + 20, y + 4), 16, w.MUTED, width=r.w - 40)
        work = g.work
        y = r.bottom - 34
        pygame.draw.line(surf, w.EDGE, (r.x + 14, y - 6), (r.right - 14, y - 6), 2)
        kept = work["pay"] - work["bills"]
        for (cx, _), cell in zip(cols, ["", "So far", dollars(work["pay"]),
                                        dollars(work["bills"]), dollars(kept)]):
            w.text(surf, cell, (cx, y), 17, w.BAD if cell.startswith("-$") else w.INK, bold=True)


class StackScreen(Screen):
    """Stacking the week's firewood yourself."""

    def __init__(self, app):
        super().__init__(app)
        self.scene = StackScene(Stack(random.Random(app.rng.random())), app.audio, self.done,
                                place="for the steamboats", sound=THUNK)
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
        self.scene.step(dt, pygame.mouse.get_pos())
        self.buttons = self.scene.buttons

    def draw(self, surf):
        self.scene.draw(surf)

    def done(self, score: float):
        screen = WagesScreen(self.app)
        self.app.set_screen(screen)
        screen.work("wood", score)
