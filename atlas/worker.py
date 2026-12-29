import sys

from atlas.contract import digest
from atlas.db import db
from atlas.sandbox import require, step


def tick(t, key, requested="next"):
    with db(t) as c:
        c.execute("select pg_advisory_xact_lock(hashtext(%s))", (t,))
        p = c.execute("select * from plans where id=%s for update", (key,)).fetchone()
        require(p)
        action = {"approved": "apply", "applied_to_sandbox": "verify"}.get(p["state"])
        if requested == "rollback" and p["state"] == "applied_to_sandbox":
            action = "rollback"
        elif requested not in ("next", action):
            return p["state"]
        if not action:
            return p["state"]
        return step(c, t, "operator", action, key, p["digest"])["state"]


def bundle(t):
    with db(t) as c:
        rows = c.execute("""select p.id,p.resource,p.digest,p.state,p.reviewer,
        p.before_doc->'data'->'encrypted' as before,p.after_doc->'data'->'encrypted' as after,
        jsonb_agg(jsonb_build_object('actor',a.actor,'state',a.state,'at',a.at_time) order by a.seq) as transitions
        from plans p join audit a using(tenant,id) group by p.tenant,p.id order by p.id""").fetchall()
    body = dict(tenant=t, rule="v1/encrypted", records=rows)
    return dict(body, sha256=digest(body))


def summary(data, ids, graph=False):
    def render(state):
        selected = [r for r in state["records"] if r["id"] in ids]
        return {
            "text": "\n".join(
                f"{r['id']} · {r['resource']} · {r['state']}" for r in selected
            )
            or "No matching evidence."
        }

    if graph:
        from langgraph.graph import END, START, StateGraph

        g = StateGraph(dict)
        g.add_node("cite", render)
        g.add_edge(START, "cite")
        g.add_edge("cite", END)
        return g.compile().invoke(data)["text"]
    return render(data)["text"]


if __name__ == "__main__":
    print(tick(*sys.argv[1:]))
