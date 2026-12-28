from atlas.api import smoke


def test_smoke():
    assert smoke() == {"tenant": "north", "resources": 4}
