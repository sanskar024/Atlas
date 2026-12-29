import json

from atlas.contract import generate, manifest, parse


def test_contract():
    e = generate()[0]
    assert manifest() == json.load(open("manifest.json"))
    assert parse(dict(e, version="2.0")) is None
    assert parse(dict(e, data={"password": "hide"})).data == {}
    assert len(generate()) == 8
