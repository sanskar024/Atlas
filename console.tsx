import { useState as state } from "react";
import { createRoot } from "react-dom/client";
import {
  Layers3,
  ArrowUpRight,
  Download,
  LogOut,
  RefreshCw,
  Box,
  Network,
  ShieldCheck,
  History,
  Database,
  ChevronRight,
  KeyRound,
} from "lucide-react";
import "./console.css";
type R = {
  id: string;
  owner: string | null;
  source: string;
  kind: string;
  revision: number;
  event: string;
  data?: Record<string, unknown>;
};
type F = {
  fingerprint: string;
  rule: string;
  score: number;
  status: string;
  acknowledged: boolean;
  evidence: { actual: unknown; desired: unknown };
  id: string;
  services: string[];
};
type Plan = {
  id: string;
  resource: string;
  state: string;
  snippet: string;
  digest: string;
};
type Edge = { id: string; target: string; relation: string; rev: number };
type View = {
  tenant: string;
  role: string;
  rows: R[];
  findings: F[];
  plans: Plan[];
  edges: Edge[];
  history: R[];
  pending: number;
};
const labels: Record<string, string> = {
  proposed: "Review",
  reviewed: "Approve",
  approved: "Apply",
  applied_to_sandbox: "Verify",
  verified: "Rollback",
};
function Logo() {
  return (
    <b className="logo">
      <Layers3 size={29} /> Atlas
    </b>
  );
}
function App() {
  const [key, K] = state(""),
    [v, V] = state<View>(),
    [busy, B] = state(false),
    [error, E] = state(""),
    [sel, S] = state("archive"),
    [query, Q] = state(""),
    [kind, T] = state(""),
    [time, H] = state(0);
  async function call(path: string, post = false) {
    const r = await fetch("/v1/" + path, {
      method: post ? "POST" : "GET",
      headers: { Authorization: "Bearer " + key },
      signal: AbortSignal.timeout(10000),
    });
    if (!r.ok)
      throw Error(
        r.status === 401
          ? "Check the local access token."
          : r.status === 409
            ? "This review is stale or expired. Create a new proposal."
            : "Request denied or unavailable (" + r.status + ")",
      );
    return r.json();
  }
  async function load(id = sel, action = "") {
    B(true);
    E("");
    try {
      if (action) await call(action, true);
      const session = await call("session");
      const rows: R[] = [];
      let cursor = "";
      do {
        const page = await call(
          "resources?limit=100&cursor=" + encodeURIComponent(cursor),
        );
        rows.push(...page.items);
        cursor = page.cursor;
      } while (cursor && rows.length < 1000);
      if (!rows.some((r) => r.id === id)) id = rows[0]?.id || "";
      const findings = await call("findings"),
        plans = await call("plans"),
        projection = await call("projections");
      const edges = id
          ? (await call("resources/" + id + "/dependencies")).edges
          : [],
        history = id ? await call("resources/" + id + "/history") : [];
      V({
        ...session,
        rows,
        findings,
        plans,
        history,
        edges,
        pending: projection.kafka.pending + projection.clickhouse.pending,
      });
      S(id);
      H(Math.max(0, history.length - 1));
    } catch (e) {
      E((e as Error).message);
    } finally {
      B(false);
    }
  }
  async function download() {
    try {
      const blob = new Blob([JSON.stringify(await call("evidence"), null, 2)], {
        type: "application/json",
      });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "atlas-evidence.json";
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) {
      E((e as Error).message);
    }
  }
  if (!v)
    return (
      <main className="login">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            load();
          }}
        >
          <Logo />
          <h1>Open inventory</h1>
          <p>
            Enter a local tenant token to inspect the synthetic environment.
          </p>
          <input
            aria-label="Token"
            type="password"
            value={key}
            onChange={(e) => K(e.target.value)}
            required
          />
          <button className="primary" disabled={busy}>
            <KeyRound />
            {busy ? "Connecting…" : "Connect"}
          </button>
          <aside>{error}</aside>
        </form>
      </main>
    );
  const rows = v.rows.filter(
    (r) =>
      (!kind || r.kind === kind) &&
      (r.id + " " + r.owner).toLowerCase().includes(query.toLowerCase()),
  );
  const open = v.findings.filter((f) => f.status === "open");
  const plan = v.plans.find((p) => p.resource === sel);
  const event = v.history[time];
  const operator = v.role === "operator";
  return (
    <>
      <header>
        <nav>
          <Logo />
          <span> / </span>
          <strong>{v.tenant}</strong>
          <small>{v.role}</small>
          <i />
          <button onClick={download}>
            <Download />
            Export
          </button>
          <button
            title="Switch account"
            disabled={busy}
            onClick={() => {
              V(undefined);
              K("");
              E("");
              Q("");
              T("");
            }}
          >
            <LogOut />
          </button>
        </nav>
      </header>
      <main aria-busy={busy}>
        <section className="lead">
          <div>
            <label>WORKSPACE / OVERVIEW</label>
            <h1>Cloud inventory</h1>
          </div>
          <i />
          <button disabled={busy} onClick={() => load()}>
            <RefreshCw />
            {busy ? "Loading…" : "Refresh"}
          </button>
        </section>
        {error && <aside role="alert">{error}</aside>}
        <section className="stats">
          <article>
            <Box />
            Resources
            <b>
              {v.rows.length}
              {v.rows.length === 1000 ? "+" : ""}
            </b>
          </article>
          <article>
            <ShieldCheck />
            Open findings
            <b className={open.length ? "warn" : ""}>{open.length}</b>
          </article>
          <article>
            <Network />
            Impacted services
            <b>{new Set(open.flatMap((f) => f.services)).size}</b>
          </article>
          <article>
            <Database />
            Optional projections
            <b className="sm">
              {v.pending ? "Stale · " + v.pending + " pending" : "Current"}
            </b>
          </article>
        </section>
        <div className="grid">
          <div>
            <article>
              <h2>
                Inventory <i />
                <small>By owner</small>
              </h2>
              <section>
                <input
                  placeholder="Filter resources"
                  value={query}
                  onChange={(e) => Q(e.target.value)}
                />
                <select
                  aria-label="Kind"
                  value={kind}
                  onChange={(e) => T(e.target.value)}
                >
                  <option value="">All types</option>
                  {Array.from(new Set(v.rows.map((r) => r.kind))).map((k) => (
                    <option key={k}>{k}</option>
                  ))}
                </select>
              </section>
              {!rows.length && <p>No matching resources.</p>}
              {Array.from(new Set(rows.map((r) => r.owner))).map((o) => (
                <div key={o || "-"}>
                  <h3>{o || "Unassigned"}</h3>
                  {rows
                    .filter((r) => r.owner === o)
                    .map((r) => (
                      <button
                        disabled={busy}
                        key={r.id}
                        className={"row " + (sel === r.id ? "selected" : "")}
                        onClick={() => load(r.id)}
                      >
                        <Box />
                        {r.id}
                        <i />
                        {open.some((f) => f.id === r.id) && <em />}
                        <span>
                          {r.kind} · {r.source}
                        </span>
                        <ChevronRight />
                      </button>
                    ))}
                </div>
              ))}
            </article>
            <article>
              <h2>
                <Network />
                Dependencies
              </h2>
              {v.edges.length ? (
                v.edges.map((e) => (
                  <button
                    disabled={busy}
                    className="row"
                    key={JSON.stringify(e)}
                    onClick={() => load(e.target)}
                  >
                    {e.id}
                    <span>
                      {e.relation} · r{e.rev}
                    </span>
                    {e.target}
                    <ArrowUpRight />
                  </button>
                ))
              ) : (
                <p>No outgoing links for {sel || "this selection"}.</p>
              )}
            </article>
          </div>
          <div>
            <article>
              <h2>
                <ShieldCheck />
                Policy evidence <i />
                <small>{sel}</small>
              </h2>
              {!v.findings.some((f) => f.id === sel) && (
                <p>No findings for this resource.</p>
              )}
              {v.findings
                .filter((f) => f.id === sel)
                .map((f) => (
                  <div key={f.fingerprint}>
                    <section>
                      <strong>{f.rule}</strong>
                      <i />
                      <span className="warn">
                        {f.status} · score {f.score}
                      </span>
                    </section>
                    <p>
                      Observed {String(f.evidence.actual)} · Desired{" "}
                      {String(f.evidence.desired ?? "unspecified")}
                      <br />
                      Affected services · {f.services.join(", ") || "None"}
                    </p>
                    <section>
                      {f.acknowledged ? (
                        <small>Acknowledged</small>
                      ) : (
                        operator &&
                        f.status === "open" && (
                          <button
                            disabled={busy}
                            onClick={() =>
                              load(sel, "findings/" + f.fingerprint + "/ack")
                            }
                          >
                            Acknowledge
                          </button>
                        )
                      )}
                      {operator &&
                        f.rule === "v1/encrypted" &&
                        f.evidence.actual === false &&
                        f.status === "open" && (
                          <button
                            className="primary"
                            disabled={busy}
                            onClick={() =>
                              load(sel, "plans/" + sel + "/propose")
                            }
                          >
                            Propose fix
                          </button>
                        )}
                    </section>
                  </div>
                ))}
            </article>
            {plan && (
              <article>
                <h2>
                  Sandbox review <i />
                  <small>{plan.state}</small>
                </h2>
                <section className="diff">
                  <div>
                    Before
                    <br />
                    encrypted = false
                  </div>
                  <div>
                    After
                    <br />
                    encrypted = true
                  </div>
                </section>
                <details>
                  <summary>Terraform preview</summary>
                  <pre>{plan.snippet}</pre>
                </details>
                {labels[plan.state] &&
                  (v.role ===
                  (["proposed", "reviewed"].includes(plan.state)
                    ? "reviewer"
                    : "operator") ? (
                    <button
                      disabled={busy}
                      className="primary"
                      onClick={() =>
                        load(
                          sel,
                          "plans/" +
                            plan.id +
                            "/" +
                            labels[plan.state].toLowerCase() +
                            "?proof=" +
                            plan.digest,
                        )
                      }
                    >
                      {labels[plan.state]}
                    </button>
                  ) : (
                    <p>
                      Switch to the{" "}
                      {["proposed", "reviewed"].includes(plan.state)
                        ? "reviewer"
                        : "operator"}{" "}
                      to continue.
                    </p>
                  ))}
              </article>
            )}
            <article>
              <h2>
                <History />
                Revision history
                <i />
                <small>{v.history.length} events</small>
              </h2>
              {event && (
                <>
                  <div className="chart" aria-label="Revision trend">
                    {v.history.map((r, j) => (
                      <button
                        key={r.event}
                        title={"Revision " + r.revision}
                        className={j === time ? "active" : ""}
                        style={{
                          height: Math.max(
                            5,
                            (60 * r.revision) /
                              Math.max(...v.history.map((x) => x.revision)),
                          ),
                        }}
                        onClick={() => H(j)}
                      />
                    ))}
                  </div>
                  <input
                    aria-label="Timeline"
                    type="range"
                    min={0}
                    max={v.history.length - 1}
                    value={time}
                    onChange={(e) => H(+e.target.value)}
                  />
                  <p>
                    Revision {event.revision} · {event.event}
                  </p>
                  <pre>{JSON.stringify(event.data ?? event, null, 2)}</pre>
                </>
              )}
            </article>
          </div>
        </div>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
