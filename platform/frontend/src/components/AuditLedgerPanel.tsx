import { useEffect, useState } from "react";
import { StateBanner } from "@mehtama1234/signal-desk-ui/finance";
import { ScLedgerBoard } from "@mehtama1234/signal-desk-ui/boards/ScLedger";
import { EvSealedBoard } from "@mehtama1234/signal-desk-ui/boards/EvSealed";
import { api } from "../api/client";
import type {
  DriftFeedbackProposalResponse,
  LedgerDiffResponse,
  LedgerRun,
  LedgerRunsResponse,
} from "../types/contracts";
import { ATLAS_ORIGIN } from "./PlatformJourneyBar";

function encodeBase64Url(obj: Record<string, unknown>): string {
  const json = JSON.stringify(obj);
  const bytes = new TextEncoder().encode(json);
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function AuditLedgerPanel({ refreshSignal }: { refreshSignal: number }) {
  const [moduleFilter, setModuleFilter] = useState<string>("");
  const [data, setData] = useState<LedgerRunsResponse | null>(null);
  const [loadError, setLoadError] = useState<string>("");
  const [selected, setSelected] = useState<number[]>([]);
  const [diff, setDiff] = useState<LedgerDiffResponse | null>(null);
  const [diffing, setDiffing] = useState(false);

  const [replayRun, setReplayRun] = useState<LedgerRun | null>(null);
  const [copiedUrl, setCopiedUrl] = useState(false);

  const [driftRunId, setDriftRunId] = useState<number | null>(null);
  const [driftSignal, setDriftSignal] = useState<"weakens" | "triggers_disproof" | "baseline" | "strengthens">("triggers_disproof");
  const [driftSlug, setDriftSlug] = useState("speculative-decoding-and-disaggregated-serving");
  const [driftReason, setDriftReason] = useState("");
  const [driftBusy, setDriftBusy] = useState(false);
  const [driftError, setDriftError] = useState("");
  const [driftProposal, setDriftProposal] = useState<DriftFeedbackProposalResponse | null>(null);
  const [showReferenceBoards, setShowReferenceBoards] = useState<"none" | "ledger" | "sealed">("none");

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

  const runDiff = async () => {
    if (selected.length !== 2) return;
    setDiffing(true);
    setDriftError("");
    try {
      const res = await api.ledgerDiff(selected[0], selected[1]);
      setDiff(res);
    } catch (err) {
      setDriftError(err instanceof Error ? err.message : String(err));
    } finally {
      setDiffing(false);
    }
  };

  const diffLatestTwo = async () => {
    if (!data || data.runs.length < 2) return;
    const pair = [data.runs[1].id, data.runs[0].id];
    setSelected(pair);
    setDiffing(true);
    setDriftError("");
    try {
      const res = await api.ledgerDiff(pair[0], pair[1]);
      setDiff(res);
    } catch (err) {
      setDriftError(err instanceof Error ? err.message : String(err));
    } finally {
      setDiffing(false);
    }
  };

  const openReplay = (run: LedgerRun) => {
    setReplayRun(run);
    setCopiedUrl(false);
    try {
      const url = new URL(window.location.href);
      url.searchParams.set("tab", "mission");
      url.searchParams.set("run_id", String(run.id));
      window.history.replaceState({}, "", url.toString());
    } catch {
      // ignore
    }
  };

  const copyShareUrl = async (runId: number) => {
    const url = new URL(window.location.href);
    url.searchParams.set("tab", "mission");
    url.searchParams.set("run_id", String(runId));
    try {
      await navigator.clipboard.writeText(url.toString());
      setCopiedUrl(true);
    } catch {
      setCopiedUrl(false);
    }
  };

  const openDriftForm = (runId: number, defaultReason: string) => {
    setDriftRunId(runId);
    setDriftReason(defaultReason);
    setDriftError("");
    setDriftProposal(null);
  };

  const submitDriftFeedback = async () => {
    if (!driftRunId) return;
    const trimmed = driftReason.trim();
    if (trimmed.length < 8) {
      setDriftError("Please provide at least 8 characters describing the observed drift or regression.");
      return;
    }
    setDriftBusy(true);
    setDriftError("");
    try {
      const res = await api.proposeDriftFeedback({
        run_id: driftRunId,
        reason: trimmed,
        disproof_signal: driftSignal,
        target_atlas_slug: driftSlug.trim() || "speculative-decoding-and-disaggregated-serving",
      });
      setDriftProposal(res);
      void load(moduleFilter);
    } catch (err) {
      setDriftError(err instanceof Error ? err.message : String(err));
    } finally {
      setDriftBusy(false);
    }
  };

  const atlasDriftUrl = driftProposal
    ? `${ATLAS_ORIGIN}/blind?drift_b64=${encodeBase64Url({
        proposal_id: driftProposal.proposal_id,
        proposal_sha256: driftProposal.proposal_sha256,
        source_run_id: driftProposal.source_run_id,
        source_module: driftProposal.source_module,
        hardware_id: driftProposal.hardware_id,
        disproof_signal: driftProposal.disproof_signal,
        target_atlas_slug: driftProposal.target_atlas_slug,
        reason: driftProposal.reason,
        status: driftProposal.status,
        claims_allowed: false,
      })}`
    : "";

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
            <option value="">All Modules</option>
            <option value="mission_compiler">mission_compiler</option>
            <option value="mission_live_verify">mission_live_verify</option>
            <option value="serving">serving</option>
            <option value="live_router_bench">live_router_bench</option>
            <option value="drift_feedback_proposal">drift_feedback_proposal</option>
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
                    {r.passed_kill_criteria ? "PASS" : "FAIL"}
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

      {replayRun && (
        <div className="drawer" data-testid="audit-replay-drawer">
          <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.5rem" }}>
            <div>
              <strong>Provenance &amp; Audit Replay — Run #{replayRun.id}</strong>{" "}
              <span className="pill pill-muted">{replayRun.module}</span>{" "}
              <span className={`pill ${replayRun.passed_kill_criteria ? "pill-ok" : "pill-danger"}`}>
                {replayRun.passed_kill_criteria ? "KILL GATE PASS" : "KILL GATE FAIL"}
              </span>{" "}
              <span className="pill pill-muted">claims_allowed: false</span>
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem" }}>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => void copyShareUrl(replayRun.id)}
              >
                {copiedUrl ? "Copied Run URL" : "Copy Shareable Run URL"}
              </button>
              <button
                type="button"
                className="btn-primary"
                data-testid="btn-propose-drift-from-replay"
                onClick={() =>
                  openDriftForm(
                    replayRun.id,
                    `Run #${replayRun.id} (${replayRun.module} on ${replayRun.hardware_id}) requires independent Atlas Meaning Review.`,
                  )
                }
              >
                Propose Drift Feedback to Atlas
              </button>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setReplayRun(null)}
              >
                Close
              </button>
            </div>
          </div>
          <div className="muted" style={{ fontSize: "0.8rem", marginTop: "0.35rem" }}>
            Hardware: <code>{replayRun.hardware_id}</code> · Recorded: <code>{replayRun.created_at}</code>
          </div>
          <pre className="code-box">{JSON.stringify(replayRun.summary, null, 2)}</pre>
        </div>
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
              onClick={() =>
                openDriftForm(
                  diff.run_b.id,
                  `Diff #${diff.run_a.id} -> #${diff.run_b.id} (${diff.changed_count} changed fields on ${diff.run_b.hardware_id}) flagged for Atlas review.`,
                )
              }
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
                      {d.delta !== null ? (d.delta > 0 ? `+${d.delta}` : String(d.delta)) : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {driftRunId !== null && (
        <div className="drawer" data-testid="drift-feedback-composer" style={{ borderColor: "var(--accent)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem" }}>
            <strong>Draft Drift Feedback Proposal (Source Run #{driftRunId})</strong>
            <span className="pill pill-muted">draft_awaiting_meaning_review · claims_allowed: false</span>
          </div>
          <div className="controls" style={{ marginTop: "0.6rem", marginBottom: "0.5rem" }}>
            <label className="ctrl">
              Disproof Signal
              <select
                data-testid="drift-signal-select"
                value={driftSignal}
                onChange={(e) => setDriftSignal(e.target.value as typeof driftSignal)}
              >
                <option value="triggers_disproof">triggers_disproof</option>
                <option value="weakens">weakens</option>
                <option value="baseline">baseline</option>
                <option value="strengthens">strengthens</option>
              </select>
            </label>
            <label className="ctrl" style={{ flex: "1 1 240px" }}>
              Target Atlas Slug
              <input
                type="text"
                data-testid="drift-slug-input"
                value={driftSlug}
                onChange={(e) => setDriftSlug(e.target.value)}
                style={{
                  background: "var(--surface-2)",
                  color: "var(--fg)",
                  border: "1px solid var(--border)",
                  borderRadius: "var(--radius-inner)",
                  padding: "0.35rem 0.5rem",
                }}
              />
            </label>
          </div>
          <label className="ctrl" style={{ width: "100%", marginBottom: "0.6rem" }}>
            Evidence Summary &amp; Reason
            <textarea
              data-testid="drift-reason-input"
              rows={2}
              value={driftReason}
              onChange={(e) => setDriftReason(e.target.value)}
              style={{
                width: "100%",
                background: "var(--surface-2)",
                color: "var(--fg)",
                border: "1px solid var(--border)",
                borderRadius: "var(--radius-inner)",
                padding: "0.45rem 0.55rem",
                font: "400 0.86rem/1.4 var(--font-body)",
              }}
            />
          </label>
          {driftError && (
            <div role="alert" style={{ color: "var(--danger)", fontSize: "0.84rem", marginBottom: "0.5rem" }}>
              {driftError}
            </div>
          )}
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", alignItems: "center" }}>
            <button
              type="button"
              className="btn-primary"
              data-testid="btn-submit-drift-feedback"
              disabled={driftBusy}
              onClick={() => void submitDriftFeedback()}
            >
              {driftBusy ? "Pinning Proposal…" : "Emit Immutable Draft Proposal"}
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => {
                setDriftRunId(null);
                setDriftProposal(null);
                setDriftError("");
              }}
            >
              Cancel
            </button>
          </div>

          {driftProposal && (
            <div data-testid="drift-proposal-result" style={{ marginTop: "0.75rem" }}>
              <StateBanner
                tone="hold"
                label={driftProposal.status}
                meaning="claims_allowed: false"
                head={`Draft Proposal Logged: ${driftProposal.proposal_id} (Ledger #${driftProposal.ledger_run_id})`}
                line={`SHA-256: ${driftProposal.proposal_sha256} · Source Run #${driftProposal.source_run_id} (${driftProposal.source_module} on ${driftProposal.hardware_id})`}
              />
              <div style={{ marginTop: "0.55rem", display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                <a
                  href={atlasDriftUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn-primary"
                  data-testid="btn-open-atlas-drift-review"
                  style={{ textDecoration: "none", display: "inline-block" }}
                >
                  Open in Atlas Blinded Review →
                </a>
              </div>
            </div>
          )}
        </div>
      )}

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
