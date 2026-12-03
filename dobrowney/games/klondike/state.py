"""Everything that changes during one game, and saving it to a JSON file."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

from dobrowney.core import saves

from . import world

PACES = ("slow", "steady", "grueling")
RATIONS = ("filling", "meager", "bare")
FOOD_PER_DAY = {"filling": 3.2, "meager": 2.0, "bare": 1.0}   # lb per person


@dataclass
class Person:
    name: str
    health: int = 100          # 0..100; 0 means they died
    sick: bool = False
    portrait: str = ""         # portraits.py: a picture from party/
    profession: str = ""       # professions.py (its perk helps the party)
    age: str = "grown-up"      # "young", "grown-up", "older"
    gender: str = ""           # "woman", "man"
    hometown: str = ""
    companion: str = ""        # met on the way: professions.COMPANIONS key

    @property
    def alive(self) -> bool:
        return self.health > 0


@dataclass
class DiaryEntry:
    day: str                    # ISO date
    text: str
    mine: bool = False          # written by the player, not the game


@dataclass
class Grave:
    """Where a traveller was buried, and the words the player put on the stone."""
    name: str
    day: str                    # ISO date
    where: str                  # "Lake Bennett", "on the trail to Dawson City"
    lat: float
    lon: float
    words: str = ""


@dataclass
class Game:
    party: list[Person]
    day: date = world.START_DATE
    money: float = world.START_MONEY
    supplies: dict[str, int] = field(default_factory=lambda: {k: 0 for k in world.ITEMS})
    boat: bool = False
    place: str | None = "winnipeg"       # None while between places
    leg: tuple[str, str] | None = None    # (start, end) while travelling
    km_done: float = 0.0
    visited: list[str] = field(default_factory=lambda: ["winnipeg"])
    pace: str = "steady"
    rations: str = "filling"
    days_since_fresh: int = 0
    winter_camp: bool = False
    diary: list[DiaryEntry] = field(default_factory=list)
    stories: list[str] = field(default_factory=list)      # keys of people met
    graves: list[Grave] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)        # easter eggs etc.
    scenes: list[str] = field(default_factory=list)       # cut-scenes already shown
    mine: dict = field(default_factory=dict)              # the gold claim (goldfields.py)
    guide: dict = field(default_factory=dict)             # the guidebook quiz (train.py)
    work: dict = field(default_factory=dict)              # working for wages (wages.py)
    shop: dict = field(default_factory=dict)              # running a business (business.py)
    gold: float = 0.0                                     # dollars' worth
    pending: str | None = None     # a decision the player must make first
    weather: str = ""              # today's: "clear", "rain", "snow" (for the travel scene)
    over: str | None = None        # None, "won", "lost", "home"
    ending: str = ""               # the last words of the game

    # ---- helpers -------------------------------------------------------------
    @property
    def living(self) -> list[Person]:
        return [p for p in self.party if p.alive]

    @property
    def leader(self) -> Person:
        return self.party[0]

    def current_leg(self) -> world.Leg | None:
        if not self.leg:
            return None
        return next(l for l in world.LEGS if (l.start, l.end) == self.leg)

    @property
    def started(self) -> date:
        """The day this journey began: the diary's first page (a game saved before the
        start moved to July 1897, #38, began in August)."""
        return date.fromisoformat(self.diary[0].day) if self.diary else world.START_DATE

    def load_lb(self) -> float:
        """Weight of everything the party carries (horses walk on their own)."""
        return sum(self.supplies[k] * it.weight for k, it in world.ITEMS.items())

    def write(self, text: str, mine: bool = False) -> None:
        self.diary.append(DiaryEntry(self.day.isoformat(), text, mine))

    def flag(self, name: str) -> bool:
        return name in self.flags

    # ---- saving ----------------------------------------------------------------
    def to_json(self) -> str:
        d = asdict(self)
        d["day"] = self.day.isoformat()
        d["version"] = 1
        return json.dumps(d, indent=1)

    @classmethod
    def from_json(cls, text: str) -> "Game":
        d = json.loads(text)
        d.pop("version", None)
        d["day"] = date.fromisoformat(d["day"])
        d["party"] = [Person(**p) for p in d["party"]]
        d["diary"] = [DiaryEntry(**e) for e in d["diary"]]
        d["graves"] = [Grave(**x) for x in d.get("graves", [])]
        d["leg"] = tuple(d["leg"]) if d["leg"] else None
        if d["leg"] == ("winnipeg", "calgary"):           # saved before the train's stops
            d["leg"], d["km_done"] = _split_train_leg(d.get("km_done", 0.0))
        supplies = {k: 0 for k in world.ITEMS}
        supplies.update(d["supplies"])
        d["supplies"] = supplies
        return cls(**d)


def _split_train_leg(km: float) -> tuple[tuple[str, str], float]:
    """Where a party part-way from Winnipeg to Calgary is now that the train stops on the way
    (the old line was 1,330 km; the stops' legs add up to about the same)."""
    stops = ["winnipeg", "brandon", "regina", "medicine_hat", "calgary"]
    for a, b in zip(stops, stops[1:]):
        leg = next(l for l in world.LEGS if (l.start, l.end) == (a, b))
        if km < leg.km or b == "calgary":
            return (a, b), min(km, leg.km - 1)
        km -= leg.km
    raise AssertionError


def new_game(names: list[str], pictures: list[str] | None = None,
             details: list[dict] | None = None) -> Game:
    """A new journey for 2 to 5 travellers; the first is the diary keeper. `details`:
    each traveller's profession, age, gender and hometown (professions.py)."""
    from . import portraits, professions
    if not world.MIN_PARTY <= len(names) <= world.MAX_PARTY:
        raise ValueError(f"a party has {world.MIN_PARTY} to {world.MAX_PARTY} travellers")
    names = [n.strip() or f"Traveller {i + 1}" for i, n in enumerate(names)]
    pictures = pictures or portraits.default_party(len(names))
    details = details or [{} for _ in names]
    keep = ("profession", "age", "gender", "hometown")
    party = [Person(n, portrait=pic, **{k: d[k] for k in keep if k in d})
             for n, pic, d in zip(names, pictures, details)]
    g = Game(party=party, money=professions.start_money(details))
    g.supplies["ammo"] = world.BULLETS_EACH * len(names)

    def who(p: Person) -> str:
        bits = [professions.PROFESSIONS[p.profession].name.lower()] if p.profession else []
        bits += [f"from {p.hometown}"] if p.hometown else []
        return p.name + (f" ({', '.join(bits)})" if bits else "")
    g.write(f"We are in Winnipeg. Gold has been found in the Klondike, and we are "
            f"going! Our party: {', '.join(who(p) for p in party)}. We have ${g.money:,.0f}.")
    return g


def save_dir() -> Path:
    # before Dobrowney Games, Klondike Bound kept its save in ~/.local/share/klondike-bound
    return saves.game_dir("klondike", moved_from="klondike-bound")


def save_path() -> Path:
    return save_dir() / "save.json"


def save(game: Game, path: Path | None = None) -> Path:
    path = path or save_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(game.to_json(), encoding="utf-8")
    tmp.replace(path)
    return path


def load(path: Path | None = None) -> Game | None:
    path = path or save_path()
    try:
        return Game.from_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError):
        return None


def diary_text(game: Game) -> str:
    """The whole diary as plain text, for printing or keeping."""
    from .people import PEOPLE
    lines = ["KLONDIKE BOUND: the diary of " + game.leader.name, ""]
    for e in game.diary:
        d = date.fromisoformat(e.day)
        lines.append(f"{d:%B} {d.day}, {d.year}." + (" (my words)" if e.mine else ""))
        lines.append("  " + e.text)
        lines.append("")
    if game.stories:
        lines += ["", "STORIES WE COLLECTED", ""]
        for key in game.stories:
            p = PEOPLE[key]
            lines += [f"{p.name}, {world.PLACES[p.place].name}", "  " + p.story, ""]
    return "\n".join(lines)
