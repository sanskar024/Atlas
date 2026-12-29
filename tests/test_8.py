from atlas.worker import tick, bundle, summary
from atlas.contract import generate
from test_2 import post
from test_5 import change
from test_7 import approved
import json


def test_restart():
    e = change(generate()[0], 2, False)
    e["data"]["token"] = "never-store"
    post([e])
    p = approved()
    assert tick("north", p["id"]) == "applied_to_sandbox"
    assert tick("north", p["id"]) == "verified"
    assert tick("north", p["id"]) == "verified"
    result = bundle("north")
    assert "never-store" not in json.dumps(result)
    assert summary(result, ["invented"]) == "No matching evidence."
    assert "verified" in summary(result, [p["id"]])
    assert not bundle("south")["records"]
