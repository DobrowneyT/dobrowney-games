"""The train west (#9): what happens between Winnipeg and Calgary (plain Python, no pygame).

The railway stops at Brandon, Regina and Medicine Hat (world.py; people to talk to are in
people.py, a companion in professions.py). On the first day of each prairie leg, one
thing happens on board:

    Winnipeg -> Brandon        the conductor checks tickets
    Brandon -> Regina          a sight from the window
    Regina -> Medicine Hat     another sight from the window
    Medicine Hat -> Calgary    a con man with a too-good deal

At Regina a man sells a guide to the Klondike: a little quiz, good advice or nonsense?

Everything returns events.Ev (what to show); choices come back through CHOICES[key].
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from .events import Ev

ON_BOARD = {("winnipeg", "brandon"): "tickets", ("brandon", "regina"): "window",
            ("regina", "medicine_hat"): "window", ("medicine_hat", "calgary"): "conman"}

# ---- from the window ----------------------------------------------------------------------
SIGHTS = {
    "wheat": "Fields of golden wheat stretch to the edge of the sky. Farmers are cutting it "
             "and standing the bundles up in stooks to dry.",
    "antelope": "A herd of pronghorn antelope races beside the train, then turns away in a "
                "flash of white tails. They are the fastest runners on the prairie!",
    "bones": "Beside the tracks lie great piles of white bones. Not long ago, huge herds of "
             "bison lived here. Now they are almost gone, and people gather their bones to "
             "sell.",
    "sod": "A family waves from the door of a little house made of blocks of sod, the "
           "grassy earth of the prairie. There are no trees out here to build with.",
    "fire": "After dark, a long orange line glows far away: a prairie fire. The conductor "
            "says it is many miles off, and the train is quite safe.",
}
HARVEST = (8, 9)                 # months when the wheat is being cut
GROWING = (6, 7)                 # the wheat is still green
GREEN_WHEAT = ("Fields of green wheat ripple in the wind as far as you can see. In a few "
               "weeks it will turn gold, and the farmers will cut it.")


def sights_left(g) -> list[str]:
    return [k for k in SIGHTS if not g.flag(f"sight:{k}")
            and (k != "wheat" or g.day.month in HARVEST + GROWING)]


def sight_text(g, key: str) -> str:
    if key == "wheat" and g.day.month in GROWING:
        return GREEN_WHEAT
    return SIGHTS[key]


def window(g, rng: random.Random) -> Ev | None:
    left = sights_left(g)
    if not left:
        return None
    key = rng.choice(left)
    g.flags.append(f"sight:{key}")
    opener = {"rain": "Rain streams down the window. ",
              "snow": "Snow blows past the window. "}.get(g.weather, "")
    text = sight_text(g, key)
    g.write("From the train window: " + text)
    return Ev("window", "From the window", opener + text)


# ---- tickets, please ---------------------------------------------------------------------
def tickets(g, rng: random.Random) -> Ev:
    from . import voices
    g.write("The conductor punched our tickets. Next stop: Brandon.")
    return Ev("tickets", "Tickets, please!",
              f"The conductor walks down the aisle, punching tickets. "
              f"'{voices.words('tickets')}'", voice=voices.line("tickets"),
              portrait="people/conductor")


# ---- the con man -------------------------------------------------------------------------
CONMAN_PRICE = 40
CATCH = {"reporter": 0.6, "older": 0.35, "anyone": 0.15}   # one of the party sees through him
STOP_WARNED, STOP = 0.45, 0.25                              # someone else stops him in time


def warned(g) -> bool:
    """They talked to the conductor at Brandon, who warned them about swindlers."""
    return "conductor" in g.stories


def spotter(g, rng: random.Random):
    """The traveller most likely to see through a swindler, and the chance they do: a
    reporter has a sharp eye, an older traveller has seen tricks like this before."""
    living = g.living
    for p in living:
        if p.profession == "reporter":
            return p, CATCH["reporter"]
    older = [p for p in living if p.age == "older"]
    if older:
        return older[0], CATCH["older"]
    return rng.choice(living), CATCH["anyone"]


def conman(g, rng: random.Random) -> Ev | None:
    from . import voices
    if g.flag("conman") or g.money < CONMAN_PRICE or not g.living:
        return None
    text = (f"A friendly man in a fancy waistcoat sits down beside you. "
            f"'{voices.words('conman')}'")
    if warned(g):
        text += " You remember the conductor's warning about swindlers on this train."
    return Ev("conman", "A bargain?", text,
              choices=[("buy", f"Buy the gold claim (${CONMAN_PRICE})"), ("no", "No, thank you")],
              voice=voices.line("conman"), portrait="extra/conman")


def _conman_answer(g, choice: str, rng: random.Random) -> list[Ev]:
    g.flags.append("conman")
    if choice != "buy" or g.money < CONMAN_PRICE:
        g.write(f"A man on the train tried to sell us a gold claim for ${CONMAN_PRICE}. We "
                "said no, thank you. At the next station the conductor put him off the "
                "train: he was a swindler!")
        return [Ev("conman_no", "Good thinking!",
                   "You say no, thank you. At the next station the conductor puts the man "
                   "off the train. He was a swindler, and his gold claim was a fake!")]
    who, chance = spotter(g, rng)
    if rng.random() < chance:
        g.write(f"A man on the train tried to sell us a fake gold claim. {who.name} spotted "
                "the trick just in time, and the conductor put him off the train.")
        return [Ev("conman_caught", f"{who.name} spots the trick!",
                   f"{who.name} looks closely at the deed. 'This claim number doesn't exist, "
                   "and the ink is still wet!' The man grabs his hat and hurries away. The "
                   "conductor puts him off the train at the next station. You keep your "
                   "money.")]
    if rng.random() < (STOP_WARNED if warned(g) else STOP):
        g.write("A man on the train tried to sell us a fake gold claim, but he was stopped "
                "just in time.")
        text = ("Just as you hand over the money, the conductor taps the man on the "
                "shoulder. 'You again! Give these folks their money back.'" if warned(g) else
                "Just as you hand over the money, a rancher across the aisle jumps up. 'That "
                "man sold my cousin a fake claim last month!'")
        return [Ev("conman_stopped", "Stopped just in time!",
                   text + " The swindler is put off the train at the next station, and you "
                   "keep your money.")]
    g.money = round(g.money - CONMAN_PRICE, 2)
    things = [(k, n) for k, n in (("medicine", "a medicine kit"),
                                  ("clothing", "a set of warm clothes")) if g.supplies[k] > 0]
    taken = ""
    if things:
        key, taken = rng.choice(things)
        g.supplies[key] -= 1
    g.write(f"We paid ${CONMAN_PRICE} for a gold claim on the train. It was a fake, and the "
            "man got off in the night" + (f" with {taken} of ours too" if taken else "") +
            ". If a deal sounds too good to be true, it probably is.")
    return [Ev("conman_robbed", "Tricked!",
               f"The man takes your ${CONMAN_PRICE} and gives you the deed. In the morning "
               "he is gone" + (f", and so is {taken}!" if taken else "!") +
               " The deed is a fake: there is no such claim. Lesson learned: if a deal "
               "sounds too good to be true, it probably is.")]


def on_board(g, rng: random.Random, leg) -> Ev | None:
    """What happens on the train today: once on each prairie leg, on its first day."""
    what = ON_BOARD.get((leg.start, leg.end))
    if not what or g.km_done > 0 or g.flag(f"train:{leg.start}"):
        return None
    g.flags.append(f"train:{leg.start}")
    return {"tickets": tickets, "window": window, "conman": conman}[what](g, rng)


# ---- the guide to the Klondike, sold at Regina: a quiz ----------------------------------
GUIDE_PLACE = "regina"
GUIDE_PRICE = 1
GUIDE_TIPS_ASKED = 3


@dataclass(frozen=True)
class Tip:
    topic: str           # two tips on the same topic are never asked together
    says: str
    good: bool
    why: str


TIPS = [
    Tip("food", "Take a whole year's food. The Mounties won't let you into the Yukon "
        "without it.", True, "The Mounties really do check every outfit at the border."),
    Tip("boat", "Get your boat built before October, when the lakes freeze.", True,
        "The lakes and rivers freeze in October and stay frozen until late May."),
    Tip("rapids", "Don't run the rapids at Miles Canyon without a pilot.", True,
        "Many boats were wrecked there. Hire a pilot, or carry your boat around."),
    Tip("fingers", "At Five Finger Rapids, take the right-hand channel.", True,
        "Only the right-hand channel is safe for boats."),
    Tip("clothes", "Bring warm clothes: the Yukon winter is very cold.", True,
        "It can be colder than forty below zero!"),
    Tip("gold", "Gold lies on top of the ground in the Klondike. Just pick it up!", False,
        "Miners dig deep down through frozen ground to find the gold."),
    Tip("edmonton", "The trail from Edmonton is an easy walk of a few weeks.", False,
        "Most people on it took more than a year, and many turned back."),
    Tip("horses", "Horses can easily climb the Golden Stairs of the Chilkoot Pass.", False,
        "The Golden Stairs are far too steep for horses. People climb them on foot."),
    Tip("clothes", "Leave your warm clothes at home: the Klondike is warm all year.", False,
        "The Klondike winter is long, dark and freezing cold."),
    Tip("food", "There are shops all along the trail, so you only need a week's food.", False,
        "There are very few stores in the north, and their food costs a fortune."),
]


def can_buy_guide(g) -> str:
    if g.place != GUIDE_PLACE:
        return "There's nobody selling guides here."
    if g.flag("guide"):
        return "You already have one."
    if g.money < GUIDE_PRICE:
        return "Not enough money."
    return ""


def pick_tips(rng: random.Random) -> list[int]:
    """Three tips on different topics, at least one good and one nonsense."""
    while True:
        picked = rng.sample(range(len(TIPS)), GUIDE_TIPS_ASKED)
        topics = {TIPS[i].topic for i in picked}
        kinds = {TIPS[i].good for i in picked}
        if len(topics) == GUIDE_TIPS_ASKED and len(kinds) == 2:
            return picked


def ask(g) -> Ev:
    """The tip being asked about now (sets the decision)."""
    q = g.guide
    n = q["at"]
    tip = TIPS[q["tips"][n]]
    g.pending = "guide"
    return Ev("guide", f"The guidebook says... ({n + 1} of {len(q['tips'])})",
              f"'{tip.says}' Is that good advice, or nonsense?",
              choices=[("good", "Good advice"), ("bad", "Nonsense!")])


def buy_guide(g, rng: random.Random) -> list[Ev]:
    g.money = round(g.money - GUIDE_PRICE, 2)
    g.flags.append("guide")
    g.guide = {"tips": pick_tips(rng), "at": 0, "right": 0}
    g.write(f"We bought 'The Complete Guide to the Klondike' at Regina for ${GUIDE_PRICE}.")
    return [ask(g)]


def _guide_answer(g, choice: str, rng: random.Random) -> list[Ev]:
    q = g.guide
    tip = TIPS[q["tips"][q["at"]]]
    right = (choice == "good") == tip.good
    q["right"] += right
    q["at"] += 1
    head = ("Right! " if right else "Not quite! ") + ("That's good advice. " if tip.good
                                                       else "That's nonsense. ")
    out = [Ev("guide_answer", "Right!" if right else "Not quite!", head + tip.why)]
    if q["at"] < len(q["tips"]):
        out.append(ask(g))
    else:
        total = len(q["tips"])
        g.write(f"Our guidebook was full of mistakes! We spotted the truth {q['right']} "
                f"times out of {total}.")
        out.append(Ev("guide_done", "The end of the guidebook",
                      f"You got {q['right']} out of {total}. Guidebooks in 1897 were often "
                      "written by people who had never been north. Check what you read!"))
    return out


def again(g) -> Ev | None:
    """Ask the decision that was waiting when the game was saved."""
    if g.pending == "guide" and g.guide and g.guide["at"] < len(g.guide["tips"]):
        return ask(g)
    if g.pending == "conman":
        return Ev("conman", "A bargain?", "The man with the gold claim is still waiting.",
                  choices=[("buy", f"Buy the gold claim (${CONMAN_PRICE})"),
                           ("no", "No, thank you")], portrait="extra/conman")
    return None


CHOICES = {"conman": _conman_answer, "guide": _guide_answer}
