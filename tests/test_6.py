import random

from test_2 import post
from test_5 import change

from atlas.contract import generate
from atlas.db import db
from atlas.policy import evaluate
from atlas.projection import lag, replay


def test_parity():
    rng = random.Random(42)
    a = generate()[0]
    post(generate()[:4])
    for i in range(2, 8):
        post([dict(change(a, i, rng.choice([True, False])), version="1.1")])
        with db("north") as c:

            def state():
                return c.execute(
                    "select fingerprint,status,services,score from findings order by 1"
                ).fetchall()

            before = state()
            evaluate(c, "north", "archive")
            assert before == state()
    with db("north") as c:
        assert replay(c, "north", "test", lambda _: 1 / 0) == 0
        assert lag(c, "test") > 0
    seen = set()
    with db("north") as c:
        assert replay(c, "north", "test", lambda r: seen.add(r["event"])) == 10
        assert lag(c, "test") == 0 and len(seen) == 10
