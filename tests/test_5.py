from test_2 import client, headers, post

from atlas.contract import generate


def findings():
    return client.get("/v1/findings", headers=headers()).json()


def change(e, n, value):
    return dict(
        e, revision=n, event="edit" + str(n), data=dict(e["data"], encrypted=value)
    )


def test_policy():
    a = generate()[0]
    post(generate()[:4])
    bad = change(a, 2, False)
    post([bad, bad])
    (f,) = findings()
    assert f["services"] == ["billing"] and f["status"] == "open"
    post([change(a, 3, True)])
    assert findings()[0]["status"] == "resolved"
