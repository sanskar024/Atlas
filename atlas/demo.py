import os
import sys

from atlas.api import ingest, token
from atlas.contract import generate
from atlas.db import migrate


def seed():
    migrate()
    for t in ("north", "south"):
        rows = [r for r in generate() if r["tenant"] == t]
        if t == "north":
            e = rows[0]
            rows.append(
                dict(
                    e,
                    revision=2,
                    event="unencrypted",
                    data=dict(e["data"], encrypted=False),
                )
            )
        print(t, ingest(t, rows))


if __name__ == "__main__":
    if sys.argv[1:]:
        if not os.getenv("ATLAS_KEY"):
            raise SystemExit("Set ATLAS_KEY for this local session")
        print(token(*sys.argv[1:]))
    else:
        seed()
