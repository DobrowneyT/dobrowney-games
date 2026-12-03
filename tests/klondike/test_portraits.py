"""Everyone has a picture: old photographs, small, credited."""
import json

import pytest

from dobrowney.core import assets
from dobrowney.core.assets import ROOT
from dobrowney.games.klondike import portraits, state
from dobrowney.games.klondike.people import PEOPLE

PICS = assets.asset("klondike", "portraits")


def test_every_picture_is_there_small_and_credited():
    credits = (ROOT / "CREDITS.md").read_text()
    wanted = set(portraits.everyone())
    files = {str(p.relative_to(PICS).with_suffix("")) for p in PICS.rglob("*.jpg")}
    assert wanted == files
    for name in wanted:
        assert (PICS / f"{name}.jpg").stat().st_size < 30_000, name
        assert f"`{name}.jpg`" in credits, name


def test_the_build_data_matches_and_has_sources():
    data = json.loads((ROOT / "tools" / "klondike_portraits.json").read_text())
    assert set(data) == set(portraits.everyone())
    for name, d in data.items():
        assert d["file"].startswith("File:") and d["page"].startswith("https://commons.wikimedia.org/")
        assert d["licence"].lower().replace(" ", "") in ("publicdomain", "cc0", "norestrictions"), name
        x0, y0, x1, y1 = d["box"]
        assert 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1, name


def test_everyone_you_meet_has_a_picture():
    assert {portraits.person(k) for k in PEOPLE} <= set(portraits.everyone())
    assert set(portraits.SPEAKERS.values()) <= set(portraits.everyone())


def test_party_pictures_by_gender_and_age():
    for g in portraits.GENDERS:
        for a in portraits.AGES:
            assert sum(1 for p in portraits.PARTY if f"/{g}-{a}-" in p) == portraits.PER_SET


@pytest.mark.parametrize("n", [2, 3, 5])
def test_a_new_party_gets_pictures_and_keeps_them(n, tmp_path):
    g = state.new_game([f"P{i}" for i in range(n)])
    assert all(p.portrait in portraits.PARTY for p in g.party)
    assert len({p.portrait for p in g.party}) == n                 # all different
    back = state.load(state.save(g, tmp_path / "s.json"))
    assert [p.portrait for p in back.party] == [p.portrait for p in g.party]


def test_choosing_a_picture_goes_round():
    first = portraits.PARTY[0]
    assert portraits.step(first, -1) == portraits.PARTY[-1]
    pic = first
    for _ in range(len(portraits.PARTY)):
        pic = portraits.step(pic, 1)
    assert pic == first


def test_old_saves_without_pictures_still_load(tmp_path):
    g = state.new_game(["A", "B"])
    d = json.loads(g.to_json())
    for p in d["party"]:
        del p["portrait"]
    assert state.Game.from_json(json.dumps(d)).party[0].portrait == ""


def test_four_faces_to_choose_from_in_every_set():
    assert portraits.PER_SET == 4 and len(portraits.PARTY) == 24      # #43
    assert portraits.step_in_set("party/man-older-4", 1) == "party/man-older-1"


def test_marie_is_a_metis_woman_of_the_time():
    data = json.loads((ROOT / "tools" / "klondike_portraits.json").read_text())
    marie = data["people/scow"]
    assert "Métis" in marie["file"] and marie["date"].endswith("1886")    # #43, Topley


def test_the_build_tool_makes_every_look_the_same_size():
    """tools/make_klondike_portraits.py (needs numpy and Pillow: skipped without them)."""
    pytest.importorskip("numpy")
    Image = pytest.importorskip("PIL.Image")
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "make_portraits", ROOT / "tools" / "make_klondike_portraits.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    photo = Image.open(PICS / "people" / "steele.jpg").convert("RGB")
    assert set(tool.LOOKS) == {"sepia", "painted", "pixel"} and tool.LOOK == "sepia"
    looks = {k: f(photo, "people/steele") for k, f in tool.LOOKS.items()}
    for img in looks.values():
        assert img.size == tool.SIZE and img.mode == "RGB"
    assert len(set(looks["pixel"].getdata())) <= len(tool.PALETTE)      # few colours
    big = looks["pixel"].resize(tool.PIXEL, Image.NEAREST).resize(tool.SIZE, Image.NEAREST)
    assert list(big.getdata()) == list(looks["pixel"].getdata())        # big square pixels
