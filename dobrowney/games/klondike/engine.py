"""The rules. Every function takes the Game and changes it; none of them draw anything.

The screens call these and show the Messages they return. A Message with choices
also sets `game.pending`; the screen must then call `choose()` before anything else.
"""
from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, field
from datetime import timedelta

from dobrowney.core import fishing, hunting, rapids

from . import business, events, goldfields, portraits, professions, train, voices, wages, world
from .people import PEOPLE, people_at
from .state import FOOD_PER_DAY, Game, Grave, Person

PACE_FACTOR = {"slow": 0.7, "steady": 1.0, "grueling": 1.3}
PILOT_PRICE = 25
PORTAGE_DAYS = (2, 3)
# how far a day really goes, compared with a usual day (weather, the trail, the current)
DAY_RANGE = {"paid": (0.85, 1.1), "boat": (0.75, 1.25), "foot": (0.75, 1.25)}
HEALTH_WOBBLE = 2            # each traveller's health moves up to this much either way
PRICE_WOBBLE = 0.10          # store prices vary this much from place to place, day to day
TELEGRAPH_PRICE = 5
SUMMIT_FOOD_PRICE = 0.30     # a trader at the summit sells food, dearly
KITTEN_PRICE = 5
SCURVY_AFTER = 100           # days without fresh food
WAGE_PER_DAY = 8.0


@dataclass
class Message:
    title: str
    text: str
    choices: list[tuple[str, str]] = field(default_factory=list)   # (key, label)
    grave: int | None = None      # someone died: their index in game.graves
    voice: str = ""               # a clip of someone saying the quoted words (voices.py)
    portrait: str = ""            # their picture (portraits.py)


class Refused(Exception):
    """The player asked for something the rules don't allow; str() says why."""


# ---- shopping ------------------------------------------------------------------
def here(g: Game) -> world.Place:
    if g.place is None:
        raise Refused("You are on the trail, not in a town.")
    return world.PLACES[g.place]


def price_wobble(g: Game) -> float:
    """Prices are a little different each day at each store (the same all day long).
    Winnipeg's outfitters keep their list prices; Dawson has its own big swings."""
    if g.place in ("winnipeg", "dawson"):
        return 1.0
    h = hashlib.sha1(f"{g.place}{g.day.isoformat()}".encode()).digest()[0] / 255
    return round(1 - PRICE_WOBBLE + 2 * PRICE_WOBBLE * h, 3)


def prices(g: Game) -> dict[str, float]:
    p = here(g)
    if not p.price_factor:
        return {}
    k = price_wobble(g)
    return {key: round(world.shop_price(it, p) * k, 2) for key, it in world.ITEMS.items()}


def cart_cost(g: Game, cart: dict[str, int]) -> float:
    """Cart holds units to buy (negative = sell back, only at the price paid here)."""
    pr = prices(g)
    return round(sum(pr[k] * n for k, n in cart.items()), 2)


def checkout(g: Game, cart: dict[str, int]) -> None:
    pr = prices(g)
    if not pr:
        raise Refused("There is no shop here.")
    for k, n in cart.items():
        if k not in pr:
            raise Refused(f"Nobody sells {k} here.")
        if g.supplies[k] + n < 0:
            raise Refused(f"You don't have that much {world.ITEMS[k].name.lower()}.")
    cost = cart_cost(g, cart)
    if cost > g.money + 1e-9:
        raise Refused(f"That costs ${cost:,.2f} but you only have ${g.money:,.2f}.")
    bought = []
    for k, n in cart.items():
        if n:
            g.supplies[k] += n
            it = world.ITEMS[k]
            unit = it.unit if it.unit == "lb" or abs(n) == 1 else it.unit + "s"
            bought.append(f"{n:,} {unit} of {it.name.lower()}" if it.unit == "lb"
                          else f"{n} {unit} ({it.name.lower()})")
    g.money = round(g.money - cost, 2)
    if bought and cost > 0:
        g.write(f"At {here(g).name} we bought {', '.join(bought)} for ${cost:,.2f}.")
    g.days_since_fresh = 0


# ---- travel ----------------------------------------------------------------------
def fare(g: Game, leg: world.Leg) -> float:
    if leg.mode not in world.PAID_MODES:
        return 0.0
    return round(world.FARE_PER_PERSON[leg.mode] * leg.km * len(g.living), 2)


PACKER_CARRIES = 1.25           # a packer shows everyone how to carry more
BANKER_CARRIES = 0.5


def carry_capacity(g: Game) -> float:
    able = sum(BANKER_CARRIES if p.profession == "banker" else 1
               for p in g.living if p.health >= 30 and not p.sick)
    each = world.PERSON_CARRIES * (PACKER_CARRIES if professions.has(g, "packer") else 1)
    return able * each + g.supplies["horses"] * world.HORSE_CARRIES


def trips(g: Game) -> int:
    """Times the party walks each stretch to move the whole outfit (relaying)."""
    if g.flag("packers"):
        return 1
    cap = carry_capacity(g)
    if cap <= 0:
        return 99
    return max(1, math.ceil(g.load_lb() / cap))


def food_factor(g: Game) -> float:
    """A cook makes the food go further."""
    return 0.9 if professions.has(g, "cook") else 1.0


def hunter_extra(g: Game, lb: int) -> int:
    return int(lb * (HUNTER_BONUS - 1) * 0.6) if professions.has(g, "hunter") else 0


def mode_now(g: Game, leg: world.Leg) -> str | None:
    """How this leg is travelled today: boat legs become walks on the ice in mid-winter,
    and can't be travelled at all while the ice forms or breaks up (None)."""
    if leg.mode in (world.BOAT, world.UPRIVER) and not world.water_open(g.day):
        return world.TRAIL if world.ice_road(g.day) else None
    if leg.mode == world.RIVERBOAT and not world.water_open(g.day):
        return None
    return leg.mode


def speed_km(g: Game, leg: world.Leg) -> float:
    pace = PACE_FACTOR[g.pace]
    mode = mode_now(g, leg) or leg.mode
    if mode in world.PAID_MODES:
        return world.KM_PER_DAY[mode]
    if mode in (world.BOAT, world.UPRIVER):
        return world.KM_PER_DAY[mode] * (0.8 + 0.2 * pace)
    walk = world.WALK_KM_PER_DAY * pace * leg.rough
    if mode == world.PASS:
        walk *= world.PASS_FACTOR
    if world.is_winter(g.day):
        walk *= world.WINTER_TRAIL_FACTOR
    if any(p.health < 30 or p.sick for p in g.living):
        walk *= 0.8
    # Relaying: walk each stretch several times. Real parties took months over the
    # Chilkoot; this is gentler so the game keeps moving.
    return walk / (1 + 0.5 * (trips(g) - 1))


def activity_of(mode: str) -> str:
    return "paid" if mode in world.PAID_MODES else (
        "boat" if mode in (world.BOAT, world.UPRIVER) else "foot")


def estimate_days(g: Game, leg: world.Leg) -> int:
    return max(1, math.ceil((leg.km - (g.km_done if g.leg == (leg.start, leg.end) else 0))
                            / max(speed_km(g, leg), 0.1)))


def estimate_range(g: Game, leg: world.Leg) -> tuple[int, int]:
    """The fewest and the most days it may take: good days go further than bad ones."""
    left = leg.km - (g.km_done if g.leg == (leg.start, leg.end) else 0)
    lo, hi = DAY_RANGE[activity_of(mode_now(g, leg) or leg.mode)]
    v = max(speed_km(g, leg), 0.1)
    return max(1, math.ceil(left / (v * hi))), max(1, math.ceil(left / (v * lo)))


@dataclass
class Departure:
    leg: world.Leg
    ok: bool
    why: str = ""
    fare: float = 0.0
    days: int = 0
    days_lo: int = 0
    days_hi: int = 0


def departures(g: Game) -> list[Departure]:
    out = []
    for leg in world.legs_from(g.place or ""):
        why = departure_problem(g, leg)
        out.append(Departure(leg, not why, why, fare(g, leg), estimate_days(g, leg),
                             *estimate_range(g, leg)))
    return out


def departure_problem(g: Game, leg: world.Leg) -> str:
    mode = mode_now(g, leg)
    if mode is None:
        return ("The ice isn't safe: wait for December to walk on it, or late May "
                "for open water.")
    if mode in (world.BOAT, world.UPRIVER) and not g.boat:
        return "You need a boat."
    if fare(g, leg) > g.money:
        return f"The fare is ${fare(g, leg):,.2f}."
    return ""


def depart(g: Game, to: str) -> list[Message]:
    if g.pending:
        raise Refused("Decide first.")
    leg = next((l for l in world.legs_from(g.place or "") if l.end == to), None)
    if leg is None:
        raise Refused("You can't go that way from here.")
    why = departure_problem(g, leg)
    if why:
        raise Refused(why)
    msgs = []
    cost = fare(g, leg)
    if cost:
        g.money = round(g.money - cost, 2)
    mode = mode_now(g, leg)
    horses = g.supplies["horses"]
    if horses and (mode in (world.BOAT, world.UPRIVER) or leg.end == "chilkoot"):
        price = round(world.ITEMS["horses"].price * 0.4 * horses, 2)
        g.supplies["horses"] = 0
        g.money = round(g.money + price, 2)
        why = ("Horses can't climb the Golden Stairs" if leg.end == "chilkoot"
               else "Horses can't ride in our boat")
        text = f"{why}, so we sold our {horses} horse{'s' * (horses > 1)} for ${price:,.2f}."
        g.write(text)
        msgs.append(Message("Goodbye, horses", text))
    if g.boat and leg.mode in world.FOOT_MODES:   # (walking on river ice: drag it along)
        g.boat = False
        g.write("We left our boat behind and set off on foot.")
    how = "on foot over the river ice" if mode != leg.mode else world.MODE_WORDS[leg.mode]
    g.write(f"Left {world.PLACES[leg.start].name} {how} for "
            f"{world.PLACES[leg.end].name}." + (f" The fare was ${cost:,.2f}." if cost else ""))
    g.place, g.leg, g.km_done = None, (leg.start, leg.end), 0.0
    return msgs


def travel_day(g: Game, rng: random.Random) -> list[Message]:
    """Travel one day along the current leg."""
    leg = g.current_leg()
    if leg is None or g.pending or g.over:
        raise Refused("You aren't travelling.")
    mode = mode_now(g, leg)
    if mode is None:
        g.pending = "frozen"
        return [_frozen_message()]
    activity = activity_of(mode)
    luck = rng.uniform(*DAY_RANGE[activity])        # weather, the trail, the current
    km = speed_km(g, leg) * luck
    if world.is_winter(g.day):
        g.weather = "snow" if luck < 0.95 else "clear"
    else:
        g.weather = "rain" if luck < 0.85 else "clear"
    if (luck < 0.85 or luck > 1.18) and rng.random() < 0.35:
        g.write(weather_note(g, mode, luck > 1, rng))
    msgs = []
    ev = events.roll(g, rng, activity, leg)
    if ev:
        msgs.append(Message(ev.title, ev.text, ev.choices, voice=ev.voice,
                            portrait=ev.portrait))
        if ev.choices:
            g.pending = ev.key
        if ev.lose_day or ev.choices:   # stop to deal with it; no arriving today
            km = 0
    tev = train.on_board(g, rng, leg)                # the conductor, the window, a con man
    if tev:
        msgs.append(Message(tev.title, tev.text, tev.choices, voice=tev.voice,
                            portrait=tev.portrait))
        if tev.choices:
            g.pending = tev.key
    msgs += pass_day(g, rng, activity, leg)
    if g.over:
        return msgs
    g.km_done = min(leg.km, g.km_done + km)
    if g.km_done >= leg.km:
        msgs += arrive(g, rng)
    elif mode_now(g, leg) is None and not g.pending:
        g.pending = "frozen"
        msgs.append(_frozen_message())
    return msgs


WEATHER = {   # (mode, good day?, winter?) -> what the diary says now and then
    ("foot", True, False): ["A fine, dry day. We made good time.",
                            "Cool and clear: a good day for walking."],
    ("foot", False, False): ["Rain all day, and the trail turned to mud.",
                             "Mosquitoes and deep moss made it slow going.",
                             "We lost the trail twice and had to go back."],
    ("foot", True, True): ["Hard, crisp snow and no wind. We went far today."],
    ("foot", False, True): ["A blizzard today: we could hardly see the trail.",
                            "Deep new snow. We took turns breaking the trail."],
    ("boat", True, False): ["The current was strong and the wind was behind us. A good day "
                            "on the water!"],
    ("boat", False, False): ["A headwind on the water: we rowed hard all day and got nowhere "
                             "much.", "Rain and fog on the water. We went carefully."],
    ("train", False, False): ["The train waited for hours for a freight on the line."],
    ("steamer", False, False): ["Rough seas today. Half the passengers were seasick."],
    ("riverboat", False, False): ["We ran onto a sandbar and waited to float off."],
}


def weather_note(g: Game, mode: str, good: bool, rng: random.Random) -> str:
    kind = mode if mode in world.PAID_MODES else activity_of(mode)
    winter = world.is_winter(g.day) and kind == "foot"
    lines = WEATHER.get((kind, good, winter)) or WEATHER.get((kind, good, False)) or \
        WEATHER[("foot", good, False)]
    return rng.choice(lines)


def _frozen_message() -> Message:
    return Message("Ice on the river",
                   "The river ice isn't safe: too thin to walk on, too thick for a boat. "
                   "We have to stop and build a cabin until it's safe to go on.",
                   [("camp", "Build a cabin")])


def pass_day(g: Game, rng: random.Random, activity: str, leg: world.Leg | None = None) -> list[Message]:
    """One day goes by: eat, get healthier or weaker, maybe lose a horse."""
    msgs = []
    living = g.living
    need = FOOD_PER_DAY[g.rations] * len(living) * food_factor(g)
    starving = g.supplies["food"] < need
    g.supplies["food"] = max(0, int(round(g.supplies["food"] - need)))
    if starving and not g.flag("told_no_food"):
        g.flags.append("told_no_food")
        msgs.append(Message("Out of food!", "We have run out of food. We need to hunt, "
                            "fish or reach a trading post soon."))
    if not starving and "told_no_food" in g.flags:
        g.flags.remove("told_no_food")
    g.days_since_fresh += 1
    doctor = professions.has(g, "doctor")
    if g.days_since_fresh > SCURVY_AFTER and g.supplies["medicine"] > 0:
        if not doctor or rng.random() < 0.5:            # a doctor makes it last twice as long
            g.supplies["medicine"] -= 1
        g.days_since_fresh = SCURVY_AFTER // 2
        g.write("We are tired and our gums are sore: the start of scurvy. We used a "
                "medicine kit's lime juice.")
    winter = world.is_winter(g.day)
    warm = g.supplies["clothing"] >= len(living)
    for p in living:
        d = {"filling": 2, "meager": 0, "bare": -2}[g.rations]
        if starving:
            d = -8
        if activity == "foot":
            d += {"slow": 0, "steady": -1, "grueling": -3}[g.pace]
            d -= 1 if p.profession == "banker" else 0         # not used to walking
        elif activity == "boat":
            d += -1 if g.pace == "grueling" else 0
        elif activity == "rest":
            d += 3 + (1 if p.age == "young" else 0)          # the young bounce back
        elif activity == "camp":
            d += 1
        if winter and activity in ("foot", "boat", "rest"):
            d += -1 if warm else -5
        elif winter and activity == "camp" and not warm:
            d -= 2
        if g.days_since_fresh > SCURVY_AFTER:
            d -= 2
        d += rng.randint(-HEALTH_WOBBLE, HEALTH_WOBBLE)     # good days and bad days
        if p.sick:
            d -= 2
            chance = 0.25 if activity in ("rest", "camp") else 0.12
            if g.supplies["medicine"]:
                chance += 0.15
            if doctor:
                chance += 0.2
            if rng.random() < chance:
                p.sick = False
                if g.supplies["medicine"] and (not doctor or rng.random() < 0.5):
                    g.supplies["medicine"] -= 1
                g.write(f"{p.name} is feeling better.")
        p.health = max(0, min(100, p.health + d))
        if not p.alive:
            msgs.append(bury(g, p.name))
    if leg and g.supplies["horses"] and activity == "foot":
        risk = 0.06 if leg.start in ("skagway", "white_pass") else (
            0.02 if leg.start in ("ashcroft", "quesnel", "hazelton", "fort_st_john", "fort_nelson") else 0.005)
        if rng.random() < risk:
            g.supplies["horses"] -= 1
            text = ("One of our horses slipped on the rocks and died. People call "
                    "this the Dead Horse Trail." if leg.start in ("skagway", "white_pass")
                    else "One of our horses died. There was too little grass to eat.")
            g.write(text)
            msgs.append(Message("A horse is lost", text))
    g.day += timedelta(days=1)
    check_over(g)
    return msgs


def bury(g: Game, name: str) -> Message:
    """Someone has died: a grave where the party is, a line in the diary."""
    if g.place:
        p = world.PLACES[g.place]
        where, lat, lon = p.name, p.lat, p.lon
    else:
        leg = g.current_leg()
        a, b = world.PLACES[leg.start], world.PLACES[leg.end]
        t = g.km_done / leg.km
        where = f"on the trail to {b.name}"
        lat, lon = a.lat + (b.lat - a.lat) * t, a.lon + (b.lon - a.lon) * t
    g.graves.append(Grave(name, g.day.isoformat(), where, round(lat, 3), round(lon, 3)))
    text = (f"{name} has died. We buried our friend {where if g.place is None else 'at ' + where}"
            f", under a stone with their name on it. We will always remember them.")
    g.write(text)
    return Message("Sad news", text, grave=len(g.graves) - 1)


EPITAPH_LIMIT = 40


def carve(g: Game, grave: int, words: str) -> None:
    """The player's own words for the stone (optional)."""
    words = " ".join(words.split())[:EPITAPH_LIMIT]
    if not words:
        return
    gr = g.graves[grave]
    gr.words = words
    g.write(f"On {gr.name}'s stone we wrote: \"{words}\"", mine=True)


def check_over(g: Game) -> None:
    if g.over:
        return
    if not g.living:
        g.over = "lost"
        g.ending = ("Everyone in the party has died. Life on the gold creeks was too hard."
                    if g.mine or g.work or g.shop else
                    "Everyone in the party has died. The trail to the Klondike was too hard.")
        g.write(g.ending)
    elif g.day > world.latest_date() and not (g.mine or g.work or g.shop):   # (in Dawson)
        g.over = "lost"
        g.ending = ("Another winter is coming, and we still haven't reached Dawson. The "
                    "gold rush is over: we'll go home with our stories instead.")
        g.write(g.ending)


def arrive(g: Game, rng: random.Random) -> list[Message]:
    leg = g.current_leg()
    assert leg
    p = world.PLACES[leg.end]
    g.place, g.leg, g.km_done = p.key, None, 0.0
    if p.key not in g.visited:
        g.visited.append(p.key)
        reporter = next((t for t in g.living if t.profession == "reporter"), None)
        if reporter:
            g.write(f"{reporter.name} wrote a story about {p.name} to send to a newspaper "
                    "back home.")
    if "packers" in g.flags and p.key == "bennett":
        g.flags.remove("packers")
    g.write(f"Arrived at {p.name}.")
    if p.price_factor:
        g.days_since_fresh = 0
    msgs = [Message(p.name, p.blurb)]
    if p.mounties_check:
        need = world.FOOD_FOR_THE_MOUNTIES * len(g.living)
        if g.supplies["food"] >= need:
            g.write("The Mounties checked our outfit and let us into Canada.")
            msgs.append(Message("The Mounties", "The North-West Mounted Police check "
                                f"your outfit: {g.supplies['food']:,} lb of food. "
                                f"'{voices.words('mounties_ok')}'",
                                voice=voices.line("mounties_ok"),
                                portrait=portraits.SPEAKERS["mountie"]))
        else:
            g.pending = "mounties"
            short = need - g.supplies["food"]
            cost = round(short * SUMMIT_FOOD_PRICE, 2)
            choices = [("buy", f"Buy {short:,} lb from a trader here (${cost:,.2f})")] \
                if g.money >= cost else []
            choices += [("back", "Go back down and buy more food"),
                        ("home", "Give up and go home")]
            msgs.append(Message(
                "The Mounties stop you",
                f"'{voices.words('mounties_stop')}' You need {need:,} lb of food and you "
                f"have {g.supplies['food']:,} lb.", choices, voice=voices.line("mounties_stop"),
                portrait=portraits.SPEAKERS["mountie"]))
    if p.rapids:
        g.pending = "rapids"
        choices = [("pilot", f"Hire a pilot (${PILOT_PRICE})")] if p.key == "miles_canyon" else []
        choices += rapids_choices()
        msgs.append(Message(f"{p.name}!", "How will you get past the rapids?", choices))
    if p.key == "dawson":
        g.pending = "dawson"
        g.write("We made it to Dawson City!")
        msgs.append(Message("Dawson City!", dawson_intro(g), dawson_choices(g)))
    return msgs


# ---- things to do at a place ----------------------------------------------------
@dataclass
class Action:
    key: str
    label: str
    ok: bool = True
    why: str = ""


def actions(g: Game) -> list[Action]:
    if g.pending or g.over:
        return []
    if g.place is None:
        leg = g.current_leg()
        if leg is None or leg.mode in world.PAID_MODES:
            return []
        acts = [Action("rest", "Rest for a day"), Action("hunt", "Hunt and fish")]
        if mode_now(g, leg) is None:
            acts.append(Action("camp", "Build a winter cabin"))
        return acts
    p = here(g)
    acts = []
    if p.price_factor:
        acts.append(Action("shop", "Visit the store"))
    if people_at(p.key) or professions.companions_at(p.key) or any(t.companion for t in g.living):
        acts.append(Action("talk", "Talk to people"))
    if world.can_build_boat(p.key) and not g.boat:
        lo, hi = world.BOAT_BUILD_DAYS
        if professions.has(g, "carpenter"):
            lo, hi = math.ceil(lo / 2), math.ceil(hi / 2)
        acts.append(Action("build", f"Build a boat ({lo} to {hi} days)",
                           g.supplies["tools"] > 0, "You need tools."))
    if p.sells_boats and not g.boat:
        acts.append(Action("buy_boat", f"Buy a boat (${world.BOAT_PRICE:.0f})",
                           g.money >= world.BOAT_PRICE, "Not enough money."))
    if p.packers and not g.flag("packers"):
        cost = packer_cost(g)
        acts.append(Action("packers", f"Hire packers (${cost:,.0f})",
                           g.money >= cost, "Not enough money."))
    if p.key == train.GUIDE_PLACE and not g.flag("guide"):
        why = train.can_buy_guide(g)
        acts.append(Action("guide", f"Buy a guidebook (${train.GUIDE_PRICE})",
                           not why, why))
    if p.key == "skagway" and not g.flag("telegraph"):
        acts.append(Action("telegraph", f"Send a telegram (${TELEGRAPH_PRICE})",
                           g.money >= TELEGRAPH_PRICE, "Not enough money."))
    if any(mode_now(g, d.leg) is None for d in departures(g)):
        acts.append(Action("camp", "Build a winter cabin"))
    acts.append(Action("rest", "Rest for a day"))
    if p.kind not in ("city",):
        acts.append(Action("hunt", "Hunt and fish"))
    return acts


def food_for_climb(g: Game, leg: world.Leg) -> int:
    """Food to carry from the bottom so the Mounties at the top are happy."""
    days = estimate_days(g, leg)
    eaten = FOOD_PER_DAY[g.rations] * len(g.living) * days
    return int(world.FOOD_FOR_THE_MOUNTIES * len(g.living) + eaten)


def packer_cost(g: Game) -> float:
    return round(g.load_lb() * world.PACKER_PRICE_PER_LB, 2)


def do(g: Game, key: str, rng: random.Random) -> list[Message]:
    """Do one of actions(); shopping and talking have their own functions."""
    act = next((a for a in actions(g) if a.key == key), None)
    if act is None:
        raise Refused("You can't do that here.")
    if not act.ok:
        raise Refused(act.why)
    if key == "rest":
        g.write("We rested for a day.")
        return pass_day(g, rng, "rest")
    if key == "hunt":
        return hunt(g, rng)
    if key == "build":
        msgs = []
        days = rng.randint(*world.BOAT_BUILD_DAYS)
        if professions.has(g, "carpenter"):
            days = math.ceil(days / 2)                     # a carpenter knows how
        for _ in range(days):
            msgs += pass_day(g, rng, "rest")
            if g.over:
                return msgs
        g.boat = True
        g.write("We cut trees, sawed them into planks and built our own boat. It "
                "leaks a little, but it floats!")
        return msgs + [Message("A boat!", f"After {days} days of sawing and hammering, "
                               "your boat is ready.")]
    if key == "buy_boat":
        g.money = round(g.money - world.BOAT_PRICE, 2)
        g.boat = True
        g.write(f"We bought a boat for ${world.BOAT_PRICE:.0f}.")
        return [Message("A boat!", "You bought a sturdy boat.")]
    if key == "packers":
        cost = packer_cost(g)
        g.money = round(g.money - cost, 2)
        g.flags.append("packers")
        g.write(f"We hired packers to carry our outfit to Lake Bennett for ${cost:,.2f}.")
        return [Message("Packers hired", "The packers will carry your outfit over the "
                        "pass. You only have to carry yourselves!")]
    if key == "guide":
        return _evs(train.buy_guide(g, rng))
    if key == "telegraph":
        g.money -= TELEGRAPH_PRICE
        g.flags.append("telegraph")
        text = ("We paid $5 to send a telegram home. Later we found out the telegraph "
                "wire went into the wall and stopped there: there is no telegraph line "
                "to Skagway at all! The office belongs to Soapy Smith's gang.")
        g.write(text)
        return [Message("A telegram home", text)]
    if key == "camp":
        return winter_camp(g, rng)
    raise Refused("You can't do that here.")


def hunt(g: Game, rng: random.Random) -> list[Message]:
    summer = g.day.month in (5, 6, 7, 8, 9)
    lb = rng.randint(0, 60 if summer else 35)
    if g.flag("dog"):
        lb = int(lb * 1.5)
    if professions.has(g, "hunter"):
        lb = int(lb * HUNTER_BONUS)
    msgs = pass_day(g, rng, "rest")
    if g.over:
        return msgs
    g.supplies["food"] += lb
    if lb:
        g.days_since_fresh = 0
        text = f"We hunted and fished all day and brought back {lb} lb of fresh food."
    else:
        text = "We hunted and fished all day but caught nothing."
    g.write(text)
    return msgs + [Message("Hunting and fishing", text)]


CARRY_PER_HUNTER = 100          # lb of meat each healthy traveller can carry back
HUNTER_BONUS = 1.4              # a hunter in the party: more food from a day of hunting
FRIGHT_HEALTH = 8


def hunt_habitat(g: Game) -> str:
    """What the land is like where the party is: which animals live there."""
    leg = g.current_leg()
    keys = [leg.start, leg.end] if leg else [g.place]
    lat = sum(world.PLACES[k].lat for k in keys) / len(keys)
    lon = sum(world.PLACES[k].lon for k in keys) / len(keys)
    if (leg and leg.mode == world.PASS) or any(world.PLACES[k].kind == "summit" for k in keys):
        return "mountains"
    if lat >= 64.5:
        return "tundra"
    if lon > -116 and lat < 56:
        return "prairie"
    if lon > -126 and lat < 53:                      # the Rockies and the Cariboo
        return "mountains"
    return "forest"


def hunt_setup(g: Game) -> hunting.Setup:
    able = [p for p in g.living if p.health >= 30 and not p.sick] or g.living[:1]
    return hunting.Setup(hunt_habitat(g), winter=world.is_winter(g.day),
                         bullets=g.supplies["ammo"], carry_lb=CARRY_PER_HUNTER * len(able))


def can_hunt_yourself(g: Game) -> bool:
    return g.supplies["ammo"] > 0


def hunted(g: Game, rng: random.Random, r: hunting.Result) -> list[Message]:
    """A day of hunting with the mini-game is over: bring the meat back, use the bullets."""
    if g.pending or g.over:
        raise Refused("Not now.")
    g.supplies["ammo"] = max(0, g.supplies["ammo"] - r.bullets_used)
    msgs = pass_day(g, rng, "rest")
    if g.over:
        return msgs
    extra = hunter_extra(g, r.carried_lb)
    g.supplies["food"] += r.carried_lb + extra
    if r.carried_lb:
        g.days_since_fresh = 0
        text = f"We went hunting and got {r.words()}. We carried {r.carried_lb} lb of meat back to camp."
        if extra:
            text += f" Our hunter dried and smoked it so well that we have {extra} lb more."
    else:
        text = "We went hunting but came back with nothing."
    if r.wasted_lb and not r.fright:
        text += f" {r.wasted_lb} lb was too much to carry, and we had to leave it."
    if r.fright:
        who = rng.choice(g.living)
        who.health = max(1, who.health - FRIGHT_HEALTH)
        text += (f" A {hunting.SPECIES[r.fright].name} ran at us! Everyone got away, but "
                 f"{who.name} got a terrible fright and scraped a knee running.")
    g.write(text)
    return msgs


# ---- fishing yourself (the mini-game) ------------------------------------------------------
BASIN = {   # which waters each place is on
    **dict.fromkeys(["vancouver", "skagway", "dyea", "wrangell", "telegraph_creek", "ashcroft",
                     "quesnel", "hazelton"], "pacific"),
    **dict.fromkeys(["bennett", "miles_canyon", "hootalinqua", "five_finger", "fort_selkirk",
                     "stewart_river", "dawson", "teslin", "pelly_banks"], "yukon"),
    **dict.fromkeys(["athabasca_landing", "fort_smith", "fort_simpson", "fort_mcpherson",
                     "wind_river", "peace_river", "fort_st_john", "fort_nelson"], "mackenzie"),
    **dict.fromkeys(["winnipeg", "brandon", "regina", "medicine_hat", "calgary", "edmonton"],
                    "prairie"),
    **dict.fromkeys(["white_pass", "chilkoot"], ""),                    # no water up there
}
LAKES = {"bennett", "teslin"}
LAKE_LEGS = {("bennett", "miles_canyon"), ("miles_canyon", "hootalinqua"),
             ("teslin", "hootalinqua"), ("fort_smith", "fort_simpson")}
FISH = {
    "pacific": [("salmon", 4), ("trout", 3)],
    "yukon": [("grayling", 4), ("whitefish", 3), ("trout", 2), ("pike", 2), ("salmon", 3)],
    "mackenzie": [("whitefish", 4), ("pike", 3), ("grayling", 3), ("trout", 2)],
    "prairie": [("pike", 3), ("trout", 3), ("whitefish", 2)],
}
SALMON_MONTHS = {"pacific": (6, 7, 8, 9, 10), "yukon": (7, 8, 9)}


def fish_water(g: Game) -> tuple[str, bool]:
    """(which basin, a lake?) where the party is; basin "" means no fishing here."""
    leg = g.current_leg()
    if leg:
        if leg.mode == world.PASS:
            return "", False
        return BASIN[leg.end] or BASIN[leg.start], (leg.start, leg.end) in LAKE_LEGS
    return BASIN[g.place], g.place in LAKES


def can_fish_yourself(g: Game) -> bool:
    return bool(fish_water(g)[0])


def fish_setup(g: Game) -> fishing.Setup:
    basin, lake = fish_water(g)
    winter = world.is_winter(g.day)
    fish = []
    for key, n in FISH.get(basin, []):
        if key == "salmon" and (lake or winter or g.day.month not in SALMON_MONTHS.get(basin, ())):
            continue                                  # salmon only in their run, in rivers
        if lake and key in ("pike", "trout"):
            n += 2                                    # lakes: more pike and trout,
        if lake and key == "grayling":
            n = max(1, n - 2)                         # fewer grayling
        fish.append((key, n))
    able = [p for p in g.living if p.health >= 30 and not p.sick] or g.living[:1]
    return fishing.Setup(fish, land=hunt_habitat(g), lake=lake, winter=winter,
                         carry_lb=CARRY_PER_HUNTER * len(able))


def red_salmon(g: Game) -> bool:
    """Late in the summer, salmon turn red to spawn."""
    return g.day.month in (8, 9)


def fished(g: Game, rng: random.Random, r: fishing.Result) -> list[Message]:
    """A day of fishing with the mini-game is over: bring the fish back."""
    if g.pending or g.over:
        raise Refused("Not now.")
    msgs = pass_day(g, rng, "rest")
    if g.over:
        return msgs
    extra = hunter_extra(g, r.carried_lb)
    g.supplies["food"] += r.carried_lb + extra
    if r.carried_lb:
        g.days_since_fresh = 0                        # fresh food: no scurvy
        text = f"We went fishing and caught {r.words()}: {r.carried_lb} lb of fresh fish."
        if extra:
            text += f" Our hunter smoked it so well that we have {extra} lb more."
    else:
        text = "We fished all day but nothing would bite."
    if r.wasted_lb:
        text += f" We let {r.wasted_lb} lb go, more than we could carry."
    g.write(text)
    return msgs


def talk(g: Game, key: str) -> str:
    p = PEOPLE[key]
    if g.place != p.place:
        raise Refused("They aren't here.")
    if key not in g.stories:
        g.stories.append(key)
        g.write(f"We met {p.name}, {p.who}. Their story is in the back of this diary.")
    return p.story


# ---- companions who join in towns (#31) -------------------------------------------------
def can_recruit(g: Game, key: str) -> str:
    c = professions.COMPANIONS[key]
    if g.place != c.place:
        return "They aren't here."
    if any(p.companion == key for p in g.party):
        return "They already came with you."
    if len(g.living) >= world.MAX_PARTY:
        return f"Your party is full ({world.MAX_PARTY} travellers)."
    if c.asks == "money" and g.money < c.amount:
        return f"They want ${c.amount}, and you don't have enough."
    if c.asks == "food" and g.supplies["food"] < c.amount:
        return f"They want {c.amount} lb of food, and you don't have enough."
    return ""


def recruit(g: Game, key: str) -> list[Message]:
    why = can_recruit(g, key)
    if why:
        raise Refused(why)
    c = professions.COMPANIONS[key]
    if c.asks == "money":
        g.money = round(g.money - c.amount, 2)
    else:
        g.supplies["food"] -= c.amount
    g.party.append(Person(c.name, portrait=c.portrait, profession=c.profession, age=c.age,
                          gender=c.gender, hometown=c.hometown, companion=key))
    job = professions.PROFESSIONS[c.profession]
    g.write(f"{c.name}, a {job.name.lower()} from {c.hometown}, joined our party at "
            f"{world.PLACES[c.place].name} for {professions.price(c)}.")
    return [Message("Welcome!", f"{c.name} joins your party. A {job.name.lower()}: "
                    f"{job.perk}.", portrait=c.portrait)]


def can_part(g: Game, name: str) -> str:
    p = next((p for p in g.living if p.name == name), None)
    if p is None or not p.companion:
        return "Only companions who joined on the way can be left behind."
    if g.place is None:
        return "Not out here: wait until you reach a town."
    return ""


def part(g: Game, name: str) -> list[Message]:
    why = can_part(g, name)
    if why:
        raise Refused(why)
    p = next(p for p in g.living if p.name == name)
    g.party.remove(p)
    where = world.PLACES[g.place].name
    g.write(f"We said goodbye to {name} at {where}. Good luck, friend!")
    return [Message("Goodbye", f"{name} stays at {where}. You wave goodbye.")]


def camp_until(g: Game):
    """The day travel is possible again from here: open water, or a walkable ice road."""
    d = g.day
    legs = [g.current_leg()] if g.leg else [x.leg for x in departures(g)]
    while d < world.next_ice_out(g.day):
        probe = Game(party=g.party, day=d, boat=g.boat)
        if any(mode_now(probe, leg) for leg in legs):
            return d
        d += timedelta(days=1)
    return world.next_ice_out(g.day)


def winter_camp(g: Game, rng: random.Random) -> list[Message]:
    """Wait in a cabin until travel is possible, or until the food runs low."""
    start, end = g.day, camp_until(g)
    msgs = []
    g.write("We built a log cabin to wait until we can travel again.")
    week = FOOD_PER_DAY[g.rations] * len(g.living) * 7
    while g.day < end and not g.over:
        if g.supplies["food"] < week:
            text = ("Our food is almost gone. We have to hunt, eat less, or set off "
                    "and hope to find more.")
            g.write(text)
            return msgs + [Message("Food is running low", text)]
        msgs += [m for m in pass_day(g, rng, "camp") if m.title == "Sad news"]
    if g.over:
        return msgs
    days = (g.day - start).days
    ice = world.ice_road(g.day) and not world.water_open(g.day)
    text = (f"After {days} days in our cabin, " + (
        "the river is frozen solid. We can walk on the ice!" if ice else
        "the ice is breaking up. Spring is here, and we can travel again!"))
    g.write(text)
    return msgs + [Message("Time to go!", text)]


# ---- choices -----------------------------------------------------------------------
def choose(g: Game, choice: str, rng: random.Random) -> list[Message]:
    kind = g.pending
    if not kind:
        raise Refused("There is nothing to decide.")
    g.pending = None
    if kind == "mounties":
        return _mounties(g, choice)
    if kind == "rapids":
        return _rapids(g, choice, rng)
    if kind == "frozen":
        return winter_camp(g, rng)
    if kind == "dawson":
        return finish(g, choice, rng)
    if kind == "business":
        return _business_kind(g, choice)
    if kind == "claim_offer":
        return mine_messages(g, goldfields.answer_offer(g, choice, rng))
    if kind in train.CHOICES:
        return _evs(train.CHOICES[kind](g, choice, rng))
    if kind in events.CHOICES:
        return [Message(*events.CHOICES[kind](g, choice, rng))]
    raise Refused("Unknown choice.")


def _evs(evs: list) -> list[Message]:
    return [Message(e.title, e.text, e.choices, voice=e.voice, portrait=e.portrait) for e in evs]


def _mounties(g: Game, choice: str) -> list[Message]:
    if choice == "home":
        g.over = "home"
        g.ending = "We turned around and went home. Maybe next year!"
        g.write(g.ending)
        return [Message("Going home", g.ending)]
    if choice == "buy":
        short = world.FOOD_FOR_THE_MOUNTIES * len(g.living) - g.supplies["food"]
        cost = round(short * SUMMIT_FOOD_PRICE, 2)
        if g.money >= cost:
            g.money = round(g.money - cost, 2)
            g.supplies["food"] += short
            g.write(f"We bought {short:,} lb of food from a trader at the summit for "
                    f"${cost:,.2f}, and the Mounties let us into Canada.")
            return [Message("Into Canada", "With enough food, the Mounties wave you "
                            "through. Welcome to Canada!")]
    back = {"white_pass": "skagway", "chilkoot": "dyea"}[g.place]
    g.place = back
    g.day += timedelta(days=2)
    g.write(f"The Mounties turned us back. We walked back down to {world.PLACES[back].name} "
            "to buy more food.")
    return [Message("Back down the pass", f"You walk back to {world.PLACES[back].name}. "
                    "Buy enough food, then try again.")]


def _rapids(g: Game, choice: str, rng: random.Random) -> list[Message]:
    name = here(g).name
    if choice == "pilot" and g.money >= PILOT_PRICE:
        g.money -= PILOT_PRICE
        g.write(f"We paid a pilot ${PILOT_PRICE} to take our boat through {name}. "
                "What a ride!")
        return [Message("Safe!", "The pilot steers you through the rapids. Everyone "
                        "is soaked, but safe.")]
    if choice in ("portage", "pilot"):
        msgs = []
        for _ in range(rng.randint(*PORTAGE_DAYS)):
            msgs += pass_day(g, rng, "foot")
        g.write(f"We carried our boat and everything in it around {name}.")
        return msgs + [Message("Safe!", "It took a lot of work, but you and your "
                               "outfit are past the rapids.")]
    r = rng.random()
    if professions.has(g, "riverman"):
        r = r * 0.4                                   # a riverman reads the water
    if r < 0.65:
        return rapids_outcome(g, rng, 0, False)
    if r < 0.9:
        return rapids_outcome(g, rng, 2, False)
    return rapids_outcome(g, rng, 0, True)


def rapids_choices() -> list[tuple[str, str]]:
    return [("portage", f"Carry everything around ({PORTAGE_DAYS[0]} to {PORTAGE_DAYS[1]} days)"),
            ("steer", "Run the rapids: steer the boat yourself"),
            ("run", "Run the rapids and hope for the best (quick)")]


def rapids_setup(g: Game, rng: random.Random) -> rapids.Setup:
    """The rapids here, for the mini-game (core/rapids.py)."""
    p = here(g)
    riverman = professions.has(g, "riverman")
    return rapids.Setup(f"{p.name}" + (" and White Horse Rapids" if p.key == "miles_canyon" else ""),
                        "canyon" if p.key == "miles_canyon" else "fingers",
                        seed=rng.randrange(1_000_000),
                        hits_allowed=5 if riverman else 4, steer=1.35 if riverman else 1.0)


def ran_rapids(g: Game, rng: random.Random, result: rapids.Result) -> list[Message]:
    """The steering mini-game is over."""
    if g.pending != "rapids":
        raise Refused("Not now.")
    g.pending = None
    return rapids_outcome(g, rng, result.hits, result.wrecked)


FOOD_LOST_PER_KNOCK = 0.1


def rapids_outcome(g: Game, rng: random.Random, knocks: int, wrecked: bool) -> list[Message]:
    name = here(g).name
    if not wrecked and not knocks:
        g.write(f"We ran {name} ourselves, and made it!")
        return [Message("Whoosh!", "The boat flies through the rapids. You made it!")]
    if not wrecked:
        lost = int(g.supplies["food"] * min(0.4, FOOD_LOST_PER_KNOCK * knocks))
        g.supplies["food"] -= lost
        text = (f"Our boat hit the rocks in {name} {'once' if knocks == 1 else f'{knocks} times'}. "
                f"We got through, but lost {lost:,} lb of food.")
        g.write(text)
        return [Message("Crash!", text)]
    lost = g.supplies["food"] // 2
    g.supplies["food"] -= lost
    victim = rng.choice(g.living)
    victim.health = max(1, victim.health - 40)
    text = (f"Our boat was wrecked in {name}! {victim.name} was pulled from the water, "
            f"badly hurt. We lost {lost:,} lb of food and spent three days fixing the boat.")
    for _ in range(3):
        pass_day(g, rng, "rest")
    g.write(text)
    return [Message("Wrecked!", text)]


# ---- Dawson and the score ---------------------------------------------------------
def dawson_food_price(g: Game) -> float:
    """Food was scarce in Dawson in the winter of 1897-98, and worth a fortune."""
    return 1.0 if (g.day.year, g.day.month) < (1898, 7) else 0.25


def dawson_intro(g: Game) -> str:
    return ("Dawson City at last! The best creeks were all claimed long ago, but there "
            f"is still money to be made. Food is selling for ${dawson_food_price(g):.2f} a "
            "pound here. How will you try to strike it rich?")


def dawson_choices(g: Game) -> list[tuple[str, str]]:
    mine = "Work a gold claim" + ("" if g.supplies["tools"] else " (you need tools)")
    return [("mine", mine), ("wages", "Work for wages on someone else's claim"),
            ("business", "Open a business: a bakery, laundry, store, roadhouse or newspaper")]


def finish(g: Game, plan: str, rng: random.Random) -> list[Message]:
    if plan == "mine" and not g.supplies["tools"]:
        g.pending = "dawson"
        return [Message("No tools", "You need tools to mine. Choose something else.",
                        dawson_choices(g))]
    if plan == "mine":
        goldfields.start(g, rng)
        g.write("We walked out to the gold creeks to look for a claim of our own.")
        return [Message("The gold creeks", MINE_INTRO)]
    if plan == "wages":
        wages.start(g)
        return [Message("Work for wages", WAGES_INTRO)]
    if plan == "business":
        g.pending = "business"
        return [Message("Open a business", BUSINESS_INTRO, business.choices(g))]
    raise Refused("Choose a way to strike it rich.")


BUSINESS_INTRO = ("Miners have gold dust and nothing to spend it on but food, washing and "
                  f"news! Pick a business to run for {business.SEASON_WEEKS} weeks. Each week "
                  "you set your prices and buy stock. Charge too much and customers go "
                  "elsewhere; charge too little and you'll be busy but poor.")


def _business_kind(g: Game, choice: str) -> list[Message]:
    if choice == "back":
        g.pending = "dawson"
        return [Message("Dawson City", dawson_intro(g), dawson_choices(g))]
    report = business.start(g, choice)
    return [Message(report.title, report.text)]


def business_week(g: Game, action: str, rng: random.Random,
                  serve: float | None = None) -> list[Message]:
    """A week of the business: "open" (`serve`: the busy hour's score) or "rest"."""
    try:
        reports = business.week(g, action, rng, serve)
    except business.Refused as err:
        raise Refused(str(err))
    return mine_messages(g, reports)


def business_give_up(g: Game) -> list[Message]:
    try:
        r = business.give_up(g)
    except business.Refused as err:
        raise Refused(str(err))
    return [Message(r.title, r.text)]


def business_buy(g: Game) -> list[Message]:
    try:
        return [Message("Stock", business.buy(g))]
    except business.Refused as err:
        raise Refused(str(err))


WAGES_INTRO = (f"There's plenty of work in Dawson. For {wages.SEASON_WEEKS} weeks, pick a job "
               "each week: shovel gravel on a claim, cut firewood, carry freight or build "
               "cabins. But Dawson is a dear town: rent, and food once your own runs out, "
               "come out of your pay every week. Whatever is left at the end is yours!")


def wage_week(g: Game, job: str, rng: random.Random, stack: float | None = None) -> list[Message]:
    """A week of work for wages (`stack`: the firewood mini-game's score)."""
    try:
        reports = wages.week(g, job, rng, stack)
    except wages.Refused as err:
        raise Refused(str(err))
    return mine_messages(g, reports)


MINE_INTRO = ("Here are the gold creeks. The claims along the bottoms of the creeks were "
              "staked long ago, but claims far up the creeks and the benches on the "
              "hillsides are still open. Dig test holes to find good ground, stake a "
              f"claim (one each, ${goldfields.STAKE_FEE}), then work it for "
              f"{goldfields.SEASON_WEEKS} weeks.")


def mine_messages(g: Game, reports: list) -> list[Message]:
    """The gold claim's news as pop-ups (and a grave for anyone who died)."""
    out = []
    for r in reports:
        if r.text:
            out.append(Message(r.title, r.text, r.choices or []))
        out += [bury(g, name) for name in r.died or []]
    check_over(g)
    return out


def mine_test(g: Game, cid: str, rng: random.Random) -> tuple[int, list[Message]]:
    try:
        sample, died = goldfields.dig_test(g, cid, rng)
    except goldfields.Refused as err:
        raise Refused(str(err))
    return sample, mine_messages(g, [goldfields.Report("", "", died=died)] if died else [])


def mine_do(g: Game, what: str, cid: str | None, rng: random.Random) -> list[Message]:
    """'stake' or 'start' a claim, or a week's work ('dig', 'sluice', 'wash', ...)."""
    try:
        if what == "stake":
            reports = [goldfields.stake(g, cid, rng)]
        elif what == "start":
            reports = [goldfields.start_season(g, cid)]
        elif what == "food":
            reports = [goldfields.food_trip(g, rng)]
        elif what == "wages":                    # give up on a claim: work for wages
            if goldfields.season_on(g):
                raise Refused("You're working your own claim now.")
            g.mine = {}
            g.write("We gave up looking for a claim of our own.")
            return finish(g, "wages", rng)
        else:
            reports = goldfields.week(g, what, rng)
    except goldfields.Refused as err:
        raise Refused(str(err))
    return mine_messages(g, reports)


def score(g: Game) -> dict:
    wealth = round(g.money + g.gold)
    route = world.route_of(g.visited)
    bonus = world.ROUTES[route][1] if route else 1.0
    per_story = 150 if any(p.profession == "reporter" for p in g.party) else 100
    base = wealth + 300 * len(g.living) + per_story * len(g.stories)
    total = round(base * bonus) if g.over == "won" else per_story * len(g.stories)
    if g.over != "won":
        title = "You didn't reach the gold fields, but you collected stories."
    elif wealth >= 6000:
        title = "You struck it rich!"
    elif wealth >= 2000:
        title = "You did well in the Klondike."
    elif wealth >= 500:
        title = "You made a living."
    else:
        title = "The Klondike was a hard lesson, but you made it."
    return {"wealth": wealth, "living": len(g.living), "stories": len(g.stories),
            "route": world.ROUTES[route][0] if route else "", "bonus": bonus,
            "total": total, "title": title}
