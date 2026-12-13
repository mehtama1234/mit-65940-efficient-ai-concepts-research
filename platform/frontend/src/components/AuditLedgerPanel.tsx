import { useEffect, useState } from "react";
import { ScLedgerBoard } from "@mehtama1234/signal-desk-ui/boards/ScLedger";
import { EvSealedBoard } from "@mehtama1234/signal-desk-ui/boards/EvSealed";
import { api } from "../api/client";
import type {
  LedgerDiffResponse,
  LedgerRun,
  LedgerRunsResponse,
} from "../types/contracts";
import { AuditReplayDrawer } from "./audit/AuditReplayDrawer";
import {
  AUDIT_MODULE_OPTIONS,
  buildLedgerCsvExportUrl,
  buildReplayShareUrl,
  formatDeltaValue,
  formatDiffDriftReason,
  formatKillGateStatus,
  type DriftFeedbackTarget,
  type ReferenceBoardMode,
} from "./audit/auditHelpers";

export function AuditLedgerPanel({ refreshSignal }: { refreshSignal: number }) {
  const [moduleFilter, setModuleFilter] = useState<string>("");
  const [data, setData] = useState<LedgerRunsResponse | null>(null);
  const [loadError, setLoadError] = useState<string>("");
  const [selected, setSelected] = useState<number[]>([]);
  const [diff, setDiff] = useState<LedgerDiffResponse | null>(null);
  const [diffing, setDiffing] = useState(false);

  const [replayRun, setReplayRun] = useState<LedgerRun | null>(null);
  const [driftTarget, setDriftTarget] = useState<DriftFeedbackTarget | null>(null);
  const [showReferenceBoards, setShowReferenceBoards] = useState<ReferenceBoardMode>("none");

  const load = async (mod: string) => {
    setLoadError("");
    try {
      const res = await api.ledgerRuns(mod || undefined, 10);
      setData(res);
      const urlRunId = Number(new URLSearchParams(window.location.search).get("run_id") || "");
      if (urlRunId > 0) {
        const matched = res.runs.find((r) => r.id === urlRunId);
        if (matched) setReplayRun(matched);
      }
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : String(err));
    }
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

  const executeDiff = async (runA: number, runB: number) => {
    setDiffing(true);
    setLoadError("");
    try {
      const res = await api.ledgerDiff(runA, runB);
      setDiff(res);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : String(err));
    } finally {
      setDiffing(false);
    }
  };

  const runDiff = async () => {
    if (selected.length !== 2) return;
    await executeDiff(selected[0], selected[1]);
  };

  const diffLatestTwo = async () => {
    if (!data || data.runs.length < 2) return;
    const pair = [data.runs[1].id, data.runs[0].id];
    setSelected(pair);
    await executeDiff(pair[0], pair[1]);
  };

  const openReplay = (run: LedgerRun) => {
    setReplayRun(run);
    try {
      const shareUrl = buildReplayShareUrl(window.location.href, run.id);
      window.history.replaceState({}, "", shareUrl);
    } catch {
      // ignore
    }
  };

  const openDriftForm = (runId: number, defaultReason: string) => {
    setDriftTarget({ runId, defaultReason });
  };

  return (
    <div className="card" style={{ marginTop: "1rem" }} data-testid="audit-ledger-card">
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.75rem", marginBottom: "0.75rem" }}>
        <div>
          <h2 style={{ margin: 0 }}>Experiment &amp; Verification Audit Ledger (SQLite)</h2>
          <div className="muted" style={{ fontSize: "0.84rem" }}>
            {data
              ? `${data.stats.total_runs} logged runs · ${data.stats.pass_rate_pct}% kill-gate pass rate · Select any 2 runs to diff metrics or inspect provenance.`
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
            {AUDIT_MODULE_OPTIONS.map((opt) => (
              <option key={opt.value || "all"} value={opt.value}>
                {opt.label}
              </option>
            ))}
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
            href={buildLedgerCsvExportUrl(100)}
            className="btn-secondary"
            style={{ textDecoration: "none", display: "inline-block" }}
          >
            Export CSV
          </a>
        </div>
      </div>

      {loadError && (
        <div className="drawer" role="alert" style={{ borderColor: "var(--danger)", marginBottom: "0.75rem" }}>
          {loadError}
        </div>
      )}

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
                <th style={{ textAlign: "right", padding: "0.35rem" }}>Replay</th>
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
                    {formatKillGateStatus(r.passed_kill_criteria)}
                  </td>
                  <td style={{ padding: "0.35rem" }} className="muted">{r.created_at}</td>
                  <td style={{ padding: "0.35rem", textAlign: "right" }}>
                    <button
                      type="button"
                      className="btn-secondary"
                      data-testid={`btn-inspect-run-${r.id}`}
                      style={{ padding: "0.2rem 0.55rem", fontSize: "0.78rem" }}
                      onClick={() => openReplay(r)}
                    >
                      Inspect
                    </button>
                  </td>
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
          <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.5rem", marginBottom: "0.4rem" }}>
            <div style={{ fontWeight: 700, fontSize: "0.86rem" }}>
              Run Diff: #{diff.run_a.id} ({diff.run_a.hardware_id}) → #{diff.run_b.id} ({diff.run_b.hardware_id}) · {diff.changed_count} changed fields
            </div>
            <button
              type="button"
              className="btn-primary"
              data-testid="btn-propose-drift-feedback"
              onClick={() => openDriftForm(diff.run_b.id, formatDiffDriftReason(diff))}
            >
              Propose Drift Feedback to Atlas
            </button>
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
                      {formatDeltaValue(d.delta)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      <AuditReplayDrawer
        replayRun={replayRun}
        onCloseReplay={() => setReplayRun(null)}
        driftTarget={driftTarget}
        onOpenDriftForm={openDriftForm}
        onCloseDriftForm={() => setDriftTarget(null)}
        onProposalCreated={() => void load(moduleFilter)}
      />

      <div style={{ marginTop: "0.9rem", paddingTop: "0.75rem", borderTop: "1px solid var(--border)" }}>
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: "0.5rem" }}>
          <span className="muted" style={{ fontSize: "0.82rem" }}>
            Signal Desk UI Reference Boards (<code>@mehtama1234/signal-desk-ui</code>)
          </span>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem" }}>
            <button
              type="button"
              className="btn-secondary"
              data-testid="btn-toggle-scledger-board"
              onClick={() => setShowReferenceBoards((prev) => (prev === "ledger" ? "none" : "ledger"))}
            >
              {showReferenceBoards === "ledger" ? "Hide Hash-Chain Board (ScLedger)" : "Inspect Hash-Chain Board (ScLedger)"}
            </button>
            <button
              type="button"
              className="btn-secondary"
              data-testid="btn-toggle-evsealed-board"
              onClick={() => setShowReferenceBoards((prev) => (prev === "sealed" ? "none" : "sealed"))}
            >
              {showReferenceBoards === "sealed" ? "Hide Sealed Predictions Board (EvSealed)" : "Inspect Sealed Predictions Board (EvSealed)"}
            </button>
          </div>
        </div>
        {showReferenceBoards === "ledger" && (
          <div style={{ marginTop: "0.75rem", overflowX: "auto" }} data-testid="signal-desk-scledger-board">
            <ScLedgerBoard changed={0} root />
          </div>
        )}
        {showReferenceBoards === "sealed" && (
          <div style={{ marginTop: "0.75rem", overflowX: "auto" }} data-testid="signal-desk-evsealed-board">
            <EvSealedBoard />
          </div>
        )}
      </div>
    </div>
  );
}
