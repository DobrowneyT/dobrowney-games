"""Running a business in Dawson (#37): a season of SEASON_WEEKS weeks (plain Python).

In Dawson's "Open a business", the party picks one (KINDS) and pays to set it up:

    bakery     bread and pies from flour (your own, or bought); sells fast when food is scarce
    laundry    washing for miners: little stock needed, steady money
    store      goods bought from the steamboats (only when one is in) and sold in town: big
               profits when food is scarce, and a crash when the boats come in with plenty
    roadhouse  meals for miners (like Belinda Mulrooney's): needs food, and wood for the stove
    newspaper  news printed and sold: the more stories the party collected on the way, the
               better it sells (a reporter helps)

Each week the player sets a price and buys stock, then opens (serving the busy hour
yourself, core/serving.py, sells more) or closes to rest. Customers come by the price:

    customers = DEMAND x (fair price / your price)^2 x luck x (shopkeeper, busy hour, news...)
    sold      = the fewest of customers, what the party can make or serve, and the stock

So a price too high sends people away; too low and you sell out but earn little. Selling
out says "you could charge more", unsold goods "maybe the price is too high". One market
number for the season (`Game.shop["market"]`) moves food prices: steamboats bring plenty
(down), late boats bring hunger (up). Dawson's weekly bill (dawson.bill) comes out too.

Everything is kept in `Game.shop` (a plain dict, so it saves with the game).
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import timedelta

from . import world
from .dawson import Refused, Report, bill, dollars, food_day, food_price, health, town_sight
from .professions import has
from .state import Game

SEASON_WEEKS = 12
ELASTICITY = 2.0                 # how strongly customers react to the price
SHOPKEEPER = 1.25                # more customers with a shopkeeper in the party
STOCK_LOT = 200                  # lb of flour or food bought at a time
STORE_LOT = 500                  # lb of goods bought from a steamboat at a time
WHOLESALE = 0.35                 # a steamboat sells goods for this share of the shop price
LEFTOVER = 0.5                   # stock left at the end is sold for this share of its price
INTEREST = 0.10                  # the bank lends what you're short to set up, for this much more
KEEP_WEEKS = 2                   # weeks of the party's own food kept back for eating
HURT = (-4, -1)                  # a week of running a shop
REST = (8, 14)


@dataclass(frozen=True)
class Kind:
    key: str
    name: str                    # "a bakery"
    sign: str                    # over the door
    unit: str                    # one of what's sold
    units: str
    setup: int                   # dollars to start
    setup_what: str              # what that buys
    per_worker: int              # what one healthy worker can make or serve in a week
    demand: int                  # customers a week at a fair price
    stock: str = ""              # what each unit needs ("" for none) ...
    stock_each: float = 0.0      # ... and how many pounds of it
    cost_each: float = 0.0       # other costs for each unit sold (soap, paper and ink)
    weekly: float = 0.0          # other costs each week (wood for the stove)
    about: str = ""


KINDS: dict[str, Kind] = {k.key: k for k in [
    Kind("bakery", "a bakery", "BAKERY", "loaf", "loaves", 150, "an oven", 90, 330,
         stock="flour", stock_each=1.0,
         about="Bread and pies from flour. They sell fast when food is scarce."),
    Kind("laundry", "a laundry", "LAUNDRY", "bundle of washing", "bundles of washing", 50,
         "tubs, washboards and irons", 60, 200, cost_each=0.15,
         about="Washing for the miners. Little to buy, and steady money."),
    Kind("store", "a general store", "GENERAL STORE", "pound of goods", "pounds of goods", 100,
         "shelves and scales", 500, 1400, stock="goods", stock_each=1.0,
         about="Buy goods when a steamboat comes in, and sell them in town. Big profits when "
               "food is scarce, but prices crash when the boats bring plenty."),
    Kind("roadhouse", "a roadhouse", "ROADHOUSE", "meal", "meals", 200,
         "a stove, tables and bunks", 60, 200, stock="food", stock_each=1.0, weekly=30,
         about="Hot meals for hungry miners. Needs food, and wood for the stove ($30 a week)."),
    Kind("newspaper", "a newspaper", "NEWSPAPER", "copy", "copies", 250, "a little printing press",
         300, 300, cost_each=0.10,
         about="Print the news and sell copies. Every story you collected on the way helps, "
               "and a reporter helps most."),
]}


# ---- starting --------------------------------------------------------------------------------
def choices(g: Game) -> list[tuple[str, str]]:
    out = []
    for k in KINDS.values():
        label = f"{k.name[0].upper()}{k.name[1:]} (${k.setup} for {k.setup_what})"
        if k.key == "store" and not world.water_open(g.day) and g.supplies["food"] < 100:
            label = f"{k.name[0].upper()}{k.name[1:]} (nothing to sell until the boats come!)"
        out.append((k.key, label))
    return out + [("back", "Choose something else")]


def loan(g: Game, kind: str) -> tuple[float, float]:
    """What the bank lends to set up this business, and what you pay back."""
    short = max(0.0, KINDS[kind].setup - g.money)
    return round(short, 2), round(short * (1 + INTEREST), 2)


def start(g: Game, kind: str) -> Report:
    k = KINDS[kind]
    lent, owed = loan(g, kind)
    g.money = round(g.money + lent - k.setup, 2)
    g.shop = {"kind": kind, "week": 1, "market": 1.0, "boat": False, "rush": 0, "news": 1.0,
              "stock": 0.0, "takings": 0.0, "costs": round(k.setup + owed - lent, 2),
              "debt": owed, "book": []}
    g.shop["price"] = g.shop["fair"] = fair_price(g)
    text = (f"You paid ${k.setup} for {k.setup_what} and opened {k.name} on Front Street. "
            f"{k.about}")
    if lent:
        text += (f" You were ${lent:,.0f} short, so the bank lent it to you. You'll pay back "
                 f"${owed:,.0f} (with interest) out of your takings.")
    if k.stock:
        keep = round(food_day(g) * 7 * KEEP_WEEKS)
        moved = max(0, g.supplies["food"] - keep)
        if moved:
            g.supplies["food"] -= moved
            g.shop["stock"] = float(moved)
            text += (f" Your extra food ({moved:,} lb) becomes your first {k.stock}; you keep "
                     f"{KEEP_WEEKS} weeks' food to eat.")
    if k.stock and kind != "store" and g.shop["stock"] < lot(g):
        first = round(lot(g) * food_cost(g), 2)
        lent2 = max(0.0, first - g.money)
        g.money = round(g.money + lent2 - first, 2)
        owed2 = round(lent2 * (1 + INTEREST), 2)
        g.shop["stock"] += lot(g)
        g.shop["debt"] = round(g.shop["debt"] + owed2, 2)
        g.shop["costs"] = round(g.shop["costs"] + first + owed2 - lent2, 2)
        text += (f" You bought your first {lot(g)} lb of {k.stock} (${first:,.0f})" +
                 (" with money from the bank." if lent2 else "."))
    if kind == "store" and not world.water_open(g.day):
        text += (" The river is frozen, so no steamboats will come until spring: make your "
                 "goods last!")
    elif kind == "store" and not boats_till_the_end(g):
        text += (" The river will freeze before the season ends, and then no boats can come "
                 "until spring: make your goods last!")
    g.write(f"We opened {k.name} in Dawson.")
    return Report(f"Open for business!", text)


def active(g: Game) -> bool:
    return bool(g.shop) and not g.over


def boats_till_the_end(g: Game) -> bool:
    """Steamboats can come all season (the river is open now and at the end)."""
    week = g.shop.get("week", 1) if g.shop else 1
    end = g.day + timedelta(weeks=SEASON_WEEKS - week + 1)
    return world.water_open(g.day) and world.water_open(end)


def kind(g: Game) -> Kind:
    return KINDS[g.shop["kind"]]


# ---- prices ----------------------------------------------------------------------------------
def food_cost(g: Game) -> float:
    """A pound of food in Dawson this week (the season's market moves it)."""
    return food_price(g, g.shop["market"])


def fair_price(g: Game) -> float:
    """What most places charge for one unit now."""
    k, food = g.shop["kind"], food_cost(g)
    if k == "bakery":
        p = 0.75 + 2.0 * food
    elif k == "laundry":
        p = 1.75
    elif k == "store":
        p = 1.3 * food
    elif k == "roadhouse":
        p = 1.25 + 2.5 * food
    else:
        p = 0.75
    return round(p, 2)


def price_step(g: Game) -> float:
    fair = fair_price(g)
    return 0.01 if fair < 0.5 else 0.05 if fair < 2 else 0.25


def set_price(g: Game, price: float) -> None:
    g.shop["price"] = round(max(price_step(g), min(price, fair_price(g) * 4)), 2)


def nudge_price(g: Game, steps: int) -> None:
    set_price(g, g.shop["price"] + steps * price_step(g))


def price_words(g: Game) -> str:
    p, fair = g.shop["price"], fair_price(g)
    if p > fair * 1.4:
        return "much more than most places"
    if p > fair * 1.08:
        return "more than most places"
    if p < fair * 0.7:
        return "much less than most places"
    if p < fair * 0.92:
        return "less than most places"
    return "about what most places charge"


# ---- stock -----------------------------------------------------------------------------------
def lot(g: Game) -> int:
    return STORE_LOT if g.shop["kind"] == "store" else STOCK_LOT


def lot_price(g: Game) -> float:
    if g.shop["kind"] == "store":
        return round(lot(g) * fair_price(g) * WHOLESALE, 2)
    return round(lot(g) * food_cost(g), 2)


def can_buy(g: Game) -> str:
    if not active(g):
        return "You don't have a business."
    k = kind(g)
    if not k.stock:
        return f"{k.name[0].upper()}{k.name[1:]} doesn't need stock."
    if k.key == "store" and not g.shop["boat"]:
        return ("No steamboat in: goods come on the boats." if world.water_open(g.day) else
                "The river is frozen: no boats until spring.")
    if g.money < lot_price(g):
        return "Not enough money."
    return ""


def buy(g: Game) -> str:
    why = can_buy(g)
    if why:
        raise Refused(why)
    cost = lot_price(g)
    g.money = round(g.money - cost, 2)
    g.shop["stock"] += lot(g)
    g.shop["costs"] = round(g.shop["costs"] + cost, 2)
    g.shop.setdefault("bought", 0.0)
    g.shop["bought"] = round(g.shop["bought"] + cost, 2)
    text = f"You bought {lot(g):,} lb of {kind(g).stock} for ${cost:,.0f}."
    g.write(text)
    return text


# ---- the week --------------------------------------------------------------------------------
def workers(g: Game) -> float:
    return sum(1.0 if p.health >= 50 else 0.5 for p in g.living if p.health >= 30)


def capacity(g: Game) -> int:
    return int(workers(g) * kind(g).per_worker)


def in_stock(g: Game) -> int:
    k = kind(g)
    return int(g.shop["stock"] / k.stock_each) if k.stock else 10 ** 9


def news_quality(g: Game) -> float:
    """The newspaper: stories collected on the way make it better, a reporter most."""
    return (1 + 0.04 * len(g.stories)) * (1.3 if has(g, "reporter") else 1.0)


def customers(g: Game, rng: random.Random, serve: float | None = None) -> int:
    from dobrowney.core.serving import sales_factor
    s, k = g.shop, kind(g)
    n = k.demand * (fair_price(g) / s["price"]) ** ELASTICITY * rng.uniform(0.85, 1.15)
    if has(g, "shopkeeper"):
        n *= SHOPKEEPER
    if serve is not None:
        n *= sales_factor(serve)
    if k.key == "newspaper":
        n *= news_quality(g) * s["news"]
    if s["rush"]:
        n *= 1.6 if k.key == "newspaper" else 0.6
    if k.key in ("bakery", "roadhouse") and food_cost(g) >= 0.75:
        n *= 1.2                                  # hungry times: everyone wants a meal
    return int(n)


def can_open(g: Game) -> str:
    if not active(g):
        return "You don't have a business."
    if workers(g) == 0:
        return "Everyone is too weak to work. Close for a week and rest."
    if kind(g).stock and in_stock(g) < 1:
        return f"You have no {kind(g).stock}. Buy some first."
    return ""


def week(g: Game, action: str, rng: random.Random, serve: float | None = None) -> list[Report]:
    """`action`: "open" or "rest". `serve`: the busy hour's score (None: the quick way)."""
    if action == "open":
        why = can_open(g)
        if why:
            raise Refused(why)
    elif not active(g):
        raise Refused("You don't have a business.")
    s, k = g.shop, kind(g)
    out: list[Report] = []
    takings = costs = 0.0
    want = 0
    if action == "open":
        want = customers(g, rng, serve)
        cap = capacity(g)
        stock = in_stock(g)
        sold = min(want, cap, stock)
        price = s["price"]
        takings = round(sold * price, 2)
        costs = round(sold * k.cost_each + k.weekly, 2)
        if k.stock:
            s["stock"] = max(0.0, s["stock"] - sold * k.stock_each)
        text = (f"You sold {sold:,} {k.units if sold != 1 else k.unit} at ${price:,.2f} "
                f"(${takings:,.0f}).")
        if costs:
            text += f" Costs: ${costs:,.0f}" + (" (soap and wood)" if k.key == "laundry" else
                                                 " (paper and ink)" if k.key == "newspaper" else
                                                 " (wood for the stove)") + "."
        text += " " + hint(want, sold, cap, stock, k)
        title = f"Week {s['week']}: open for business"
        diary = f"We sold {sold:,} {k.units} at ${price:,.2f} each."
        hurt = HURT
    else:
        sold = 0
        text = "You closed for a week and rested: slept, mended clothes, and cooked proper meals."
        title = f"Week {s['week']}: closed"
        diary = "We closed the shop for a week to rest."
        hurt = REST
    g.money = round(g.money + takings - costs, 2)
    price_now = food_cost(g)
    b = bill(g, price_now)
    s["takings"] = round(s["takings"] + takings, 2)
    s["costs"] = round(s["costs"] + costs + b.total, 2)
    bought = s.pop("bought", 0.0)
    s["book"].append({"week": s["week"], "sold": sold, "wanted": want, "price": s["price"],
                      "takings": takings,
                      "costs": round(costs + b.total + bought, 2)})
    paid = min(s["debt"], max(0.0, g.money))
    if paid:
        g.money = round(g.money - paid, 2)
        s["debt"] = round(s["debt"] - paid, 2)
        text += (f" You paid ${paid:,.0f} back to the bank" +
                 (f" (${s['debt']:,.0f} still to pay)." if s["debt"] else ": all paid off!"))
    out.append(Report(title, f"{text} Your own bill: {b.words(price_now)}."))
    g.write(diary)
    if not b.fed:
        out.append(Report("Hungry", "You couldn't pay for enough food this week. Everyone is "
                          "weak with hunger."))
    g.day += timedelta(days=7)
    died = health(g, *hurt, rng, b.fed)
    if died:
        out.append(Report("Sad news", "", died=died))
    s["boat"] = False
    s["rush"] = max(0, s["rush"] - 1)
    s["news"] = 1.0
    if g.living and action == "rest":
        sight = town_sight(g, rng)                   # a week off: something to see in town
        if sight:
            out.append(sight)
    elif g.living:
        out += _happenings(g, rng)
    s["week"] += 1
    fair = fair_price(g)
    if g.living and abs(fair - s.get("fair", fair)) > 0.15 * s.get("fair", fair):
        up = fair > s["fair"]
        out.append(Report("Prices are going " + ("up" if up else "down"),
                          f"Most places now charge ${fair:,.2f} a {k.unit} (it was "
                          f"${s['fair']:,.2f}). Your price is ${s['price']:,.2f}: think about "
                          "changing it!"))
    s["fair"] = fair
    if g.living and s["week"] > SEASON_WEEKS:
        out.append(end_season(g))
    return out


def hint(want: int, sold: int, cap: int, stock: int, k: Kind) -> str:
    """What the week says about the price (the lesson)."""
    away = want - sold
    if away > 0 and stock <= cap and stock == sold:
        return (f"You ran out of {k.stock}, and {away:,} more customers went away with "
                "nothing. Buy more stock, or charge more so it lasts!")
    if away > max(5, want * 0.05):
        return (f"You were so busy that {away:,} customers went away. You could charge "
                "more!")
    if sold < min(cap, stock) * 0.85:
        return "You could have sold more. Is your price too high?"
    return "A good week: about as many customers as you could serve."


def _happenings(g: Game, rng: random.Random) -> list[Report]:
    s, k = g.shop, kind(g)
    r = rng.random()
    summer = world.water_open(g.day)
    if summer and r < 0.35:
        s["boat"] = True
        s["market"] = round(max(0.45, s["market"] * 0.85), 2)
        g.write("A steamboat came in, full of food and goods. Prices are falling.")
        extra = " Goods are cheap at the landing this week: buy stock!" if k.key == "store" else ""
        return [Report("A steamboat is in!", "Whistles blow and the whole town runs to the "
                       "river. The boat is full of food and goods, so prices in Dawson fall."
                       + extra)]
    if summer and r < 0.43 or (not summer and r < 0.08):
        s["market"] = round(min(1.6, s["market"] * 1.2), 2)
        g.write("The boats are late, and prices in Dawson are going up.")
        return [Report("No boats", "The boats are late (stuck on sandbars far down the river), "
                       "and people are worried about food. Prices in Dawson go up.")]
    if r < 0.47 and s["stock"] > 0:
        lost = round(s["stock"] * 0.4)
        s["stock"] -= lost
        g.write("A fire on Front Street! Our shop was saved, but we lost some stock.")
        return [Report("Fire!", "A fire on Front Street! Everyone forms a bucket line from the "
                       f"river and your shop is saved, but smoke and water spoil {lost:,} lb of "
                       f"your {k.stock}.")]
    if r < 0.53:
        s["rush"] = 1
        g.write("A rush to a new creek: half the town ran off to stake claims.")
        more = (" Everyone wants news of the strike: papers will fly next week!"
                if k.key == "newspaper" else " Fewer customers next week.")
        return [Report("A stampede!", "Someone found gold on a new creek, and half the town "
                       "runs off to stake claims." + more)]
    if k.key == "newspaper" and r < 0.68:
        s["news"] = 1.6
        story = rng.choice(["a nugget as big as a hen's egg was found on Eldorado Creek",
                            "the Mounties caught a famous thief", "a dog team raced from the "
                            "coast in record time", "a new steamboat line is coming to Dawson"])
        return [Report("Big news!", f"Big news: {story}! Next week's paper will sell well.")]
    if r < 0.74:
        p = rng.choice(g.living)
        p.health = max(1, p.health - 15)
        how = {"bakery": "burned a hand on the oven", "laundry": "scalded a hand in the hot "
               "water", "store": "dropped a crate on a foot", "roadhouse": "burned a hand on "
               "the stove", "newspaper": "caught a finger in the press"}[k.key]
        g.write(f"{p.name} {how}.")
        return [Report("Ouch!", f"{p.name} {how}. A week of rest would help.")]
    return []


def give_up(g: Game) -> Report:
    """Close the business: sell the equipment for half what it cost, pay the bank what you
    can, and work for wages for the weeks that are left (wages.py)."""
    from . import wages
    if not active(g):
        raise Refused("You don't have a business.")
    s, k = g.shop, kind(g)
    sale = round(k.setup / 2, 2)
    g.money = round(g.money + sale, 2)
    left = SEASON_WEEKS - s["week"] + 1
    text = f"You closed {k.name} and sold your {k.setup_what} for ${sale:,.0f}."
    if s["debt"]:
        paid = min(s["debt"], g.money)
        g.money = round(g.money - paid, 2)
        text += (f" You paid the bank ${paid:,.0f}" +
                 ("." if paid == s["debt"] else ", all you had, and it let you off the rest."))
    g.shop = {}
    wages.start(g)
    g.work["week"] = SEASON_WEEKS - left + 1
    g.write(text)
    return Report("Closed", f"{text} Now you'll work for wages for the {left} weeks left.")


def end_season(g: Game) -> Report:
    s, k = g.shop, kind(g)
    lines = []
    left = in_stock(g) if k.stock else 0
    if left:
        sale = round(left * fair_price(g) * LEFTOVER, 2)
        g.money = round(g.money + sale, 2)
        s["takings"] = round(s["takings"] + sale, 2)
        lines.append(f"You sold the {k.stock} you had left at half price (${sale:,.0f}).")
        s["stock"] = 0.0
    if s["debt"]:
        paid = min(s["debt"], max(0.0, g.money))
        g.money = round(g.money - paid, 2)
        lines.append(f"You paid the bank the ${paid:,.0f} you still owed." if paid == s["debt"]
                     else f"You still owed the bank ${s['debt']:,.0f}: it took all you had.")
        s["debt"] = 0.0
    profit = s["takings"] - s["costs"]
    g.over = "won"
    from .engine import score
    head = (f"The season is over. Your {k.name.split(' ', 1)[1]} took in ${s['takings']:,.0f}, "
            f"and everything cost ${s['costs']:,.0f} (setting up, stock, and Dawson's bills). ")
    head += (f"Your profit: ${profit:,.0f}!" if profit >= 0 else
             f"You lost ${-profit:,.0f}. Business is hard!")
    g.ending = " ".join([head] + lines + [score(g)["title"]])
    g.write(g.ending)
    if g.flag("kitten"):
        g.write("Someone offered us an ounce of gold for our kitten. No way!")
    return Report("Closing time", g.ending)


def book_rows(g: Game) -> list[tuple[str, str, str, str, str]]:
    """The account book, for the screen: week, sold, takings, costs, kept."""
    return [(str(r["week"]), f"{r['sold']:,}", dollars(r["takings"]), dollars(r["costs"]),
             dollars(r["takings"] - r["costs"])) for r in g.shop.get("book", [])]
