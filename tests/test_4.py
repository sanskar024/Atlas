from test_2 import client, headers, post

from atlas.contract import generate


def graph(t="north"):
    return client.get("/v1/resources/billing/dependencies", headers=headers(t)).json()[
        "edges"
    ]


def test_graph():
    a, b, c, d = generate()[:4]
    post([dict(a, data={"depends_on": "billing"}), b, c, d])
    assert {e["target"] for e in graph()} == {"archive", "production", "team"}
    assert not graph("south")
    x = dict(b, type="delete", revision=2, event="gone")
    del x["data"]
    post([x])
    assert "team" not in {e["target"] for e in graph()}
