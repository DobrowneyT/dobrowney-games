"""The busy hour (core/serving.py): customers at a counter."""
import random

from dobrowney.core.serving import Counter, sales_factor, verdict

GOODS = ["bread", "pie", "buns"]


def run(counter, seconds, serve=True, dt=0.1):
    for _ in range(int(seconds / dt)):
        counter.step(dt)
        if serve:
            for c in list(counter.customers):
                if c.waited > 1.0:
                    counter.serve(c.want)


def test_customers_come_and_wait_at_free_spots():
    c = Counter(GOODS, random.Random(1))
    run(c, 6, serve=False)
    assert 2 <= len(c.customers) <= 4
    assert len({x.spot for x in c.customers}) == len(c.customers)
    assert all(x.want in GOODS for x in c.customers)


def test_customers_give_up_if_nobody_serves_them():
    c = Counter(GOODS, random.Random(2))
    run(c, 30, serve=False)
    assert c.lost >= 6 and c.served == 0 and c.score() == 0


def test_the_longest_waiting_customer_is_served_first():
    c = Counter(GOODS, random.Random(3))
    run(c, 6, serve=False)
    c.customers[0].want = c.customers[1].want = "pie"
    c.customers[0].waited, c.customers[1].waited = 2.0, 4.0
    first = c.customers[1]
    assert c.serve("pie") is first and c.served == 1


def test_picking_what_nobody_wants_is_a_mistake():
    c = Counter(GOODS, random.Random(4))
    assert c.serve("pie") is None and c.mistakes == 1


def test_quick_service_is_a_perfect_hour():
    c = Counter(GOODS, random.Random(5))
    run(c, 70)
    assert c.done and c.served > 15 and c.lost == 0
    assert c.score() == 1.0 and sales_factor(1.0) == 1.25
    assert c.serve("pie") is None                # closed


def test_what_the_hour_means():
    assert sales_factor(0.5) == 1.0 and sales_factor(0) == 0.75
    assert verdict(0.95).startswith("Wonderful") and verdict(0.2).startswith("Lots")
