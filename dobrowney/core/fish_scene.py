"""The fishing mini-game on screen, for any trail game (rules: core/fishing.py).

    scene = FishScene(Setup([("grayling", 3), ("pike", 1)], land="forest"), audio,
                      on_done=lambda result: ...)
    scene.step(dt, mouse, pressed); scene.draw(surf); scene.click(pos)

Click on the water to cast; click when a fish bites; hold the mouse button to reel in.
The game provides two sounds: "splash" (effect) and "reel" (a loop).
"""
from __future__ import annotations

import math
import random
from typing import Callable

import pygame

from . import widgets as w
from .audio import Audio
from .fishing import (BANK_X, DEPTH, HOLE_X, ROD_TIP, SPECIES, SURFACE_Y, VIEW_H, VIEW_W,
                      Fish, Fishing, Result, Setup, Species)
from .hunt_scene import LOOK, build_land

FISH_COLORS = {   # body, belly, fins
    "grayling": ((120, 126, 138), (200, 204, 210), (120, 96, 140)),
    "whitefish": ((170, 178, 184), (226, 230, 232), (150, 156, 160)),
    "trout": ((120, 132, 98), (226, 196, 170), (100, 110, 80)),
    "pike": ((92, 118, 72), (210, 214, 170), (110, 120, 70)),
    "salmon": ((150, 160, 170), (226, 228, 230), (120, 130, 140)),
}


def draw_fish(sp: Species, scale: float, frame: int, red: bool = False) -> pygame.Surface:
    """A fish facing right, drawn in code."""
    w_, h_ = sp.size
    W, H = int(w_ * scale), int(h_ * scale * 1.5)
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    body, belly, fin = FISH_COLORS[sp.key]
    if red:                                          # salmon turn red to spawn
        body, fin = (176, 70, 60), (120, 60, 50)
    mid = H * 0.55
    bh = H * 0.42
    wag = 0.06 * H * (1 if frame else -1)
    pygame.draw.polygon(s, fin, [(W * 0.16, mid), (0, mid - bh * 0.6 + wag), (0, mid + bh * 0.6 + wag)])
    if sp.key == "grayling":                          # its big sail fin
        pygame.draw.polygon(s, fin, [(W * 0.3, mid - bh * 0.4), (W * 0.42, mid - bh * 1.25),
                                     (W * 0.68, mid - bh * 0.9), (W * 0.66, mid - bh * 0.4)])
    else:
        pygame.draw.polygon(s, fin, [(W * 0.42, mid - bh * 0.4), (W * 0.52, mid - bh * 0.85),
                                     (W * 0.62, mid - bh * 0.4)])
    pygame.draw.ellipse(s, body, (W * 0.1, mid - bh / 2, W * 0.88, bh))
    pygame.draw.ellipse(s, belly, (W * 0.2, mid, W * 0.7, bh * 0.45))
    if sp.key == "pike":                              # pale spots and a duck-bill snout
        for i in range(6):
            pygame.draw.circle(s, (200, 206, 150), (int(W * (0.25 + i * 0.1)), int(mid - bh * 0.1)), max(1, int(2 * scale)))
        pygame.draw.polygon(s, body, [(W * 0.9, mid - bh * 0.25), (W, mid), (W * 0.9, mid + bh * 0.2)])
    if sp.key == "trout":
        for i in range(10):
            pygame.draw.circle(s, (60, 64, 50), (int(W * (0.2 + (i * 37 % 60) / 100)), int(mid - bh * 0.25 + (i * 13 % 10))), max(1, int(scale)))
    pygame.draw.circle(s, (30, 30, 30), (int(W * 0.86), int(mid - bh * 0.1)), max(2, int(2.4 * scale)))
    return s


class FishScene:
    def __init__(self, setup: Setup, audio: Audio | None, on_done: Callable[[Result], None],
                 rng: random.Random | None = None, place: str = "", red_salmon: bool = False):
        self.game = Fishing(setup, rng)
        self.audio = audio
        self.on_done = on_done
        self.place = place
        self.red_salmon = red_salmon
        self.sky, self.far, self.mid, _ = build_land(setup.land, setup.winter)
        self.water = self.make_water(setup)
        self._fish: dict[tuple, pygame.Surface] = {}
        self.floaters: list[list] = []
        self.mouse = (VIEW_W // 2, VIEW_H // 2)
        self.pressed = False
        self.t = 0.0
        self.done_button = w.Button((VIEW_W // 2 - 130, 520, 260, 54), "Back to camp",
                                    self.finish, size=22, key="fish:done")
        self.stop_button = w.Button((VIEW_W - 230, VIEW_H - 64, 210, 46), "Back to camp",
                                    self.game.stop, size=19, key="fish:stop")

    @property
    def buttons(self) -> list[w.Button]:
        return [self.done_button] if self.game.over else [self.stop_button]

    def finish(self) -> None:
        if self.audio:
            self.audio.loop(None)
        self.on_done(self.game.result())

    # ---- drawing once --------------------------------------------------------------------
    def make_water(self, setup: Setup) -> pygame.Surface:
        s = pygame.Surface((VIEW_W, VIEW_H - SURFACE_Y + 10), pygame.SRCALPHA)
        top, bottom = ((120, 156, 168), (44, 70, 84)) if not setup.lake else ((104, 140, 166), (36, 58, 80))
        for y in range(s.get_height()):
            k = y / s.get_height()
            s.fill(tuple(int(a + (b - a) * k) for a, b in zip(top, bottom)), (0, y, VIEW_W, 1))
        rng = random.Random(3)
        for _ in range(60):                                   # the riverbed: stones and weed
            x = rng.randint(BANK_X, VIEW_W)
            pygame.draw.ellipse(s, (70, 76, 70), (x, s.get_height() - rng.randint(8, 30), rng.randint(14, 40), 12))
        for _ in range(26):
            x = rng.randint(BANK_X + 20, VIEW_W)
            h = rng.randint(30, 90)
            pygame.draw.line(s, (60, 96, 62), (x, s.get_height()), (x + rng.randint(-10, 10), s.get_height() - h), 3)
        for _ in range(40):                                   # light on the surface
            x = rng.randint(BANK_X, VIEW_W)
            pygame.draw.line(s, (170, 200, 208), (x, rng.randint(4, 30)), (x + rng.randint(20, 60), rng.randint(4, 30)), 1)
        return s

    def fish_img(self, f: Fish, frame: int) -> pygame.Surface:
        red = f.species.key == "salmon" and self.red_salmon
        key = (f.species.key, round(f.scale, 1), frame, f.vx < 0, red)
        if key not in self._fish:
            img = draw_fish(f.species, round(f.scale, 1), frame, red)
            self._fish[key] = pygame.transform.flip(img, True, False) if f.vx < 0 else img
        return self._fish[key]

    # ---- input ---------------------------------------------------------------------------
    def click(self, pos) -> bool:
        if self.game.over or any(b.rect.collidepoint(pos) for b in self.buttons):
            return False
        g = self.game
        if g.state == "bite":
            g.strike()
        elif g.state in ("ready", "waiting"):
            y = pos[1] if pos[1] > SURFACE_Y + 20 else (DEPTH[0] + DEPTH[1]) / 2
            if g.cast(pos[0], y) and self.audio:
                self.audio.play("popup", 0.5)                    # the swish of the cast
        return True

    def key(self, e: pygame.event.Event) -> None:
        """Keys do nothing here (the mouse does it all); hunting looks around with them."""

    def step(self, dt: float, mouse=None, pressed: bool = False) -> None:
        dt = min(dt, 0.1)
        self.t += dt
        if mouse is not None:
            self.mouse = mouse
        self.pressed = pressed
        g = self.game
        reeling = pressed and g.state == "fighting"
        before = g.state
        g.update(dt, reeling)
        if self.audio:
            self.audio.loop("reel" if reeling else None)
            if g.news == "splash":
                self.audio.play("splash", 0.7)
                g.news = ""
            if before == "fighting" and g.state == "ready" and g.last_catch and g.news.startswith("You caught"):
                self.audio.play("splash", 1.0)
        if before == "fighting" and g.state == "ready" and g.news.startswith("You caught"):
            key, lb = g.last_catch
            self.floaters.append([f"+{lb} lb {SPECIES[key].name}", BANK_X + 40, SURFACE_Y - 40, 0.0])
        for f in self.floaters:
            f[3] += dt
            f[2] -= 30 * dt
        self.floaters = [f for f in self.floaters if f[3] < 1.8]

    # ---- drawing ----------------------------------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        g = self.game
        surf.blit(self.sky, (0, 0))
        surf.blit(self.far, (0, -30), (0, 0, VIEW_W, self.far.get_height()))
        surf.blit(self.mid, (0, SURFACE_Y - 205), (0, 0, VIEW_W, self.mid.get_height()))
        surf.blit(self.water, (0, SURFACE_Y))
        frame = int(self.t * 4) % 2
        for f in g.fish:
            img = self.fish_img(f, frame)
            surf.blit(img, (f.x - img.get_width() / 2, f.y - img.get_height() / 2))
        if g.setup.winter:
            self.draw_ice(surf)
        self.draw_bank(surf)
        self.draw_line(surf)
        for text, x, y, age in self.floaters:
            img = w.font(26, bold=True).render(text, True, w.GOOD)
            img.set_alpha(int(255 * min(1, 1.8 - age)))
            surf.blit(img, (x, y))
        self.draw_hud(surf)
        if g.over:
            self.draw_summary(surf)

    def draw_ice(self, surf):
        ice = pygame.Rect(BANK_X - 10, SURFACE_Y - 6, VIEW_W, 30)
        pygame.draw.rect(surf, (226, 236, 242), ice)
        pygame.draw.line(surf, (190, 206, 216), (ice.x, ice.bottom), (ice.right, ice.bottom), 3)
        pygame.draw.ellipse(surf, (40, 64, 80), (HOLE_X - 26, SURFACE_Y - 2, 52, 18))

    def draw_bank(self, surf):
        ground = LOOK[self.game.setup.land][4]
        if self.game.setup.winter:
            ground = (232, 234, 238)
        pygame.draw.polygon(surf, ground, [(0, SURFACE_Y - 40), (BANK_X - 40, SURFACE_Y - 30),
                                          (BANK_X + 10, SURFACE_Y + 30), (BANK_X - 20, VIEW_H),
                                          (0, VIEW_H)])
        for x in range(BANK_X - 10, BANK_X + 30, 7):          # reeds at the edge
            pygame.draw.line(surf, (90, 110, 70), (x, SURFACE_Y + 20), (x - 6, SURFACE_Y - 30), 2)
        # the angler: boots, coat, a broad hat; one arm out to the rod
        ink = (52, 40, 32)
        pygame.draw.rect(surf, ink, (126, SURFACE_Y - 80, 12, 46))
        pygame.draw.rect(surf, ink, (142, SURFACE_Y - 80, 12, 46))
        pygame.draw.rect(surf, (92, 70, 52), (118, SURFACE_Y - 150, 44, 78), border_radius=8)
        pygame.draw.circle(surf, (214, 180, 150), (140, SURFACE_Y - 166), 14)
        pygame.draw.ellipse(surf, ink, (116, SURFACE_Y - 184, 48, 12))
        pygame.draw.rect(surf, ink, (128, SURFACE_Y - 196, 24, 16), border_radius=4)
        pygame.draw.line(surf, (92, 70, 52), (158, SURFACE_Y - 130), (184, SURFACE_Y - 116), 8)
        bend = 10 if self.game.state == "fighting" else 0     # the rod bends when a fish pulls
        pygame.draw.lines(surf, (110, 80, 50), False, [(182, SURFACE_Y - 112), (212, ROD_TIP[1] + 30 + bend),
                                                      ROD_TIP if not bend else (ROD_TIP[0], ROD_TIP[1] + 14)], 3)

    def draw_line(self, surf):
        g = self.game
        tip = ROD_TIP if g.state != "fighting" else (ROD_TIP[0], ROD_TIP[1] + 14)
        color = (230, 230, 220)
        if g.state == "fighting":
            k = min(1.0, g.tension)
            color = (int(120 + 135 * k), int(220 - 160 * k), 90)
        if g.state == "casting":
            pygame.draw.line(surf, color, tip, g.lure, 1)
            pygame.draw.circle(surf, (200, 60, 50), (int(g.lure[0]), int(g.lure[1])), 5)
        elif g.state in ("waiting", "bite"):
            x, y = g.lure
            dip = 6 + 5 * math.sin(self.t * 25) if g.state == "bite" else 2 * math.sin(self.t * 2)
            float_y = SURFACE_Y - 4 + dip
            pygame.draw.line(surf, color, tip, (x, float_y), 1)
            pygame.draw.line(surf, (200, 210, 200), (x, float_y), (x, y), 1)
            pygame.draw.circle(surf, (210, 60, 50), (int(x), int(float_y)), 7)
            pygame.draw.circle(surf, (250, 250, 240), (int(x), int(float_y) - 4), 4)
            pygame.draw.circle(surf, (120, 120, 110), (int(x), int(y)), 3)          # the hook
        elif g.state == "fighting" and g.hooked:
            f = g.hooked
            mx = f.x + (12 if f.vx >= 0 else -12)
            pygame.draw.line(surf, color, tip, (mx, f.y), 2 if g.tension > 0.7 else 1)

    def draw_hud(self, surf):
        g = self.game
        bar = pygame.Surface((VIEW_W, 70), pygame.SRCALPHA)
        bar.fill((246, 236, 212, 225))
        surf.blit(bar, (0, 0))
        pygame.draw.line(surf, w.EDGE, (0, 70), (VIEW_W, 70), 2)
        how = "Ice fishing" if g.setup.winter else "Fishing"
        w.text(surf, f"{how}{' at ' + self.place if self.place else ''}", (20, 10), 22, bold=True)
        caught = sum(g.bag.values())
        w.text(surf, f"Caught: {caught} fish", (20, 40), 18)
        w.text(surf, "Time", (470, 12), 16, w.MUTED)
        r = pygame.Rect(470, 36, 240, 16)
        pygame.draw.rect(surf, w.PAPER, r)
        part = g.time_left / g.setup.seconds
        pygame.draw.rect(surf, w.GOOD if part > 0.25 else w.BAD, (r.x, r.y, int(r.w * part), r.h))
        pygame.draw.rect(surf, w.EDGE, r, 1)
        w.text(surf, f"Fish: {g.caught_lb} lb", (760, 10), 20, w.BAD if g.too_much else w.INK, bold=True)
        w.text(surf, f"Your party can carry {g.setup.carry_lb} lb back to camp.", (760, 40), 16, w.MUTED)
        if g.over:
            return
        if g.state == "fighting":                               # the tension bar
            box = pygame.Rect(VIEW_W // 2 - 200, 92, 400, 26)
            pygame.draw.rect(surf, (246, 236, 212), box.inflate(12, 34))
            pygame.draw.rect(surf, (210, 220, 190), box)
            pygame.draw.rect(surf, (190, 226, 170), (box.x + box.w * 0.15, box.y, box.w * 0.65, box.h))
            pygame.draw.rect(surf, (236, 170, 150), (box.x + box.w * 0.82, box.y, box.w * 0.18, box.h))
            k = min(1.0, g.tension)
            pygame.draw.rect(surf, w.INK, (box.x + box.w * k - 3, box.y - 4, 6, box.h + 8))
            pygame.draw.rect(surf, w.EDGE, box, 2)
            w.text(surf, "slack", (box.x, box.bottom + 2), 14, w.MUTED)
            w.text(surf, "too tight!", (box.right - 64, box.bottom + 2), 14, w.BAD)
        hint = {"ready": "Click on the water to cast your line.",
                "casting": "", "waiting": "Wait for a bite... (click the water to cast somewhere else)",
                "bite": "Bite! Click now!",
                "fighting": "Hold the mouse button to reel in. Let go when the line is too tight."}[g.state]
        if g.setup.winter and g.state == "ready":
            hint = "Click the water under the hole to drop your line (deeper or shallower)."
        news = g.news if g.news and g.news != "splash" and g.state in ("ready", "waiting", "fighting") \
            and g.t < 3.5 else ""
        for i, text in enumerate(t for t in (news, hint) if t):
            img = w.font(20 if text.startswith("Bite") else 17, bold=text.startswith("Bite")).render(
                text, True, w.BAD if text.startswith(("Bite", "Snap", "The line")) else w.INK)
            back = pygame.Surface((img.get_width() + 20, img.get_height() + 10), pygame.SRCALPHA)
            back.fill((246, 236, 212, 215))
            if text.startswith("Bite"):                       # big, in the middle
                bx, y = VIEW_W // 2 - back.get_width() // 2, 140
            else:
                bx, y = 14, VIEW_H - 54 - i * 40
            surf.blit(back, (bx, y))
            surf.blit(img, (bx + 10, y + 5))
        self.stop_button.draw(surf, self.mouse)

    def summary_text(self) -> tuple[str, str]:
        r = self.game.result()
        title = "The sun is going down" if self.game.over == "time" else "Back to camp"
        if not r.caught_lb:
            return title, "No fish today. Some days they just don't bite!"
        text = f"You caught {r.words()}: {r.caught_lb} lb of fish. You carried {r.carried_lb} lb back to camp."
        if r.wasted_lb:
            text += (f" {r.wasted_lb} lb was too much to carry. Good fishers only keep what they can use, "
                     "and let the rest go.")
        return title, text

    def draw_summary(self, surf):
        shade = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
        shade.fill((40, 30, 20, 110))
        surf.blit(shade, (0, 0))
        box = pygame.Rect(VIEW_W // 2 - 360, 170, 720, 430)
        w.panel(surf, box, (250, 242, 220))
        title, text = self.summary_text()
        w.text(surf, title, (box.centerx, box.y + 26), 30, w.ACCENT, bold=True, center=True)
        w.text(surf, text, (box.x + 40, box.y + 90), 21, width=box.w - 80, line_gap=8)
        self.done_button.draw(surf, self.mouse)
