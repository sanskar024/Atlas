import json
from pathlib import Path

from atlas.contract import generate


def write(directory):
    for t in ("north", "south"):
        root = directory / t
        root.mkdir(parents=True, exist_ok=True)
        rows = [r for r in generate() if r["tenant"] == t]
        for i, page in enumerate(
            [
                {"Resources": rows[:2]},
                {"items": [{"spec": e} for e in rows[2:]]},
                {
                    "planned_values": {
                        "root_module": {
                            "resources": [
                                {"values": dict(rows[0], event="plan", source="tf")}
                            ]
                        }
                    }
                },
            ],
            1,
        ):
            (root / f"{i}.json").write_text(json.dumps(page))


if __name__ == "__main__":
    write(Path("fixtures"))
