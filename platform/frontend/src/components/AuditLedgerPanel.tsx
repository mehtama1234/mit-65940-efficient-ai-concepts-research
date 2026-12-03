import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { LedgerDiffResponse, LedgerRunsResponse } from "../types/contracts";

export function AuditLedgerPanel({ refreshSignal }: { refreshSignal: number }) {
  const [moduleFilter, setModuleFilter] = useState<string>("");
  const [data, setData] = useState<LedgerRunsResponse | null>(null);
  const [selected, setSelected] = useState<number[]>([]);
  const [diff, setDiff] = useState<LedgerDiffResponse | null>(null);
  const [diffing, setDiffing] = useState(false);

  const load = async (mod: string) => {
    const res = await api.ledgerRuns(mod || undefined, 10);
    setData(res);
  };

  useEffect(() => {
    void load(moduleFilter);
  }, [moduleFilter, refreshSignal]);

  const toggleSelect = (id: number) => {
    setSelected((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= 2) return [prev[1], id];
      return [...prev, id];
    });
  };

  const runDiff = async () => {
    if (selected.length !== 2) return;
    setDiffing(true);
    try {
      const res = await api.ledgerDiff(selected[0], selected[1]);
      setDiff(res);
    } finally {
      setDiffing(false);
    }
  };

  const diffLatestTwo = async () => {
    if (!data || data.runs.length < 2) return;
    const pair = [data.runs[1].id, data.runs[0].id];
    setSelected(pair);
    setDiffing(true);
    try {
      const res = await api.ledgerDiff(pair[0], pair[1]);
      setDiff(res);
    } finally {
      setDiffing(false);
    }
  };

  return (
    <div className="card" style={{ marginTop: "1rem" }} data-testid="audit-ledger-card">
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.75rem", marginBottom: "0.75rem" }}>
        <div>
          <h2 style={{ margin: 0 }}>Experiment &amp; Verification Audit Ledger (SQLite)</h2>
          <div className="muted" style={{ fontSize: "0.84rem" }}>
            {data
              ? `${data.stats.total_runs} logged runs · ${data.stats.pass_rate_pct}% kill-gate pass rate · Select any 2 runs to diff metrics.`
              : "Loading SQLite audit ledger…"}
          </div>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem", alignItems: "center" }}>
          <select
            aria-label="Filter ledger by module"
            value={moduleFilter}
            onChange={(e) => setModuleFilter(e.target.value)}
            style={{ padding: "0.35rem 0.5rem" }}
          >
            <option value="">All Modules</option>
            <option value="mission_compiler">mission_compiler</option>
            <option value="mission_live_verify">mission_live_verify</option>
            <option value="serving">serving</option>
            <option value="live_router_bench">live_router_bench</option>
          </select>
          <button
            type="button"
            className="btn-secondary"
            data-testid="btn-diff-latest"
            onClick={() => void diffLatestTwo()}
            disabled={!data || data.runs.length < 2 || diffing}
          >
            {diffing ? "Diffing…" : "Diff Latest 2 Runs"}
          </button>
          {selected.length === 2 && (
            <button type="button" className="btn-primary" onClick={() => void runDiff()} disabled={diffing}>
              Diff #{selected[0]} vs #{selected[1]}
            </button>
          )}
          <a
            href="/api/v1/ledger/export.csv?limit=100"
            className="btn-secondary"
            style={{ textDecoration: "none", display: "inline-block" }}
          >
            Export CSV
          </a>
        </div>
      </div>

      {data && data.runs.length > 0 ? (
        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.82rem" }} data-testid="audit-ledger-table">
            <thead>
              <tr>
                <th style={{ textAlign: "left", padding: "0.35rem" }}>Pick</th>
                <th style={{ textAlign: "left", padding: "0.35rem" }}>Run</th>
                <th style={{ textAlign: "left", padding: "0.35rem" }}>Module</th>
                <th style={{ textAlign: "left", padding: "0.35rem" }}>Hardware</th>
                <th style={{ textAlign: "left", padding: "0.35rem" }}>Kill Gate</th>
                <th style={{ textAlign: "left", padding: "0.35rem" }}>Timestamp (UTC)</th>
              </tr>
            </thead>
            <tbody>
              {data.runs.map((r) => (
                <tr key={r.id} style={{ borderTop: "1px solid var(--border)" }}>
                  <td style={{ padding: "0.35rem" }}>
                    <input
                      type="checkbox"
                      checked={selected.includes(r.id)}
                      onChange={() => toggleSelect(r.id)}
                      aria-label={`Select run ${r.id}`}
                    />
                  </td>
                  <td style={{ padding: "0.35rem" }}><code>#{r.id}</code></td>
                  <td style={{ padding: "0.35rem" }}><code>{r.module}</code></td>
                  <td style={{ padding: "0.35rem" }}>{r.hardware_id}</td>
                  <td style={{ padding: "0.35rem", fontWeight: 700, color: r.passed_kill_criteria ? "var(--ok)" : "var(--warn)" }}>
                    {r.passed_kill_criteria ? "PASS" : "FAIL"}
                  </td>
                  <td style={{ padding: "0.35rem" }} className="muted">{r.created_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="muted">No logged runs yet.</p>
      )}

      {diff && (
        <div
          data-testid="audit-ledger-diff"
          style={{
            marginTop: "0.75rem",
            padding: "0.7rem",
            borderRadius: "8px",
            border: "1px solid var(--border)",
            background: "var(--bg-subtle, rgba(128,128,128,0.05))",
            overflowX: "auto",
          }}
        >
          <div style={{ fontWeight: 700, fontSize: "0.86rem", marginBottom: "0.4rem" }}>
            Run Diff: #{diff.run_a.id} ({diff.run_a.hardware_id}) → #{diff.run_b.id} ({diff.run_b.hardware_id}) · {diff.changed_count} changed fields
          </div>
          {diff.deltas.length === 0 ? (
            <div className="muted" style={{ fontSize: "0.82rem" }}>Identical summary metrics across both runs.</div>
          ) : (
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.8rem" }}>
              <thead>
                <tr>
                  <th style={{ textAlign: "left", padding: "0.3rem" }}>Metric</th>
                  <th style={{ textAlign: "left", padding: "0.3rem" }}>Run #{diff.run_a.id}</th>
                  <th style={{ textAlign: "left", padding: "0.3rem" }}>Run #{diff.run_b.id}</th>
                  <th style={{ textAlign: "right", padding: "0.3rem" }}>Delta</th>
                </tr>
              </thead>
              <tbody>
                {diff.deltas.slice(0, 12).map((d) => (
                  <tr key={d.metric} style={{ borderTop: "1px solid var(--border)" }}>
                    <td style={{ padding: "0.3rem" }}><code>{d.metric}</code></td>
                    <td style={{ padding: "0.3rem" }}>{String(d.run_a_val ?? "—")}</td>
                    <td style={{ padding: "0.3rem" }}>{String(d.run_b_val ?? "—")}</td>
                    <td style={{ padding: "0.3rem", textAlign: "right" }}>
                      {d.delta !== null ? (d.delta > 0 ? `+${d.delta}` : String(d.delta)) : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
