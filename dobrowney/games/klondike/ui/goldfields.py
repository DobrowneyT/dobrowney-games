"""The gold creeks (#35): a map of the claims, test holes (panning for gold yourself or a
quick test), staking, and the season on your claim, a week at a time.

The rules are in goldfields.py; the panning mini-game is core/pan_scene.py.
"""
from __future__ import annotations

import random

import pygame

from .. import engine, goldfields as gf, sounds, world
from ..engine import Message
from ..state import FOOD_PER_DAY
from .screens import H, W, Screen
from dobrowney.core import panning
from dobrowney.core import widgets as w
from dobrowney.core.pan_scene import PanScene, verdict

PAPER = (236, 224, 194)
RIVER = (112, 138, 152)
CREEK = (126, 150, 162)
TAKEN = (120, 86, 54)
OPEN = (236, 240, 214)
OPEN_EDGE = (70, 110, 60)
MINE = (232, 182, 40)


def test_colour(cents: float) -> tuple[int, int, int]:
    if cents >= 50:
        return (240, 196, 40)
    if cents >= 25:
        return (150, 180, 60)
    if cents >= 10:
        return (220, 150, 60)
    return (170, 80, 60)


class CreeksMap:
    """The creeks on old paper: drawn once, with the claims drawn over it every frame."""

    def __init__(self, rect: pygame.Rect):
        self.rect = pygame.Rect(rect)
        self.origin = (self.rect.x + (self.rect.w - 760) // 2, self.rect.y + (self.rect.h - 680) // 2)
        self.base = self.make_base()

    def at(self, x: float, y: float) -> tuple[int, int]:
        return int(self.origin[0] + x), int(self.origin[1] + y)

    def make_base(self) -> pygame.Surface:
        s = pygame.Surface(self.rect.size)
        s.fill(PAPER)
        rng = random.Random(11)
        for _ in range(1400):                                      # the paper's grain
            x, y = rng.randrange(self.rect.w), rng.randrange(self.rect.h)
            c = rng.randint(-14, 8)
            s.set_at((x, y), tuple(max(0, min(255, v + c)) for v in PAPER))
        ox, oy = self.origin[0] - self.rect.x, self.origin[1] - self.rect.y

        def pt(p):
            return int(ox + p[0]), int(oy + p[1])
        for k in range(6, 0, -1):                                   # the Dome's contours
            r = 22 + k * 26
            pygame.draw.ellipse(s, (214, 196, 160), (pt(gf.DOME)[0] - r, pt(gf.DOME)[1] - r * 0.8,
                                                      2 * r, 1.6 * r), 1)
        for _ in range(90):                                         # hills: little hachures
            x, y = rng.randrange(60, 740), rng.randrange(120, 660)
            pygame.draw.arc(s, (206, 186, 150), (ox + x, oy + y, 22, 14), 0.3, 2.8, 1)
        for path, width in ((gf.YUKON_RIVER, 12), (gf.KLONDIKE_RIVER, 8), (gf.INDIAN_RIVER, 7)):
            pygame.draw.lines(s, RIVER, False, [pt(p) for p in path], width)
        for c in gf.CREEKS.values():
            pygame.draw.lines(s, CREEK, False, [pt(p) for p in c.path], 4)
        pygame.draw.polygon(s, (150, 120, 90), [(pt(gf.DOME)[0], pt(gf.DOME)[1] - 12),
                                                 (pt(gf.DOME)[0] - 12, pt(gf.DOME)[1] + 6),
                                                 (pt(gf.DOME)[0] + 12, pt(gf.DOME)[1] + 6)])
        dx, dy = pt(gf.DAWSON)
        pygame.draw.rect(s, w.INK, (dx - 6, dy - 6, 12, 12))
        labels = [("Dawson", (dx + 12, dy - 20), 18, True),
                  ("Yukon River", pt((26, 300)), 15, False),
                  ("Klondike River", pt((600, 70)), 15, False),
                  ("Indian River", pt((540, 652)), 15, False),
                  ("King Solomon Dome", pt((556, 532)), 14, False),
                  ("Bonanza", pt((78, 206)), 16, True), ("Eldorado", pt((398, 340)), 16, True),
                  ("Bear", pt((326, 150)), 16, True), ("Hunker", pt((612, 196)), 16, True),
                  ("Sulphur", pt((250, 626)), 16, True), ("Dominion", pt((620, 600)), 16, True)]
        for text, pos, size, bold in labels:
            img = w.font(size, bold=bold).render(text, True, (70, 60, 50))
            s.blit(img, pos)
        w.text(s, "The Klondike gold creeks, 1898", (self.rect.w // 2, 8), 20, w.INK, bold=True,
               center=True)
        pygame.draw.rect(s, w.EDGE, s.get_rect(), 2)
        # the key
        kx, ky = 14, self.rect.h - 94
        pygame.draw.rect(s, (244, 236, 214), (kx - 6, ky - 6, 196, 88))
        for i, (label, fill, edge) in enumerate((("taken", TAKEN, TAKEN), ("open", OPEN, OPEN_EDGE),
                                                  ("yours", MINE, w.INK))):
            pygame.draw.rect(s, fill, (kx, ky + i * 18, 10, 10))
            pygame.draw.rect(s, edge, (kx, ky + i * 18, 10, 10), 1)
            s.blit(w.font(13).render(label, True, w.INK), (kx + 16, ky - 3 + i * 18))
        pygame.draw.circle(s, OPEN, (kx + 5, ky + 59), 5)
        pygame.draw.circle(s, OPEN_EDGE, (kx + 5, ky + 59), 5, 1)
        s.blit(w.font(13).render("a bench (on the hillside)", True, w.INK), (kx + 16, ky + 51))
        return s

    def claim_at(self, pos) -> str | None:
        best, near = None, 11.0
        for c in gf.CLAIMS.values():
            x, y = self.at(c.x, c.y)
            d = ((x - pos[0]) ** 2 + (y - pos[1]) ** 2) ** 0.5
            if d < near:
                best, near = c.id, d
        return best

    def draw(self, surf: pygame.Surface, g, selected: str | None, hover: str | None) -> None:
        surf.blit(self.base, self.rect.topleft)
        m = g.mine
        for c in gf.CLAIMS.values():
            x, y = self.at(c.x, c.y)
            mine = gf.staked_by(g, c.id)
            if mine:
                fill, edge = MINE, w.INK
            elif gf.owned_by_others(c.id):
                fill, edge = TAKEN, TAKEN
            else:
                fill, edge = OPEN, OPEN_EDGE
            if c.bench:
                pygame.draw.circle(surf, fill, (x, y), 5)
                pygame.draw.circle(surf, edge, (x, y), 5, 1)
            else:
                pygame.draw.rect(surf, fill, (x - 5, y - 5, 10, 10))
                pygame.draw.rect(surf, edge, (x - 5, y - 5, 10, 10), 1)
            known = gf.best_known(g, c.id)
            if known is not None:
                pygame.draw.circle(surf, test_colour(known), (x, y), 3)
            if c.id == m.get("working"):
                pygame.draw.circle(surf, w.ACCENT, (x, y), 11, 2)
        for cid, colour in ((hover, (120, 100, 80)), (selected, w.ACCENT)):
            if cid:
                c = gf.CLAIMS[cid]
                pygame.draw.circle(surf, colour, self.at(c.x, c.y), 9, 2)


class GoldfieldsScreen(Screen):
    X = 800

    def __init__(self, app):
        super().__init__(app)
        self.map = CreeksMap(pygame.Rect(16, 16, 768, H - 32))
        m = self.g.mine
        self.selected = m.get("working") or next(iter(m.get("staked", {})), None) or "bonanza:20"
        self.hover = None

    def music(self):
        return sounds.music_for(self.g)

    # ---- actions
    def event(self, e):
        if e.type == pygame.MOUSEMOTION:
            self.hover = self.map.claim_at(e.pos) if self.map.rect.collidepoint(e.pos) else None
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.map.rect.collidepoint(e.pos):
            cid = self.map.claim_at(e.pos)
            if cid:
                self.select(cid)
                return True
        return False

    def select(self, cid: str) -> None:
        self.selected = cid
        self.layout()

    def run(self, fn, *args):
        before = sounds.before(self.g)
        try:
            msgs = fn(*args)
        except engine.Refused as err:
            self.app.popup("Not now", str(err))
            return
        self.app.after_turn(msgs or [], before)

    def dig(self, pan_it: bool):
        cid = self.selected
        try:
            sample, msgs = engine.mine_test(self.g, cid, self.app.rng)
        except engine.Refused as err:
            self.app.popup("Not now", str(err))
            return
        if pan_it and not self.g.over:
            self.app.set_screen(PanScreen(self.app, cid, sample, msgs))
            return
        cents = panning.quick(sample)
        gf.record(self.g, cid, cents)
        self.app.after_turn([tested(cid, cents)] + msgs)

    def stake(self):
        self.run(engine.mine_do, self.g, "stake", self.selected, self.app.rng)

    def start(self):
        self.run(engine.mine_do, self.g, "start", self.selected, self.app.rng)

    def work(self, what: str):
        self.run(engine.mine_do, self.g, what, None, self.app.rng)

    def helpers(self):
        m = self.g.mine
        m["helpers"] = (m["helpers"] + 1) % (gf.MAX_HELPERS + 1)
        self.app.save()
        self.layout()

    def diary(self):
        from .screens import DiaryScreen
        self.app.set_screen(DiaryScreen(self.app, back=lambda: self.app.set_screen(
            GoldfieldsScreen(self.app))))

    # ---- the right-hand column
    def layout(self):
        g, x, pw = self.g, self.X, W - self.X - 16
        bs = []
        cid = self.selected
        if not gf.season_on(g):
            why_test = gf.can_test(g, cid)
            bs.append(w.Button((x, 420, pw, 46), "Dig a test hole and pan it yourself",
                               lambda: self.dig(True), enabled=not why_test, hint=why_test,
                               size=18, key="pan"))
            bs.append(w.Button((x, 472, pw, 40), "Quick test hole (a day)",
                               lambda: self.dig(False), enabled=not why_test, size=17,
                               key="quick"))
            why_food = gf.can_food_trip(g)
            bs.append(w.Button((x, 570, pw, 36), f"Go to town for food ({gf.FOOD_TRIP_DAYS} days)",
                               lambda: self.work("food"), enabled=not why_food, hint=why_food,
                               size=16, key="food"))
            bs.append(w.Button((x, 612, pw, 36), "Give up the search: work for wages",
                               lambda: self.work("wages"), size=16, key="wages"))
            why = gf.can_stake(g, cid)
            if gf.staked_by(g, cid):
                why = gf.can_start(g, cid)
                bs.append(w.Button((x, 518, pw, 46), "Work this claim all season", self.start,
                                   enabled=not why, hint=why, size=18, key="start"))
            else:
                bs.append(w.Button((x, 518, pw, 46), f"Stake this claim (${gf.STAKE_FEE})",
                                   self.stake, enabled=not why, hint=why, size=18, key="stake"))
        else:
            m = g.mine
            pay = gf.wages(g)
            bs.append(w.Button((x, 300, pw, 34), f"Helpers: {m['helpers']}" +
                               (f" (${pay:,.0f} a week)" if m["helpers"] else " (click to hire)"),
                               self.helpers, size=16, key="helpers"))
            y = 346
            for key, label in (("dig", "Dig gravel"), ("sluice", f"Build a sluice box (${gf.SLUICE_COST})"),
                               ("wash", "Wash the gravel"), ("town", "Go to town for food"),
                               ("rest", "Rest")):
                why = gf.can_do(g, key)
                bs.append(w.Button((x, y, pw, 46), f"{label} (a week)" if key != "sluice" else label,
                                   lambda k=key: self.work(k), enabled=not why, hint=why, size=18,
                                   key=key))
                y += 52
        half = (pw - 10) // 2
        bs.append(w.Button((x, H - 60, half, 44), "Diary", self.diary, key="diary"))
        bs.append(w.Button((x + half + 10, H - 60, half, 44), "Menu", self.app.menu, key="menu"))
        self.buttons = bs

    def draw(self, surf):
        surf.fill(w.PAPER)
        g, x, pw = self.g, self.X, W - self.X - 16
        self.map.draw(surf, g, self.selected, self.hover)
        m = g.mine
        title = "The gold creeks" if not gf.season_on(g) else \
            f"Week {min(m['week'], gf.SEASON_WEEKS)} of {gf.SEASON_WEEKS}"
        w.text(surf, title, (x, 12), 26, w.ACCENT, bold=True)
        weeks = g.supplies["food"] / max(1, FOOD_PER_DAY[g.rations] * len(g.living) * 7)
        w.text(surf, f"{g.day:%A, %B} {g.day.day}, {g.day.year}", (x, 48), 18)
        w.text(surf, f"Money ${g.money:,.2f}    Food {g.supplies['food']:,} lb "
               f"({weeks:.0f} weeks)", (x, 72), 17, w.GOOD)
        if not gf.season_on(g):
            self.draw_prospecting(surf, x, pw)
        else:
            self.draw_season(surf, x, pw)

    def draw_prospecting(self, surf, x, pw):
        g = self.g
        staked = g.mine["staked"]
        claims = "; ".join(f"{who}: {gf.CLAIMS[c].short()}" for c, who in staked.items())
        free = gf.free_stakers(g)
        text = (f"Your claims: {claims}." if claims else "No claims staked yet.") + \
            (f" {len(free)} more can be staked (one each)." if free else "")
        y = 100 + w.text_height(text, 16, pw) + 10
        w.text(surf, text, (x, 100), 16, w.MUTED, width=pw)
        self.draw_claim(surf, x, y, pw, 412)

    def draw_claim(self, surf, x, y, pw, bottom):
        g, cid = self.g, self.selected
        c = gf.CLAIMS[cid]
        seed = g.mine["seed"]
        w.text(surf, c.name(), (x, y), 19, w.INK, bold=True, width=pw)
        y += w.text_height(c.name(), 19, pw, bold=True) + 6
        if gf.staked_by(g, cid):
            status = f"Yours: staked by {gf.staked_by(g, cid)}."
        elif gf.owned_by_others(cid):
            status = (f"Staked by {gf.owner(seed, cid)}. People say "
                      f"{gf.rumour(gf.worth(seed, cid))}.")
        else:
            status = ("Open: nobody has staked it yet. " +
                      ("Few people try the benches up on the hillsides." if c.bench else
                       "It's far up the creek."))
        news = [status]
        for n in gf.neighbours(cid):
            if gf.owned_by_others(n):
                news.append(f"Next door, {gf.CLAIMS[n].short()}: {gf.rumour(gf.worth(seed, n))}.")
        found = gf.tests(g, cid)
        if found:
            news.append("Your test holes here: " + ", ".join(f"{t}¢" for t in found) +
                        " to the pan.")
        for line in news:
            if y > bottom - 20:
                break
            w.text(surf, line, (x, y), 17, width=pw, line_gap=3)
            y += w.text_height(line, 17, pw, line_gap=3) + 6

    def draw_season(self, surf, x, pw):
        g = self.g
        m = g.mine
        c = gf.CLAIMS[m["working"]]
        oz = m["gold"] / gf.GOLD_PRICE
        lines = [(c.name(), 18, w.INK, True),
                 (f"Gravel on the dump: {m['dump']:.0f} cubic yards", 18, w.INK, False),
                 (f"Gold dust: {oz:.1f} ounces (${m['gold']:,.0f})", 20, (170, 120, 10), True),
                 ("Sluice box: " + ("built" if m["sluice"] else "not yet"), 17, w.MUTED, False)]
        y = 100
        for text, size, colour, bold in lines:
            w.text(surf, text, (x, y), size, colour, bold=bold, width=pw)
            y += w.text_height(text, size, pw, bold=bold) + 6
        names = ", ".join(f"{p.name} {w.health_word(p.health)[0]}" for p in g.living)
        w.text(surf, names, (x, y), 16, w.GOOD, width=pw)
        y += w.text_height(names, 16, pw) + 6
        tip = ("Dig gravel onto your dump, then wash it through a sluice box to get the gold "
               "out. Helpers dig too, but cost wages.")
        if y + w.text_height(tip, 15, pw) < 296:
            w.text(surf, tip, (x, y), 15, w.MUTED, width=pw)


def tested(cid: str, cents: int) -> Message:
    return Message("Test hole", f"You dug a test hole on {gf.CLAIMS[cid].name()} and panned "
                   f"the gravel: {cents} cents to the pan. {verdict(cents)}")


class PanScreen(Screen):
    """Panning the gravel from a test hole yourself."""

    def __init__(self, app, cid: str, sample: int, msgs: list[Message]):
        super().__init__(app)
        self.cid = cid
        self.msgs = msgs
        self.scene = PanScene(panning.Pan(sample, random.Random(app.rng.random())), app.audio,
                              self.done, place=gf.CLAIMS[cid].short(), done_sound="coins")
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
        self.scene.step(dt, pygame.mouse.get_pos(), pygame.mouse.get_pressed()[0])
        self.buttons = self.scene.buttons

    def draw(self, surf):
        self.scene.draw(surf)

    def done(self, cents: int):
        gf.record(self.g, self.cid, cents)
        self.app.set_screen(GoldfieldsScreen(self.app))
        self.app.after_turn(self.msgs)
