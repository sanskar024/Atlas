import random

from atlas.api import ingest
from atlas.bench import dataset
from atlas.contract import generate
from atlas.db import db, verify


def test_failures():
    assert len(list(dataset(16, 3))) == 64
    randomizer = random.Random(42)
    for t in ("north", "south"):
        base = [r for r in generate() if r["tenant"] == t]
        ingest(t, base)
        edits = [
            dict(
                base[0],
                revision=n,
                event=f"mod{n}",
                data=dict(base[0]["data"], encrypted=n % 2 == 0),
            )
            for n in range(2, 12)
        ]
        randomizer.shuffle(edits)
        ingest(t, edits + edits)
        with db(t) as c:
            assert verify(c)
            assert c.execute("select count(*) n from live").fetchone()["n"] == 4
            assert (
                c.execute("select rev from live where id='archive'").fetchone()["rev"]
                == 11
            )
            assert {r["tenant"] for r in c.execute("select tenant from visible")} == {t}
            assert c.execute("select count(*) n from events").fetchone()["n"] == 14


def test_concurrent_revisions():
    from concurrent.futures import ThreadPoolExecutor

    e = generate()[0]

    def send(i):
        return ingest("north", [dict(e, event=f"concurrent{i}", revision=i)])

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(send, [3, 2, 5, 4]))
    with db("north") as c:
        assert verify(c)
        assert c.execute("select rev from live").fetchone()["rev"] == 5
        assert c.execute("select count(*) n from events").fetchone()["n"] == 4
