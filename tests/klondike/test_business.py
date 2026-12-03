"""Running a business in Dawson (#37): the five businesses, prices, stock, the season."""
import random
from datetime import date

import pytest

from dobrowney.games.klondike import autoplay, business as biz, dawson, engine, wages
from dobrowney.games.klondike.state import Game, new_game


def in_dawson(kind=None, day=date(1898, 8, 1), food=0, money=1000.0, n=3, jobs=None):
    g = new_game([f"P{i}" for i in range(n)],
                 details=[{"profession": j} for j in jobs] if jobs else None)
    g.place, g.day, g.money = "dawson", day, money
    g.supplies.update(food=food, tools=1)
    if kind:
        biz.start(g, kind)
    return g


class Calm(random.Random):
    """Nothing unexpected happens, and luck is always middling."""
    def random(self):
        return 0.99

    def uniform(self, a, b):
        return (a + b) / 2


# ---- starting ---------------------------------------------------------------------------
def test_open_a_business_offers_five_and_a_way_back():
    g = in_dawson()
    g.pending = "dawson"
    msgs = engine.choose(g, "business", Calm())
    assert g.pending == "business"
    assert [k for k, _ in msgs[0].choices] == list(biz.KINDS) + ["back"]
    msgs = engine.choose(g, "back", Calm())
    assert g.pending == "dawson" and msgs[0].choices == engine.dawson_choices(g)


def test_setting_up_costs_money_and_extra_food_becomes_stock():
    g = in_dawson(food=1000)
    biz.start(g, "bakery")
    keep = round(dawson.food_day(g) * 7 * biz.KEEP_WEEKS)
    assert g.money == 1000 - 150 and g.supplies["food"] == keep
    assert g.shop["stock"] == 1000 - keep and g.shop["debt"] == 0
    assert g.shop["price"] == biz.fair_price(g)


def test_the_bank_lends_what_youre_short_with_interest():
    g = in_dawson("newspaper", money=100)
    assert g.money == 0 and g.shop["debt"] == pytest.approx(150 * 1.1)
    for _ in range(3):
        engine.business_week(g, "open", Calm())
    assert g.shop["debt"] == 0 and g.money > 0


def test_no_flour_and_no_money_the_bank_buys_the_first_flour():
    g = in_dawson("bakery", money=0)
    assert g.shop["stock"] == biz.STOCK_LOT and g.shop["debt"] > 150 * 1.1
    assert biz.can_open(g) == ""


def test_a_store_in_winter_with_nothing_to_sell_says_so():
    g = in_dawson(day=date(1899, 1, 10), food=0)
    label = dict(biz.choices(g))["store"]
    assert "nothing to sell" in label
    biz.start(g, "store")
    assert "frozen" in biz.can_buy(g) and "no goods" in biz.can_open(g)


# ---- prices and customers ---------------------------------------------------------------------
def test_dearer_means_fewer_customers():
    g = in_dawson("laundry")
    fair = biz.fair_price(g)
    biz.set_price(g, fair)
    at_fair = biz.customers(g, Calm())
    biz.set_price(g, fair * 2)
    assert biz.customers(g, Calm()) == pytest.approx(at_fair / 4, abs=1)


def test_the_price_moves_in_steps_and_says_how_it_compares():
    g = in_dawson("laundry")
    assert biz.price_words(g) == "about what most places charge"
    biz.nudge_price(g, 4)
    assert g.shop["price"] == biz.fair_price(g) + 4 * 0.05
    assert biz.price_words(g) == "more than most places"
    biz.nudge_price(g, -100)
    assert g.shop["price"] == biz.price_step(g) and biz.price_words(g).startswith("much less")


def test_food_businesses_charge_more_when_food_is_scarce():
    hungry, fed = in_dawson("bakery", day=date(1898, 3, 1)), in_dawson("bakery")
    assert biz.fair_price(hungry) > 2 * biz.fair_price(fed)
    assert biz.fair_price(in_dawson("laundry", day=date(1898, 3, 1))) == \
        biz.fair_price(in_dawson("laundry"))


def test_a_week_open_sells_by_price_capacity_and_stock():
    g = in_dawson("bakery")
    stock, cap = g.shop["stock"], biz.capacity(g)
    msgs = engine.business_week(g, "open", Calm())
    row = g.shop["book"][0]
    assert cap == 3 * biz.KINDS["bakery"].per_worker
    assert row["sold"] == min(row["wanted"], cap, int(stock))
    assert g.shop["stock"] == stock - row["sold"]
    assert row["takings"] == pytest.approx(row["sold"] * g.shop["book"][0]["price"])
    assert msgs[0].title.startswith("Week 1") and "You sold" in msgs[0].text


def test_selling_out_says_charge_more_and_too_dear_says_so():
    g = in_dawson("laundry")
    biz.set_price(g, biz.fair_price(g) * 0.7)          # cheap: crowds
    msgs = engine.business_week(g, "open", Calm())
    assert "charge more" in msgs[0].text
    biz.set_price(g, biz.fair_price(g) * 2)            # dear: few customers
    msgs = engine.business_week(g, "open", Calm())
    assert "price too high" in msgs[0].text


def test_running_out_of_stock_says_buy_more():
    g = in_dawson("bakery")
    g.shop["stock"] = 50
    msgs = engine.business_week(g, "open", Calm())
    assert "ran out of flour" in msgs[0].text and g.shop["stock"] == 0
    assert "no flour" in biz.can_open(g).lower()


def test_buying_stock():
    g = in_dawson("bakery")
    stock, money = g.shop["stock"], g.money
    engine.business_buy(g)
    assert g.shop["stock"] == stock + biz.STOCK_LOT
    assert g.money == pytest.approx(money - biz.STOCK_LOT * biz.food_cost(g))
    with pytest.raises(engine.Refused):
        engine.business_buy(in_dawson("laundry"))           # no stock needed


def test_a_store_buys_only_from_a_steamboat():
    g = in_dawson("store")
    assert "steamboat" in biz.can_buy(g).lower()
    g.shop["boat"] = True
    price = biz.lot_price(g)
    assert price == pytest.approx(biz.STORE_LOT * biz.fair_price(g) * biz.WHOLESALE)
    engine.business_buy(g)
    assert g.shop["stock"] == biz.STORE_LOT


def test_steamboats_bring_prices_down():
    seen = set()
    for seed in range(60):
        g = in_dawson("store")
        g.shop["stock"] = 5000
        fair = biz.fair_price(g)
        msgs = engine.business_week(g, "open", random.Random(seed))
        titles = {m.title for m in msgs}
        seen |= titles
        if "A steamboat is in!" in titles:
            assert g.shop["boat"] and biz.fair_price(g) < fair and not biz.can_buy(g)
    assert {"A steamboat is in!", "No boats", "Fire!", "A stampede!", "Ouch!"} <= seen


def test_the_shopkeeper_brings_customers_and_the_busy_hour_too():
    plain, keeper = in_dawson("laundry"), in_dawson("laundry", jobs=["shopkeeper", "", ""])
    assert biz.customers(keeper, Calm()) == pytest.approx(biz.customers(plain, Calm()) * 1.25, abs=1)
    assert biz.customers(plain, Calm(), serve=1.0) > biz.customers(plain, Calm()) > \
        biz.customers(plain, Calm(), serve=0.0)


def test_stories_and_a_reporter_sell_newspapers():
    few, many = in_dawson("newspaper"), in_dawson("newspaper")
    many.stories = ["clerk", "rancher", "teamster", "sailor", "soapy", "packer"]
    reporter = in_dawson("newspaper", jobs=["reporter", "", ""])
    assert biz.customers(many, Calm()) > biz.customers(few, Calm())
    assert biz.customers(reporter, Calm()) > biz.customers(few, Calm()) * 1.25


def test_a_big_price_change_is_announced():
    g = in_dawson("bakery", day=date(1898, 6, 26), money=2000)    # food gets cheap in July
    msgs = engine.business_week(g, "open", Calm())
    assert any(m.title == "Prices are going down" for m in msgs)


def test_closing_for_a_week_rests():
    g = in_dawson("laundry")
    for p in g.living:
        p.health = 50
    msgs = engine.business_week(g, "rest", Calm())
    assert all(p.health > 50 for p in g.living) and g.shop["book"][0]["sold"] == 0
    assert any(f.startswith("town:") for f in g.flags) and len(msgs) == 2   # a Dawson sight


def test_twelve_weeks_then_closing_time():
    g = in_dawson("bakery", money=2000)
    g.shop["stock"] = 10_000
    for _ in range(biz.SEASON_WEEKS):
        msgs = engine.business_week(g, "open", Calm())
    assert g.over == "won" and not biz.active(g)
    assert msgs[-1].title == "Closing time" and "profit" in g.ending.lower()
    assert "half price" in g.ending                         # the leftover flour
    assert len(biz.book_rows(g)) == biz.SEASON_WEEKS
    with pytest.raises(engine.Refused):
        engine.business_week(g, "open", Calm())


def test_give_up_and_work_for_wages():
    g = in_dawson("store", day=date(1899, 1, 10), money=0)
    engine.business_week(g, "rest", Calm())
    msgs = engine.business_give_up(g)
    assert not g.shop and wages.active(g) and g.work["week"] == 2
    assert msgs[0].title == "Closed" and "11 weeks" in msgs[0].text


def test_saved_and_loaded_mid_season():
    g = in_dawson("roadhouse")
    engine.business_week(g, "open", Calm())
    g2 = Game.from_json(g.to_json())
    assert g2.shop == g.shop and biz.active(g2)


def test_a_question_waiting_when_saved_is_asked_again():
    g = in_dawson()
    g.pending = "business"
    g2 = Game.from_json(g.to_json())
    assert g2.pending == "business"


# ---- balance (the robot) ----------------------------------------------------------------------
def wealth(route, n=10, **kw):
    out = sorted(engine.score(autoplay.play(route, s, **kw))["wealth"] for s in range(n))
    return out[len(out) // 2]


@pytest.mark.parametrize("shop", list(biz.KINDS))
def test_a_careful_business_beats_a_careless_one(shop):
    for route in ("stikine", "white_pass"):
        careful = wealth(route, plan="business", shop=shop)
        careless = wealth(route, plan="business", shop=shop, careless=True)
        assert careful > careless, (route, careful, careless)


@pytest.mark.parametrize("shop", list(biz.KINDS))
def test_a_careful_business_beats_wages(shop):
    route = "white_pass" if shop == "store" else "stikine"       # (a store needs goods)
    assert wealth(route, plan="business", shop=shop) > wealth(route, plan="wages")


def test_a_careless_business_may_not_beat_wages():
    assert wealth("stikine", plan="business", shop="newspaper", careless=True) < \
        wealth("stikine", plan="wages")
