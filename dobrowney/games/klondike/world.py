"""The map: places, the legs between them, items and prices.

Distances are rounded real ones; prices and speeds are tuned for play but based on
1897-98 figures. Nothing here changes during a game.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

# ---- travel modes -------------------------------------------------------------
# Paid modes move you and your outfit for a fare per person. Own modes depend on
# your party: trail/pass speed falls with the load you carry, boat legs need a boat
# and open water.
TRAIN, STEAMER, RIVERBOAT = "train", "steamer", "riverboat"
TRAIL, PASS, BOAT, UPRIVER = "trail", "pass", "boat", "upriver"
PAID_MODES = {TRAIN, STEAMER, RIVERBOAT}
WATER_MODES = {RIVERBOAT, BOAT, UPRIVER}      # stop when the rivers freeze
FOOT_MODES = {TRAIL, PASS}

KM_PER_DAY = {TRAIN: 600, STEAMER: 350, RIVERBOAT: 120, BOAT: 60, UPRIVER: 12}
WALK_KM_PER_DAY = 22          # on foot, unloaded, steady pace
PASS_FACTOR = 0.5             # steep climbing
WINTER_TRAIL_FACTOR = 0.7     # snow and short days

FARE_PER_PERSON = {TRAIN: 0.03, STEAMER: 0.025, RIVERBOAT: 0.15}   # dollars per km

MODE_WORDS = {
    TRAIN: "by train", STEAMER: "by steamship", RIVERBOAT: "by riverboat",
    TRAIL: "on the trail", PASS: "over the pass", BOAT: "by boat",
    UPRIVER: "upriver, pulling the boat",
}

# Rivers and lakes are open from ice-out to freeze-up (month, day), every year.
ICE_OUT = (5, 25)
FREEZE_UP = (10, 10)


def water_open(d: date) -> bool:
    return ICE_OUT <= (d.month, d.day) < FREEZE_UP


def ice_road(d: date) -> bool:
    """Mid-winter the rivers are frozen hard enough to walk on."""
    return d.month in (12, 1, 2, 3)


def is_winter(d: date) -> bool:
    return d.month in (11, 12, 1, 2, 3)


def next_ice_out(d: date) -> date:
    year = d.year if (d.month, d.day) < ICE_OUT else d.year + 1
    return date(year, *ICE_OUT)


# ---- items ----------------------------------------------------------------------
@dataclass(frozen=True)
class Item:
    key: str
    name: str
    unit: str          # what one "buy" step adds, in words
    step: int          # how many units one click buys
    weight: float      # lb per unit
    price: float       # Winnipeg price per unit, dollars
    help: str


ITEMS: dict[str, Item] = {i.key: i for i in [
    Item("food", "Food", "lb", 50, 1, 0.10,
         "Flour, bacon, beans, dried fruit. A person eats about 3 lb a day."),
    Item("clothing", "Warm clothes", "set", 1, 25, 25.0,
         "Wool, furs and mitts. One set per person for winter."),
    Item("tools", "Tools", "set", 1, 150, 40.0,
         "Axe, saw, nails, pick, gold pan. To build a boat and to mine."),
    Item("medicine", "Medicine", "kit", 1, 5, 15.0,
         "Bandages and lime juice, for the sick."),
    Item("horses", "Pack horses", "horse", 1, 0, 60.0,
         "Each carries 250 lb on the trail. Not in boats!"),
    Item("ammo", "Bullets", "bullet", 10, 0.1, 0.10,
         "For hunting yourself. Each traveller brings 20."),
]}
BULLETS_EACH = 20        # every traveller sets off with a few

PERSON_CARRIES = 100     # lb each healthy person carries on the trail
HORSE_CARRIES = 250
FOOD_FOR_THE_MOUNTIES = 1150    # lb of food per person, checked at the summits
BOAT_PRICE = 150.0              # where boats are sold
BOAT_BUILD_DAYS = (8, 12)        # a range: some boats go quicker than others
PACKER_PRICE_PER_LB = 0.12      # hire packers to carry the outfit over a pass

START_MONEY = 1200.0
START_DATE = date(1897, 7, 20)   # the week the news of the gold reached the world (#38)
PARTY_SIZE = 3                  # a usual party; the player chooses 2 to 5
MIN_PARTY, MAX_PARTY = 2, 5
# starting money: some for the things a party shares (tools, a tent), and each traveller
# brings their savings. A party of 3 starts with START_MONEY.
MONEY_SHARED, MONEY_EACH = 150.0, 350.0


def start_money(party: int) -> float:
    return MONEY_SHARED + MONEY_EACH * party


# ---- places ---------------------------------------------------------------------
@dataclass(frozen=True)
class Place:
    key: str
    name: str
    lat: float
    lon: float
    kind: str                       # city, town, post, camp, summit, lake, rapids, end
    blurb: str
    price_factor: float = 0.0       # 0 = no shop; otherwise prices x this
    sells_boats: bool = False
    boatyard: bool = False          # good timber: you can build a boat here
    packers: bool = False           # packers for hire to carry you over the pass
    country: str = "Canada"
    mounties_check: bool = False    # NWMP turn back anyone without a year's food
    rapids: bool = False


PLACES: dict[str, Place] = {p.key: p for p in [
    Place("winnipeg", "Winnipeg", 49.90, -97.14, "city",
          "The gateway to the West. Everyone is talking about the gold found in the "
          "Klondike. The outfitters' shops are full of people buying supplies.",
          price_factor=1.0),
    # the train's stops across the prairies (#9)
    Place("brandon", "Brandon", 49.85, -99.95, "town",
          "A busy prairie town in the middle of the wheat farms. The train stops to take "
          "on water and coal, and everyone gets off to stretch their legs.",
          price_factor=1.0),
    Place("regina", "Regina", 50.45, -104.61, "town",
          "The capital of the North-West Territories, on flat prairie with hardly a tree. "
          "The North-West Mounted Police have their headquarters here.", price_factor=1.05),
    Place("medicine_hat", "Medicine Hat", 50.04, -110.68, "town",
          "A railway town in the deep valley of the South Saskatchewan River. Railway "
          "workers drilling for water here found natural gas instead!", price_factor=1.1),
    Place("calgary", "Calgary", 51.05, -114.07, "town",
          "A cattle town at the foot of the Rocky Mountains. A branch railway "
          "runs north from here to Edmonton.", price_factor=1.1),
    Place("ashcroft", "Ashcroft", 50.72, -121.28, "town",
          "A small railway town in the dry hills of British Columbia. Signs "
          "advertise the 'All-Canadian' trail north to the Klondike.", price_factor=1.2),
    Place("vancouver", "Vancouver", 49.28, -123.12, "city",
          "The end of the railway, on the Pacific. Steamships leave every few days "
          "for the north, crowded with gold-seekers and their outfits.", price_factor=1.1),
    Place("skagway", "Skagway", 59.46, -135.31, "town",
          "A wild new town of tents and wooden shacks in Alaska. The White Pass "
          "trail starts here. Watch your wallet!", price_factor=1.5, country="USA",
          packers=True),
    Place("dyea", "Dyea", 59.51, -135.36, "town",
          "A tent town on the beach in Alaska, at the start of the Chilkoot Trail. "
          "Tlingit packers carry goods over the pass for pay.", price_factor=1.6,
          country="USA", packers=True),
    Place("white_pass", "White Pass summit", 59.62, -135.14, "summit",
          "The top of the White Pass, and the border. A Union Jack flies over the "
          "North-West Mounted Police post.", mounties_check=True),
    Place("chilkoot", "Chilkoot Pass summit", 59.70, -135.24, "summit",
          "The top of the 'Golden Stairs', and the border. The North-West Mounted "
          "Police check every outfit here.", mounties_check=True),
    Place("bennett", "Lake Bennett", 59.85, -134.99, "lake",
          "A huge camp on the lakeshore. Everyone is sawing logs into planks and "
          "building boats for the trip down the Yukon.", boatyard=True,
          price_factor=2.0),
    Place("miles_canyon", "Miles Canyon", 60.67, -135.03, "rapids",
          "The river squeezes between high rock walls, and below them the White "
          "Horse Rapids. Many boats have been wrecked here.", rapids=True),
    Place("hootalinqua", "Hootalinqua", 61.58, -134.90, "post",
          "Where the Teslin River joins the Yukon. Boats from both routes pass here."),
    Place("five_finger", "Five Finger Rapids", 62.27, -136.35, "rapids",
          "Four rock islands split the river into five channels. Only the right "
          "one is safe.", rapids=True),
    Place("fort_selkirk", "Fort Selkirk", 62.78, -137.38, "post",
          "An old trading post where the Pelly River meets the Yukon.",
          price_factor=2.5),
    Place("stewart_river", "Stewart River", 63.31, -139.43, "camp",
          "A camp where the Stewart River meets the Yukon. Dawson is close now.",
          boatyard=True),
    Place("quesnel", "Quesnel", 52.98, -122.49, "town",
          "An old gold-rush town from the Cariboo days. The trail north gets "
          "muddier from here.", price_factor=1.4),
    Place("hazelton", "Hazelton", 55.25, -127.67, "post",
          "A Gitxsan village and trading post where the Skeena and Bulkley rivers "
          "meet.", price_factor=1.8),
    Place("wrangell", "Wrangell", 56.47, -132.38, "town",
          "A town in Alaska at the mouth of the Stikine River. Riverboats go up "
          "the river into Canada.", price_factor=1.6, country="USA"),
    Place("telegraph_creek", "Telegraph Creek", 57.90, -131.16, "post",
          "The end of riverboat travel on the Stikine. The trail to Teslin Lake "
          "starts here.", price_factor=2.0),
    Place("teslin", "Teslin Lake", 60.17, -132.72, "lake",
          "A long lake in the forest. Good timber for building a boat.",
          boatyard=True),
    Place("edmonton", "Edmonton", 53.54, -113.49, "town",
          "A small town on the North Saskatchewan River. Merchants here sell the "
          "'All-Canadian Route' to the Klondike.", price_factor=1.2,
          sells_boats=True),
    Place("athabasca_landing", "Athabasca Landing", 54.72, -113.29, "post",
          "A river landing where scows and boats start the long trip north.",
          boatyard=True, sells_boats=True, price_factor=1.4),
    Place("fort_smith", "Fort Smith", 60.00, -111.88, "post",
          "A Hudson's Bay Company post beside the rapids of the Slave River.",
          price_factor=1.8),
    Place("fort_simpson", "Fort Simpson", 61.86, -121.35, "post",
          "A trading post where the Liard River meets the mighty Mackenzie.",
          price_factor=2.0),
    Place("fort_mcpherson", "Fort McPherson", 67.43, -134.88, "post",
          "A trading post on the Peel River, far north of the Arctic Circle. "
          "The Gwich'in people have lived and traded here for generations.",
          price_factor=2.5),
    Place("wind_river", "Wind River camp", 65.00, -135.40, "camp",
          "A camp of gold-seekers stuck for the winter. People call it "
          "'Destruction City'. The mountains to the Yukon are still ahead.",
          boatyard=True),
    Place("peace_river", "Peace River Crossing", 56.23, -117.29, "post",
          "A trading post on the wide Peace River.", price_factor=1.6),
    Place("fort_st_john", "Fort St. John", 56.25, -120.85, "post",
          "A trading post, the last for a long way.", price_factor=1.8),
    Place("fort_nelson", "Fort Nelson", 58.81, -122.70, "post",
          "A lonely post in the muskeg, the swampy forest of the north.",
          price_factor=2.2),
    Place("pelly_banks", "Pelly Banks", 61.85, -131.00, "camp",
          "An old trading post site on the Pelly River. Build a boat and float "
          "down to the Yukon.", boatyard=True),
    Place("dawson", "Dawson City", 64.06, -139.43, "end",
          "The city of gold! Tents and log cabins crowd the mud where the Klondike "
          "River meets the Yukon. You made it!", price_factor=3.0),
]}


@dataclass(frozen=True)
class Leg:
    start: str
    end: str
    mode: str
    km: int
    note: str = ""
    rough: float = 1.0      # muskeg, mud, mountains: slower on foot


LEGS: list[Leg] = [
    # the railway
    Leg("winnipeg", "brandon", TRAIN, 215, "West across the prairies."),
    Leg("brandon", "regina", TRAIN, 360, "Wheat fields, then open grassland."),
    Leg("regina", "medicine_hat", TRAIN, 470, "The longest stretch of open prairie."),
    Leg("medicine_hat", "calgary", TRAIN, 290, "Up towards the Rocky Mountains."),
    Leg("calgary", "ashcroft", TRAIN, 700, "Through the Rocky Mountains."),
    Leg("calgary", "edmonton", TRAIN, 300, "North on the branch line."),
    Leg("ashcroft", "vancouver", TRAIN, 330, "Down the Fraser Canyon to the sea."),
    # from Vancouver by sea
    Leg("vancouver", "skagway", STEAMER, 1600, "Up the Inside Passage."),
    Leg("vancouver", "dyea", STEAMER, 1600, "Up the Inside Passage."),
    Leg("vancouver", "wrangell", STEAMER, 1150, "Up the coast to the Stikine River."),
    # the passes
    Leg("skagway", "white_pass", PASS, 32, "The White Pass trail."),
    Leg("white_pass", "bennett", TRAIL, 40, "Down to the lakes."),
    Leg("dyea", "chilkoot", PASS, 27, "Up the Chilkoot Trail and the Golden Stairs."),
    Leg("chilkoot", "bennett", TRAIL, 26, "Past Lake Lindeman."),
    # down the Yukon
    Leg("bennett", "miles_canyon", BOAT, 150, "Across Bennett, Tagish and Marsh lakes."),
    Leg("miles_canyon", "hootalinqua", BOAT, 140, "Through Lake Laberge."),
    Leg("hootalinqua", "five_finger", BOAT, 200, "Down the Yukon River."),
    Leg("five_finger", "fort_selkirk", BOAT, 110, "Down the Yukon River."),
    Leg("fort_selkirk", "dawson", BOAT, 270, "The last stretch!"),
    # all-Canadian: Ashcroft Trail
    Leg("ashcroft", "quesnel", TRAIL, 350, "North through the Cariboo."),
    Leg("quesnel", "hazelton", TRAIL, 500, "Mud, swamp and forest.", rough=0.6),
    Leg("hazelton", "telegraph_creek", TRAIL, 450, "Over the mountains.", rough=0.7),
    # Stikine
    Leg("wrangell", "telegraph_creek", RIVERBOAT, 260, "Up the Stikine River."),
    Leg("telegraph_creek", "teslin", TRAIL, 250, "Through the forest to Teslin Lake.", rough=0.8),
    Leg("teslin", "hootalinqua", BOAT, 300, "Down Teslin Lake and the Teslin River."),
    # Edmonton: by river
    Leg("edmonton", "athabasca_landing", TRAIL, 160, "North to the river."),
    Leg("athabasca_landing", "fort_smith", BOAT, 800, "Down the Athabasca and Slave rivers."),
    Leg("fort_smith", "fort_simpson", BOAT, 700, "Across Great Slave Lake."),
    Leg("fort_simpson", "fort_mcpherson", BOAT, 1300, "Down the Mackenzie River."),
    Leg("fort_mcpherson", "wind_river", UPRIVER, 300, "Up the Peel River, pulling the boat."),
    Leg("wind_river", "stewart_river", TRAIL, 350, "Over the mountains on foot.", rough=0.6),
    Leg("stewart_river", "dawson", BOAT, 120, "Down to Dawson!"),
    # Edmonton: overland
    Leg("edmonton", "peace_river", TRAIL, 500, "North through the forest.", rough=0.8),
    Leg("peace_river", "fort_st_john", TRAIL, 250, "Up the Peace River valley.", rough=0.8),
    Leg("fort_st_john", "fort_nelson", TRAIL, 400, "Through the muskeg.", rough=0.5),
    Leg("fort_nelson", "pelly_banks", TRAIL, 700, "The longest, emptiest stretch.", rough=0.5),
    Leg("pelly_banks", "fort_selkirk", BOAT, 450, "Down the Pelly River."),
]


def legs_from(key: str) -> list[Leg]:
    return [leg for leg in LEGS if leg.start == key]


def can_build_boat(key: str) -> bool:
    """Boatyards, and anywhere a river trip starts (there's always timber)."""
    return PLACES[key].boatyard or any(l.mode in (BOAT, UPRIVER) for l in legs_from(key))


# ---- routes (for the score and the ending) --------------------------------------
ROUTES = {
    "white_pass": ("the White Pass", 1.0),
    "chilkoot": ("the Chilkoot Pass", 1.2),
    "wrangell": ("the Stikine River", 1.3),
    "ashcroft_trail": ("the Ashcroft Trail", 1.6),
    "athabasca_landing": ("the Mackenzie River", 2.0),
    "peace_river": ("the Edmonton overland trail", 2.0),
}


def route_of(visited: list[str]) -> str | None:
    """Which named route a list of visited places followed (None if unclear yet)."""
    if "quesnel" in visited:
        return "ashcroft_trail"
    for key in ROUTES:
        if key in visited:
            return key
    return None


def shop_price(item: Item, place: Place) -> float:
    return round(item.price * place.price_factor, 2)


def latest_date() -> date:
    """The game ends at the end of summer 1899 whatever happens."""
    return date(1899, 9, 30)


@dataclass
class _Check:
    problems: list[str] = field(default_factory=list)


def check_world() -> list[str]:
    """Consistency problems in the data above (used by the tests)."""
    c = _Check()
    for leg in LEGS:
        for k in (leg.start, leg.end):
            if k not in PLACES:
                c.problems.append(f"leg {leg.start}->{leg.end}: unknown place {k}")
        if leg.mode not in KM_PER_DAY and leg.mode not in FOOT_MODES:
            c.problems.append(f"leg {leg.start}->{leg.end}: unknown mode {leg.mode}")
    return c.problems
