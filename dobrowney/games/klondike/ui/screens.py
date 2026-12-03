"""The game's screens. Each builds its buttons in layout() and draws itself."""
from __future__ import annotations

import random
from pathlib import Path
from typing import TYPE_CHECKING

import pygame

from .. import engine, portraits, professions, sounds, voices, world
from . import pictures
from ..people import people_at
from ..state import FOOD_PER_DAY, PACES, RATIONS, diary_text, new_game
from dobrowney.core import widgets as w
from .mapview import MapView

if TYPE_CHECKING:
    from .app import App

W, H = 1280, 720


class Screen:
    def __init__(self, app: "App"):
        self.app = app
        self.buttons: list[w.Button] = []

    @property
    def g(self):
        return self.app.game

    def layout(self) -> None:
        """Rebuild buttons from the current game state (called after every change)."""

    def event(self, e: pygame.event.Event) -> bool:
        return False

    def typing(self) -> bool:
        """True while a text box has the keyboard (so M types an m, not mute)."""
        return False

    def music(self) -> str | None:
        """The tune for this screen (the App fades to it when it changes)."""
        return sounds.music_for(self.g) if self.g else "title"

    def update(self) -> None:
        pass

    def draw(self, surf: pygame.Surface) -> None:
        pass

    def button(self, key: str) -> w.Button:
        return next(b for b in self.buttons if b.key == key)


def background(surf: pygame.Surface) -> None:
    surf.fill(w.PAPER_DARK)


# ---- title ---------------------------------------------------------------------------
class TitleScreen(Screen):
    def music(self):
        return "title"

    def layout(self):
        x, y = W // 2 - 160, 380
        has_save = self.app.saved_game() is not None
        self.buttons = [
            w.Button((x, y, 320, 50), "Continue the journey", self.app.continue_game,
                     enabled=has_save, size=22, key="continue"),
            w.Button((x, y + 64, 320, 50), "New journey",
                     lambda: self.app.set_screen(NamesScreen(self.app)), size=22, key="new"),
            w.Button((x, y + 128, 320, 50), "Quit", self.app.quit, size=22, key="quit"),
        ]

    def draw(self, surf):
        background(surf)
        # mountains
        pts = [(0, 330), (140, 210), (250, 290), (380, 150), (520, 280), (640, 190),
               (780, 300), (900, 170), (1040, 280), (1160, 200), (1280, 300), (1280, 720), (0, 720)]
        pygame.draw.polygon(surf, (200, 180, 140), pts)
        for px, py in pts[1:-3]:
            if py < 220:
                pygame.draw.polygon(surf, (246, 240, 228), [(px, py), (px - 30, py + 40), (px + 30, py + 40)])
        w.text(surf, "KLONDIKE BOUND", (W // 2, 90), 64, w.INK, bold=True, center=True)
        w.text(surf, "Winnipeg to the gold fields, 1897", (W // 2, 180), 26, w.ACCENT, center=True)
        w.text(surf, "Esc: menu   F11: full screen   M: sound on/off", (W // 2, H - 34), 15,
               w.MUTED, center=True)


# ---- party names -------------------------------------------------------------------
# how the news came (#38): the steamships Excelsior (San Francisco, 14-15 July 1897) and
# Portland (Seattle, 17 July) brought the first miners home with their gold
OPENING = ("Big news in the newspapers! Two ships have just sailed in from the far north, "
           "full of miners carrying bags of gold. They found it in the Klondike, far away in "
           "the Yukon. First, buy your outfit at the store. Then take the train west.")


class FacePicker:
    """Choosing a traveller's face (#43): the four faces of their gender and age side by
    side at full size (no scaling). Clicking one chooses it; Esc or "Keep this one" closes."""
    SIZE = (160, 200)

    def __init__(self, screen: "NamesScreen", i: int):
        self.screen, self.i = screen, i
        gender, age, _ = portraits.parts(screen.pics[i])
        name = screen.fields[i].value.strip() or f"traveller {i + 1}"
        self.title = f"Choose a face for {name}"
        self.kind = f"{professions.AGE_NAMES[age]} {professions.GENDER_NAMES[gender].lower()}"
        fw, fh = self.SIZE
        gap = 28
        width = portraits.PER_SET * fw + (portraits.PER_SET - 1) * gap + 80
        self.rect = pygame.Rect(W // 2 - width // 2, H // 2 - 200, width, 400)
        x0, y = self.rect.x + 40, self.rect.y + 96
        self.buttons: list[w.Button] = []
        for n in range(1, portraits.PER_SET + 1):
            pic = portraits.in_set(gender, age, n)
            face = pictures.Face((x0 + (n - 1) * (fw + gap), y, fw, fh), pic,
                                 lambda pic=pic: self.choose(pic), key=f"face:{n}")
            face.selected = pic == screen.pics[i]
            self.buttons.append(face)
        self.buttons.append(w.Button((self.rect.centerx - 110, self.rect.bottom - 66, 220, 46),
                                     "Keep this one", self.close, key="face:keep"))

    def choose(self, pic: str) -> None:
        self.screen.pics[self.i] = pic
        self.close()

    def close(self) -> None:
        self.screen.app.close_popup()
        self.screen.layout()

    def event(self, e) -> bool:
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.close()
            return True
        return False

    def draw(self, surf):
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((40, 30, 20, 110))
        surf.blit(shade, (0, 0))
        w.panel(surf, self.rect, (250, 242, 220))
        w.text(surf, self.title, (self.rect.centerx, self.rect.y + 20), 28, w.ACCENT,
               bold=True, center=True)
        w.text(surf, f"{self.kind}: click the one you like.", (self.rect.centerx,
               self.rect.y + 60), 18, w.MUTED, center=True)


class NamesScreen(Screen):
    """Who is going: 2 to 5 travellers (3 to start with). Each gets a card: picture, name,
    profession (a perk for the party), age, gender and hometown."""
    FIELD_Y, STEP = 196, 62
    COLS = {"pic<": (40, 28), "pic": (72, 42), "pic>": (118, 28), "name": (154, 220),
            "job": (384, 210), "age": (602, 116), "gender": (726, 96), "home": (830, 214),
            "dice": (1052, 190)}

    def music(self):
        return "title"

    def __init__(self, app):
        super().__init__(app)
        self.fields: list[w.TextField] = []
        self.pics: list[str] = []           # each traveller's picture (portraits.PARTY)
        self.details: list[dict] = []       # profession, age, gender, hometown
        self.rng = random.Random()
        for _ in range(world.PARTY_SIZE):
            self.add()
        self.fields[0].focus = True

    def field_rect(self, i: int) -> pygame.Rect:
        x, wd = self.COLS["name"]
        return pygame.Rect(x, self.FIELD_Y + i * self.STEP, wd, 44)

    def add(self):
        if len(self.fields) < world.MAX_PARTY:
            for f in self.fields:
                f.focus = False
            self.fields.append(w.TextField(self.field_rect(len(self.fields))))
            pic = portraits.default_party(len(self.fields))[-1]
            gender, age, _ = portraits.parts(pic)
            self.pics.append(pic)
            self.details.append({"profession": "", "age": age, "gender": gender,
                                 "hometown": "Winnipeg"})
            self.fields[-1].focus = True
            self.layout()

    def remove(self):
        if len(self.fields) > world.MIN_PARTY:
            self.fields.pop()
            self.pics.pop()
            self.details.pop()
            if not any(f.focus for f in self.fields):
                self.fields[-1].focus = True
            self.layout()

    def cycle(self, i: int, what: str):
        d = self.details[i]
        options = {"profession": [""] + list(professions.PROFESSIONS),
                   "age": list(professions.AGE_NAMES), "gender": list(professions.GENDER_NAMES),
                   "hometown": professions.HOMETOWNS}[what]
        d[what] = options[(options.index(d[what]) + 1) % len(options)] if d[what] in options \
            else options[0]
        if what in ("age", "gender"):                    # a picture to match
            _, _, n = portraits.parts(self.pics[i])
            self.pics[i] = portraits.in_set(d["gender"], d["age"], n)
        self.layout()

    def make(self, i: int):
        """'Make one for me': a whole traveller at random."""
        taken = [f.value for j, f in enumerate(self.fields) if j != i]
        t = professions.random_traveller(self.rng, taken)
        self.fields[i].value = t.pop("name")
        self.pics[i] = t.pop("portrait")
        self.details[i] = t
        self.layout()

    def make_all(self):
        for i in range(len(self.fields)):
            self.make(i)

    def layout(self):
        n = len(self.fields)
        y = self.FIELD_Y + world.MAX_PARTY * self.STEP + 72
        self.buttons = [
            w.Button((W // 2 - 345, y, 220, 44), "Add a traveller",
                     self.add if n < world.MAX_PARTY else None, size=18, key="add"),
            w.Button((W // 2 - 115, y, 220, 44), "Remove the last",
                     self.remove if n > world.MIN_PARTY else None, size=18, key="remove"),
            w.Button((W // 2 + 115, y, 230, 44), "Make them all for me", self.make_all,
                     size=18, key="make_all"),
            w.Button((W // 2 - 180, y + 58, 170, 48), "Back",
                     lambda: self.app.set_screen(TitleScreen(self.app)), key="back"),
            w.Button((W // 2 + 10, y + 58, 170, 48), "Start!", self.start, size=22, key="start"),
        ]
        for i in range(n):
            fy = self.field_rect(i).y
            d = self.details[i]
            job = professions.PROFESSIONS.get(d["profession"])

            def col(name, label, fn, key, size=16):
                x, wd = self.COLS[name]
                self.buttons.append(w.Button((x, fy, wd, 44), label, fn, size=size, key=key))
            x, wd = self.COLS["pic"]
            self.buttons.append(pictures.Face((x, fy - 4, wd, 52), self.pics[i],
                                              lambda i=i: self.faces(i), key=f"pic:{i}"))
            for name, by in (("pic<", -1), ("pic>", 1)):
                x, wd = self.COLS[name]
                self.buttons.append(w.Button((x, fy + 6, wd, 32), name[-1],
                                             lambda i=i, by=by: self.repic(i, by), size=17,
                                             key=f"{name}:{i}"))
            col("job", job.name if job else "Profession?", lambda i=i: self.cycle(i, "profession"),
                f"job:{i}")
            col("age", professions.AGE_NAMES[d["age"]], lambda i=i: self.cycle(i, "age"), f"age:{i}")
            col("gender", professions.GENDER_NAMES[d["gender"]],
                lambda i=i: self.cycle(i, "gender"), f"gender:{i}")
            col("home", d["hometown"], lambda i=i: self.cycle(i, "hometown"), f"home:{i}", 15)
            col("dice", "Make for me", lambda i=i: self.make(i), f"make:{i}")

    def repic(self, i, by):
        self.pics[i] = portraits.step_in_set(self.pics[i], by)
        self.layout()

    def faces(self, i: int):
        """The picture, bigger: all the faces to choose from."""
        self.app.push(FacePicker(self, i))

    def start(self):
        self.app.game = new_game([f.value for f in self.fields], self.pics,
                                 [dict(d) for d in self.details])
        self.app.save()
        self.app.set_screen(ShopScreen(self.app))
        self.app.popup("Winnipeg, July 1897", OPENING)

    def event(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_TAB, pygame.K_RETURN):
            i = next((i for i, f in enumerate(self.fields) if f.focus), -1)
            if e.key == pygame.K_RETURN and i == len(self.fields) - 1:
                self.start()
                return True
            for f in self.fields:
                f.focus = False
            self.fields[(i + 1) % len(self.fields)].focus = True
            return True
        return any(f.event(e) for f in self.fields)

    def typing(self):
        return any(f.focus for f in self.fields)

    def draw(self, surf):
        background(surf)
        w.text(surf, "Who is going to the Klondike?", (W // 2, 36), 34, bold=True, center=True)
        w.text(surf, f"{world.MIN_PARTY} to {world.MAX_PARTY} travellers. The first one is you, "
               "the diary keeper. Click a box to change it, or a face to see it bigger.",
               (W // 2, 88), 19, w.MUTED, center=True)
        money = professions.start_money(self.details)
        w.text(surf, f"You start with ${money:,.0f}: everyone brings their savings (a banker "
               "brings a lot more).", (W // 2, 118), 17, w.GOOD, center=True)
        for name, label in (("name", "Name"), ("job", "Profession"), ("age", "Age"),
                            ("gender", ""), ("home", "Hometown")):
            if label:
                w.text(surf, label, (self.COLS[name][0] + 4, self.FIELD_Y - 26), 15, w.MUTED)
        for i, f in enumerate(self.fields):
            w.text(surf, f"{i + 1}.", (12, f.rect.y + 10), 20)
            f.draw(surf)
        perks = []
        for d in self.details:
            job = professions.PROFESSIONS.get(d["profession"])
            if job and f"{job.name}: {job.perk}." not in perks:
                perks.append(f"{job.name}: {job.perk}.")
        text = " ".join(perks) if perks else ("Each profession helps the whole party: "
                                              "click Profession? to choose one.")
        top = self.FIELD_Y + world.MAX_PARTY * self.STEP - 4
        w.text(surf, text, (40, top), 14, w.INK, width=W - 80, line_gap=2)


# ---- the store -------------------------------------------------------------------------
class ShopScreen(Screen):
    ROWS_Y = 170

    def __init__(self, app):
        super().__init__(app)
        self.cart = {k: 0 for k in world.ITEMS}

    def change(self, key, n):
        it = world.ITEMS[key]
        new = self.cart[key] + n * it.step
        if self.g.supplies[key] + new >= 0:
            self.cart[key] = new
        self.layout()

    def buy(self):
        before = sounds.before(self.g)
        try:
            engine.checkout(self.g, {k: n for k, n in self.cart.items() if n})
        except engine.Refused as err:
            self.app.popup("Can't buy that", str(err))
            return
        self.app.play_sounds(before)
        self.app.save()
        self.app.set_screen(JourneyScreen(self.app))

    def layout(self):
        self.buttons = []
        for i, key in enumerate(world.ITEMS):
            y = self.ROWS_Y + i * 70
            for j, (lab, n) in enumerate((("-10", -10), ("-", -1), ("+", 1), ("+10", 10))):
                self.buttons.append(w.Button((640 + j * 62, y, 56, 44), lab,
                                             lambda k=key, n=n: self.change(k, n),
                                             key=f"{key}{lab}"))
        cost = engine.cart_cost(self.g, self.cart)
        self.buttons += [
            w.Button((W - 420, H - 80, 190, 54), "Leave the store",
                     lambda: self.app.set_screen(JourneyScreen(self.app)), key="leave"),
            w.Button((W - 216, H - 80, 190, 54), "Buy" if cost >= 0 else "Sell back",
                     self.buy if any(self.cart.values()) else None, size=22, key="buy"),
        ]

    def draw(self, surf):
        g = self.g
        background(surf)
        place = world.PLACES[g.place]
        prices = engine.prices(g)
        w.text(surf, f"The store at {place.name}", (40, 26), 34, bold=True)
        w.text(surf, f"Money: ${g.money:,.2f}", (40, 80), 24, w.GOOD, bold=True)
        cost = engine.cart_cost(g, self.cart)
        w.text(surf, f"This purchase: ${cost:,.2f}", (330, 80), 24,
               w.BAD if cost > g.money else w.INK)
        w.text(surf, "price", (330, self.ROWS_Y - 34), 16, w.MUTED)
        w.text(surf, "you have", (470, self.ROWS_Y - 34), 16, w.MUTED)
        w.text(surf, "buying", (920, self.ROWS_Y - 34), 16, w.MUTED)
        for i, (key, it) in enumerate(world.ITEMS.items()):
            y = self.ROWS_Y + i * 70
            w.text(surf, it.name, (40, y), 22, bold=True)
            w.text(surf, it.help, (40, y + 28), 14, w.MUTED, width=280)
            w.text(surf, f"${prices[key]:,.2f}/{it.unit}", (330, y + 8), 20)
            unit = it.unit if it.unit == "lb" else ""
            w.text(surf, f"{g.supplies[key]:,} {unit}", (470, y + 8), 20)
            n = self.cart[key]
            w.text(surf, f"{n:+,} {unit}" if n else "", (920, y + 8), 22,
                   w.GOOD if n > 0 else w.BAD, bold=True)
        # advice
        food = g.supplies["food"] + self.cart["food"]
        people = len(g.living)
        need = world.FOOD_FOR_THE_MOUNTIES * people
        days = food / (FOOD_PER_DAY["filling"] * people)
        tips = [f"Food for {days:,.0f} days for {people} people."]
        if not g.flag("mounties_passed"):
            tips.append(f"The Mounties at the passes want {need:,} lb of food "
                        f"({world.FOOD_FOR_THE_MOUNTIES:,} lb each).")
        horses = g.supplies["horses"] + self.cart["horses"]
        load = g.load_lb() + sum(world.ITEMS[k].weight * n for k, n in self.cart.items())
        cap = people * world.PERSON_CARRIES + horses * world.HORSE_CARRIES
        trips = max(1, -(-int(load) // max(cap, 1)))
        tips.append(f"Your outfit weighs {load:,.0f} lb. On the trail you can carry {cap:,} lb "
                    f"at a time, so you'll walk each stretch {trips} "
                    f"time{'s' if trips > 1 else ''} to move it all.")
        w.text(surf, "  ".join(tips), (40, H - 86), 17, w.INK, width=W - 500)


# ---- the journey ---------------------------------------------------------------------
class JourneyScreen(Screen):
    X = 800
    PW = W - 800 - 16
    TRAVEL_SOUND_MS = 1800

    def __init__(self, app):
        super().__init__(app)
        self.map = MapView(pygame.Rect(16, 16, 768, H - 32))
        from .travelscene import TravelScene
        self.scene = TravelScene(self.map.rect)
        self.ticks = pygame.time.get_ticks()
        self.auto = False
        self.next_tick = 0
        self.sound_until = 0     # the travel loop keeps going a moment after one day

    # -- actions
    def run(self, fn, *args):
        before = sounds.before(self.g)
        try:
            msgs = fn(*args)
        except engine.Refused as err:
            self.app.popup("Not now", str(err))
            return
        self.app.after_turn(msgs or [], before)

    def travel(self):
        self.sound_until = pygame.time.get_ticks() + self.TRAVEL_SOUND_MS
        self.run(engine.travel_day, self.g, self.app.rng)

    def keep_going(self):
        self.auto = True
        self.next_tick = 0
        self.layout()

    def stop(self):
        self.auto = False
        self.layout()

    def update(self):
        now = pygame.time.get_ticks()
        if self.auto:
            if self.app.popups or not self.g.leg or self.g.pending or self.g.over:
                self.stop()
            elif now >= self.next_tick:
                self.next_tick = now + self.app.day_ms
                self.travel()
        moving = (self.auto or now < self.sound_until) and not self.app.popups
        self.app.audio.loop(sounds.ambience(self.g) if moving else None)
        dt, self.ticks = min(0.1, (now - self.ticks) / 1000), now
        if self.showing_scene():
            self.scene.update(self.g, dt, moving)        # it moves when the party moves

    def showing_scene(self) -> bool:
        from .travelscene import scene_kind
        return scene_kind(self.g) is not None and not self.app.prefer_map

    def toggle_scene(self):
        self.app.prefer_map = not self.app.prefer_map
        self.layout()

    def cycle(self, attr, options):
        cur = getattr(self.g, attr)
        setattr(self.g, attr, options[(options.index(cur) + 1) % len(options)])
        self.app.save()
        self.layout()

    def do(self, key):
        if key == "shop":
            self.app.set_screen(ShopScreen(self.app))
        elif key == "talk":
            self.app.set_screen(TalkScreen(self.app))
        elif key == "hunt":
            from .hunt import hunting_choice
            hunting_choice(self.app)
        else:
            self.run(engine.do, self.g, key, self.app.rng)

    # -- the right-hand column, measured with the current fonts (text size, party size)
    def where_text(self) -> str:
        g = self.g
        if g.leg:
            leg = g.current_leg()
            to = world.PLACES[leg.end].name
            mode = engine.mode_now(g, leg) or leg.mode
            how = "on the river ice" if mode != leg.mode else world.MODE_WORDS[leg.mode]
            return f"Travelling {how} to {to}: {leg.km - g.km_done:,.0f} km to go."
        return world.PLACES[g.place].blurb

    def extras_text(self) -> str:
        g = self.g
        nh = g.supplies["horses"]
        extras = [f"{nh} horse{'s' * (nh > 1)}" if nh else "",
                  "a boat" if g.boat else "",
                  f"{g.supplies['clothing']} warm clothes", f"{g.supplies['medicine']} medicine",
                  "tools" if g.supplies["tools"] else "no tools",
                  "a dog" if g.flag("dog") else "", "a kitten" if g.flag("kitten") else ""]
        return ", ".join(e for e in extras if e)

    def plan(self) -> dict[str, int]:
        """The y of each part of the column."""
        g, pw = self.g, self.PW
        ls = lambda size, bold=False: w.font(size, bold).get_linesize()  # noqa: E731
        y = {"date": 14}
        y["name"] = y["date"] + ls(22, True)
        y["where"] = y["name"] + (ls(26, True) if g.place else 0)
        y["money"] = y["where"] + len(w.wrap(self.where_text(), w.font(15), pw)) * ls(15) + 8
        y["extras"] = y["money"] + ls(18, True)
        y["party"] = y["extras"] + len(w.wrap(self.extras_text(), w.font(15), pw)) * ls(15) + 6
        y["row"] = ls(17, True)                     # one traveller
        y["pace"] = y["party"] + y["row"] * len(g.party) + 6
        y["prompt"] = y["pace"] + 42
        note = ""
        if g.leg and not (self.auto or g.pending):
            note = g.current_leg().note
        elif g.place and not g.pending:
            note = "What will you do?"
        y["actions"] = y["prompt"] + (len(w.wrap(note, w.font(16), pw)) * ls(16) + 6
                                      if note else 0)
        y["note"] = note
        return y

    def layout(self):
        g = self.g
        x, pw = self.X, self.PW
        half = pw // 2 - 4
        p = self.plan()
        bs: list[w.Button] = []
        bs.append(w.Button((x, p["pace"], half, 34), f"Pace: {g.pace}",
                           lambda: self.cycle("pace", list(PACES)), size=17, key="pace"))
        bs.append(w.Button((x + pw // 2 + 4, p["pace"], half, 34), f"Food: {g.rations}",
                           lambda: self.cycle("rations", list(RATIONS)), size=17, key="rations"))
        y, bottom = p["actions"], H - 70
        if g.over or g.pending:
            pass
        elif self.auto:
            bs.append(w.Button((x, y, pw, 48), "Stop", self.stop, size=22, key="stop"))
        else:
            acts = engine.actions(g)
            deps = [] if g.leg else engine.departures(g)
            rows = (len(acts) + 1) // 2 + (1 if g.leg else 0)
            # buttons get shorter if there are a lot of them (never under 30 px)
            need = rows * 50 + len(deps) * 52
            h = max(30, min(44, 44 - (need - (bottom - y)) // max(1, rows + len(deps))))
            size = 18 if h >= 36 else 16
            if g.leg:
                bs.append(w.Button((x, y, half, h + 4), "Travel one day", self.travel,
                                   size=size + 2, key="travel"))
                bs.append(w.Button((x + pw // 2 + 4, y, half, h + 4), "Keep going",
                                   self.keep_going, size=size + 2, key="keep"))
                y += h + 10
            for i, a in enumerate(acts):
                bx = x if i % 2 == 0 else x + pw // 2 + 4
                bs.append(w.Button((bx, y, half, h), a.label, lambda k=a.key: self.do(k),
                                   a.ok, hint=a.why, size=size, key=a.key))
                if i % 2 == 1 or i == len(acts) - 1:
                    y += h + 6
            y += 4
            for d in deps:
                pl = world.PLACES[d.leg.end]
                how = world.MODE_WORDS[engine.mode_now(g, d.leg) or d.leg.mode]
                if engine.mode_now(g, d.leg) != d.leg.mode and engine.mode_now(g, d.leg):
                    how = "on foot over the ice"
                detail = (f"{d.days_lo} to {d.days_hi} days" if d.days_hi > d.days_lo
                          else f"about {d.days_lo} day{'s' * (d.days_lo > 1)}")
                if d.fare:
                    detail += f", ${d.fare:,.0f}"
                bh = max(h + 4, 46)
                bs.append(w.Button((x, y, pw, bh), f"Go to {pl.name} {how}",
                                   lambda k=d.leg.end: self.run(engine.depart, self.g, k),
                                   d.ok, hint=d.why, size=size - 1, key=f"go:{d.leg.end}",
                                   detail=detail))
                y += bh + 6
        m = self.map.rect
        from .travelscene import scene_kind
        if scene_kind(g):                                # the journey's picture, or the map
            bs.append(w.Button((m.right - 300 if self.app.prefer_map else m.right - 160,
                                m.y + 10, 150, 34),
                               "Show the scene" if self.app.prefer_map else "Show the map",
                               self.toggle_scene, size=16, key="scene"))
        if not self.showing_scene():
            bs.append(w.Button((m.right - 150, m.y + 10, 140, 34),
                               "Close-up" if self.app.map_whole else "Whole map", self.toggle_map,
                               size=16, key="map"))
        bs.append(w.Button((x, H - 60, half, 44), "Diary", lambda: self.app.set_screen(
            DiaryScreen(self.app)), size=20, key="diary"))
        bs.append(w.Button((x + pw // 2 + 4, H - 60, half, 44), "Menu",
                           self.app.menu, size=20, key="menu"))
        self.buttons = bs

    def toggle_map(self):
        self.app.map_whole = not self.app.map_whole
        self.layout()

    def draw(self, surf):
        g = self.g
        background(surf)
        if self.showing_scene():
            self.scene.draw(surf, g)
        else:
            self.map.whole = self.app.map_whole
            self.map.draw(surf, g)
        x, pw = self.X, self.PW
        p = self.plan()
        w.text(surf, f"{g.day:%A, %B} {g.day.day}, {g.day.year}", (x, p["date"]), 22, bold=True)
        if g.place:
            pl = world.PLACES[g.place]
            w.text(surf, pl.name + ("  (USA)" if pl.country == "USA" else ""), (x, p["name"]),
                   26, w.ACCENT, bold=True)
        w.text(surf, self.where_text(), (x, p["where"]), 15, width=pw)
        people = max(1, len(g.living))
        days = g.supplies["food"] / (FOOD_PER_DAY[g.rations] * people)
        w.text(surf, f"Money ${g.money:,.2f}", (x, p["money"]), 18, w.GOOD, bold=True)
        food = f"Food {g.supplies['food']:,} lb ({days:,.0f} days)"
        fx = x + w.font(18, True).size(f"Money ${g.money:,.2f}")[0] + 24
        w.text(surf, food, (fx, p["money"]), 18, w.BAD if days < 14 else w.INK, bold=True)
        w.text(surf, self.extras_text(), (x, p["extras"]), 15, w.MUTED, width=pw)
        y = p["party"]
        name_w = 150
        for person in g.party:
            word, color = w.health_word(person.health)
            name = person.name
            while w.font(17, True).size(name)[0] > name_w - 8 and len(name) > 2:
                name = name[:-2] + "…"
            w.text(surf, name, (x, y), 17, bold=True)
            bar = pygame.Rect(x + name_w, y + p["row"] // 2 - 6, 160, 12)
            pygame.draw.rect(surf, w.PAPER, bar)
            if person.alive:
                pygame.draw.rect(surf, color, (bar.x, bar.y, int(bar.w * person.health / 100),
                                               bar.h))
            pygame.draw.rect(surf, w.EDGE, bar, 1)
            w.text(surf, word + (", sick" if person.sick else ""), (bar.right + 10, y), 15, color)
            y += p["row"]
        if p["note"]:
            bold = p["note"] == "What will you do?"
            w.text(surf, p["note"], (x, p["prompt"]), 16, w.INK if bold else w.MUTED,
                   bold=bold, width=pw)


# ---- talking to people ------------------------------------------------------------------
class TalkScreen(Screen):
    """People in town: their stories, companions who'd like to come along, and saying
    goodbye to a companion here."""

    def __init__(self, app):
        super().__init__(app)
        g = self.g
        self.people = people_at(g.place)
        self.waiting = [c for c in professions.companions_at(g.place)
                        if not any(p.companion == c.key for p in g.party)]
        self.current = None                # ("person", key) / ("companion", key) / ("ours", name)

    def pick(self, kind, key):
        self.current = (kind, key)
        if kind == "person":
            engine.talk(self.g, key)
            self.app.save()
            self.app.audio.say(voices.person_clip(key))       # they tell you themselves
        elif kind == "companion":
            self.app.audio.say(voices.line(f"companion_{key}"))
        self.layout()

    def join(self, key):
        self.run(engine.recruit, key)
        self.waiting = [c for c in self.waiting if c.key != key]
        self.current = None
        self.layout()

    def leave(self, name):
        self.run(engine.part, name)
        self.current = None
        self.layout()

    def run(self, fn, *args):
        try:
            msgs = fn(self.g, *args)
        except engine.Refused as err:
            self.app.popup("Not now", str(err))
            return
        self.app.after_turn(msgs)

    def entries(self):
        out = [("person", p.key, p.name) for p in self.people]
        out += [("companion", c.key, f"{c.name} ({professions.PROFESSIONS[c.profession].name})")
                for c in self.waiting]
        out += [("ours", p.name, f"{p.name} (with you)") for p in self.g.living if p.companion]
        return out

    def layout(self):
        self.buttons = [w.Button((40, 110 + i * 56, 440, 48), label,
                                 lambda k=kind, x=key: self.pick(k, x), size=19,
                                 key=f"talk:{key}")
                        for i, (kind, key, label) in enumerate(self.entries())]
        r = self.panel_rect()
        if self.current and self.current[0] == "companion":
            c = professions.COMPANIONS[self.current[1]]
            why = engine.can_recruit(self.g, c.key)
            self.buttons.append(w.Button((r.x + 24, r.bottom - 70, r.w - 48, 50),
                                         f"Ask {c.name.split()[0]} to join ({professions.price(c)})",
                                         lambda: self.join(c.key), enabled=not why, hint=why,
                                         size=19, key=f"join:{c.key}"))
        if self.current and self.current[0] == "ours":
            name = self.current[1]
            why = engine.can_part(self.g, name)
            self.buttons.append(w.Button((r.x + 24, r.bottom - 70, r.w - 48, 50),
                                         f"Leave {name} here", lambda: self.leave(name),
                                         enabled=not why, hint=why, size=19,
                                         key=f"part:{name}"))
        self.buttons.append(w.Button((40, H - 80, 200, 50), "Done",
                                     lambda: self.app.set_screen(JourneyScreen(self.app)),
                                     key="done"))

    def panel_rect(self) -> pygame.Rect:
        return pygame.Rect(520, 110, W - 560, H - 220)

    def draw(self, surf):
        background(surf)
        w.text(surf, f"People at {world.PLACES[self.g.place].name}", (40, 40), 32, bold=True)
        for i, (kind, key, _) in enumerate(self.entries()):
            note = {"person": "story collected" if key in self.g.stories else "",
                    "companion": "would like to come", "ours": ""}[kind]
            if note:
                w.text(surf, note, (40, 110 + i * 56 + 50), 13, w.GOOD)
        r = self.panel_rect()
        w.panel(surf, r)
        tx = r.x + 172
        if not self.current:
            w.text(surf, "Who would you like to talk to? Every story you hear goes in "
                   "the back of your diary.", (r.x + 24, r.y + 24), 22, w.MUTED, width=r.w - 48)
            return
        kind, key = self.current
        if kind == "person":
            from ..people import PEOPLE
            p = PEOPLE[key]
            pic, name, who, says, note = (portraits.person(p.key), p.name, p.who +
                                          (" (a real person from history)" if p.real else ""),
                                          p.says, p.note)
        elif kind == "companion":
            c = professions.COMPANIONS[key]
            job = professions.PROFESSIONS[c.profession]
            pic, name, who, says = c.portrait, c.name, f"a {job.name.lower()} from {c.hometown}", c.says
            note = f"Perk: {job.perk}. They ask for {professions.price(c)}."
        else:
            t = next(p for p in self.g.living if p.name == key)
            job = professions.PROFESSIONS.get(t.profession)
            pic, name = t.portrait, t.name
            who = f"a {job.name.lower()}, travelling with you" if job else "travelling with you"
            says = "Are we stopping here? I'll stay if you want me to."
            note = "If you leave them here, they stay in this town."
        pictures.framed(surf, pic, pygame.Rect(r.x + 24, r.y + 24, 128, 160))
        y = r.y + 30 + w.text(surf, name, (tx, r.y + 30), 28, w.ACCENT, bold=True,
                              width=r.right - tx - 20)
        w.text(surf, who, (tx, y + 6), 18, w.MUTED, width=r.right - tx - 20)
        top = r.y + 204
        y = top + w.text(surf, f"\u201c{says}\u201d", (r.x + 24, top), 22, width=r.w - 48,
                         line_gap=8)
        if note:
            w.text(surf, note, (r.x + 24, y + 14), 17, w.MUTED, width=r.w - 48)


# ---- the diary ---------------------------------------------------------------------------
class DiaryScreen(Screen):
    PER_PAGE = 9

    def __init__(self, app, back=None):
        super().__init__(app)
        self.back = back or (lambda: self.app.set_screen(JourneyScreen(self.app)))
        self.tab = "diary"
        self.page = max(0, (len(self.g.diary) - 1) // self.PER_PAGE)
        self.field = w.TextField((40, H - 132, W - 80, 44), limit=200, size=19)
        app.audio.play(sounds.PAGE)

    def write(self):
        t = self.field.value.strip()
        if t:
            self.g.write(t, mine=True)
            self.field.value = ""
            self.page = (len(self.g.diary) - 1) // self.PER_PAGE
            self.app.save()
            self.layout()

    def export(self):
        path = self.app.export_diary()
        self.app.popup("Diary saved", f"Your diary was saved as a text file:\n{path}")

    def layout(self):
        pages = max(1, -(-len(self.g.diary) // self.PER_PAGE))
        self.buttons = [
            w.Button((40, 24, 150, 40), "Diary", lambda: self.set_tab("diary"), key="tab:diary"),
            w.Button((200, 24, 230, 40), f"Stories ({len(self.g.stories)})",
                     lambda: self.set_tab("stories"), key="tab:stories"),
            w.Button((W - 360, 24, 150, 40), "< Earlier",
                     (lambda: self.turn(-1)) if self.page > 0 else None, key="prev"),
            w.Button((W - 200, 24, 150, 40), "Later >",
                     (lambda: self.turn(1)) if self.page < pages - 1 else None, key="next"),
            w.Button((40, H - 72, 260, 50), "Write it in the diary", self.write, key="write"),
            w.Button((320, H - 72, 280, 50), "Save diary as a text file", self.export,
                     key="export"),
            w.Button((W - 240, H - 72, 200, 50), "Back", self.back, key="back"),
        ]
        if self.tab == "stories":
            self.buttons = [b for b in self.buttons if b.key not in ("prev", "next")]

    def set_tab(self, tab):
        if tab != self.tab:
            self.app.audio.play(sounds.PAGE)
        self.tab = tab
        self.layout()

    def turn(self, n):
        self.page += n
        self.app.audio.play(sounds.PAGE)
        self.layout()

    def event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN and self.field.focus:
            self.write()
            return True
        return self.field.event(e)

    def typing(self):
        return self.field.focus

    def draw(self, surf):
        from datetime import date

        from ..people import PEOPLE
        background(surf)
        r = pygame.Rect(30, 80, W - 60, H - 250)
        w.panel(surf, r, (250, 244, 226))
        y = r.y + 16
        if self.tab == "diary":
            entries = self.g.diary[self.page * self.PER_PAGE:(self.page + 1) * self.PER_PAGE]
            for e in entries:
                d = date.fromisoformat(e.day)
                w.text(surf, f"{d:%b} {d.day}, {d.year}", (r.x + 20, y), 16, w.ACCENT, bold=True)
                h = w.text(surf, e.text, (r.x + 170, y), 17, (40, 60, 120) if e.mine else w.INK,
                           width=r.w - 200)
                y += max(h, 22) + 8
                if y > r.bottom - 30:
                    break
        else:
            if not self.g.stories:
                w.text(surf, "No stories yet. Talk to people in the places you visit!",
                       (r.x + 20, y), 20, w.MUTED)
            for key in self.g.stories:
                p = PEOPLE[key]
                w.text(surf, f"{p.name}, {world.PLACES[p.place].name}", (r.x + 20, y), 17,
                       w.ACCENT, bold=True)
                y += 24
                y += w.text(surf, p.story, (r.x + 40, y), 15, width=r.w - 70) + 10
                if y > r.bottom - 40:
                    w.text(surf, "(more in the saved text file)", (r.x + 20, y), 15, w.MUTED)
                    break
        w.text(surf, "Write your own words, then click 'Write it in the diary':",
               (40, H - 158), 16, w.MUTED)
        self.field.draw(surf)


# ---- the end ----------------------------------------------------------------------------
class EndScreen(Screen):
    def layout(self):
        self.buttons = [
            w.Button((40, H - 80, 220, 50), "Read the diary", lambda: self.app.set_screen(
                DiaryScreen(self.app, back=lambda: self.app.set_screen(EndScreen(self.app)))),
                key="diary"),
            w.Button((280, H - 80, 300, 50), "Save diary as a text file", self.export,
                     key="export"),
            w.Button((W - 260, H - 80, 220, 50), "Back to the start",
                     lambda: self.app.set_screen(TitleScreen(self.app)), key="title"),
        ]

    def export(self):
        path = self.app.export_diary()
        self.app.popup("Diary saved", f"Your diary was saved as a text file:\n{path}")

    def draw(self, surf):
        g = self.g
        background(surf)
        s = engine.score(g)
        head = {"won": "You reached the Klondike!", "home": "Home again",
                "lost": "The end of the trail"}[g.over]
        w.text(surf, head, (W // 2, 50), 44, w.ACCENT, bold=True, center=True)
        r = pygame.Rect(140, 130, W - 280, 420)
        w.panel(surf, r)
        y = r.y + 24
        y += w.text(surf, g.ending, (r.x + 30, y), 22, width=r.w - 60, line_gap=8) + 20
        rows = []
        if g.over == "won":
            rows += [("Money and gold", f"${s['wealth']:,}"),
                     ("Travellers who made it", f"{s['living']} of {len(g.party)}")]
        rows.append(("Stories collected", str(s["stories"])))
        if s["route"]:
            rows.append(("Your route", f"{s['route']} (score x{s['bonus']})"))
        rows.append(("Days on the journey", str((g.day - g.started).days)))
        rows.append(("SCORE", f"{s['total']:,}"))
        for label, value in rows:
            bold = label == "SCORE"
            w.text(surf, label, (r.x + 60, y), 22, bold=bold)
            w.text(surf, value, (r.x + 520, y), 22, w.ACCENT if bold else w.INK, bold=bold)
            y += 36
        if g.graves:
            names = ", ".join(gr.name for gr in g.graves)
            y += 8 + w.text(surf, f"In memory of {names}.", (r.x + 60, y + 8), 18, w.MUTED,
                            width=r.w - 120)
        if g.flag("kitten"):
            w.text(surf, "And you still have your kitten.", (r.x + 60, y + 8), 18, w.MUTED)
        for i, person in enumerate(g.party):            # the party's faces
            box = pygame.Rect(r.right - 150 + (i % 2) * 68, r.y + 24 + (i // 2) * 86, 60, 75)
            pictures.framed(surf, person.portrait, box)
            if not person.alive:                         # remembered, softly
                veil = pygame.Surface(box.size, pygame.SRCALPHA)
                veil.fill((246, 236, 212, 150))
                surf.blit(veil, box)


def export_path(g) -> Path:
    name = "".join(c for c in g.leader.name if c.isalnum() or c in " -_").strip() or "diary"
    return Path.home() / f"Klondike Bound diary - {name}.txt"


def write_diary(g) -> Path:
    p = export_path(g)
    p.write_text(diary_text(g), encoding="utf-8")
    return p
