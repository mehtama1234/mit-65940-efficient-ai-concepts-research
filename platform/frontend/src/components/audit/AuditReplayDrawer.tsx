import { useEffect, useState } from "react";
import { StateBanner } from "@mehtama1234/signal-desk-ui/finance";
import { api } from "../../api/client";
import type { DriftFeedbackProposalResponse, LedgerRun } from "../../types/contracts";
import { ATLAS_ORIGIN } from "../PlatformJourneyBar";
import {
  buildAtlasDriftUrl,
  buildReplayShareUrl,
  DEFAULT_DRIFT_ATLAS_SLUG,
  DISPROOF_SIGNAL_OPTIONS,
  formatKillGateStatus,
  formatReplayDriftReason,
  formatRunSummaryJson,
  type DisproofSignal,
  type DriftFeedbackTarget,
} from "./auditHelpers";

export interface AuditReplayDrawerProps {
  replayRun: LedgerRun | null;
  onCloseReplay: () => void;
  driftTarget: DriftFeedbackTarget | null;
  onOpenDriftForm: (runId: number, defaultReason: string) => void;
  onCloseDriftForm: () => void;
  onProposalCreated: () => void;
}

export function AuditReplayDrawer({
  replayRun,
  onCloseReplay,
  driftTarget,
  onOpenDriftForm,
  onCloseDriftForm,
  onProposalCreated,
}: AuditReplayDrawerProps) {
  const [copiedUrl, setCopiedUrl] = useState(false);
  const [driftSignal, setDriftSignal] = useState<DisproofSignal>("triggers_disproof");
  const [driftSlug, setDriftSlug] = useState(DEFAULT_DRIFT_ATLAS_SLUG);
  const [driftReason, setDriftReason] = useState("");
  const [driftBusy, setDriftBusy] = useState(false);
  const [driftError, setDriftError] = useState("");
  const [driftProposal, setDriftProposal] = useState<DriftFeedbackProposalResponse | null>(null);

  useEffect(() => {
    setCopiedUrl(false);
  }, [replayRun?.id]);

  useEffect(() => {
    if (driftTarget) {
      setDriftReason(driftTarget.defaultReason);
      setDriftError("");
      setDriftProposal(null);
    } else {
      setDriftError("");
      setDriftProposal(null);
    }
  }, [driftTarget]);

  useEffect(() => {
    if (!replayRun && !driftTarget) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      if (driftTarget) {
        onCloseDriftForm();
      } else if (replayRun) {
        onCloseReplay();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [replayRun, driftTarget, onCloseReplay, onCloseDriftForm]);

  const copyShareUrl = async (runId: number) => {
    try {
      const shareUrl = buildReplayShareUrl(window.location.href, runId);
      await navigator.clipboard.writeText(shareUrl);
      setCopiedUrl(true);
    } catch {
      setCopiedUrl(false);
    }
  };

  const submitDriftFeedback = async () => {
    if (!driftTarget) return;
    const trimmed = driftReason.trim();
    if (trimmed.length < 8) {
      setDriftError("Please provide at least 8 characters describing the observed drift or regression.");
      return;
    }
    setDriftBusy(true);
    setDriftError("");
    try {
      const res = await api.proposeDriftFeedback({
        run_id: driftTarget.runId,
        reason: trimmed,
        disproof_signal: driftSignal,
        target_atlas_slug: driftSlug.trim() || DEFAULT_DRIFT_ATLAS_SLUG,
      });
      setDriftProposal(res);
      onProposalCreated();
    } catch (err) {
      setDriftError(err instanceof Error ? err.message : String(err));
    } finally {
      setDriftBusy(false);
    }
  };

  const atlasDriftUrl = driftProposal ? buildAtlasDriftUrl(ATLAS_ORIGIN, driftProposal) : "";

  if (!replayRun && !driftTarget) {
    return null;
  }

  return (
    <>
      {replayRun && (
        <div
          className="drawer"
          role="region"
          aria-label={`Provenance and Audit Replay for Run #${replayRun.id}`}
          data-testid="audit-replay-drawer"
        >
          <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.5rem" }}>
            <div>
              <strong>Provenance &amp; Audit Replay — Run #{replayRun.id}</strong>{" "}
              <span className="pill pill-muted">{replayRun.module}</span>{" "}
              <span className={`pill ${replayRun.passed_kill_criteria ? "pill-ok" : "pill-danger"}`}>
                {formatKillGateStatus(replayRun.passed_kill_criteria, true)}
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
                onClick={() => onOpenDriftForm(replayRun.id, formatReplayDriftReason(replayRun))}
              >
                Propose Drift Feedback to Atlas
              </button>
              <button
                type="button"
                className="btn-secondary"
                onClick={onCloseReplay}
              >
                Close
              </button>
            </div>
          </div>
          <div className="muted" style={{ fontSize: "0.8rem", marginTop: "0.35rem" }}>
            Hardware: <code>{replayRun.hardware_id}</code> · Recorded: <code>{replayRun.created_at}</code>
          </div>
          <pre className="code-box">{formatRunSummaryJson(replayRun)}</pre>
        </div>
      )}

      {driftTarget && (
        <div
          className="drawer"
          role="region"
          aria-label={`Draft Drift Feedback Proposal for Run #${driftTarget.runId}`}
          data-testid="drift-feedback-composer"
          style={{ borderColor: "var(--accent)" }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem" }}>
            <strong>Draft Drift Feedback Proposal (Source Run #{driftTarget.runId})</strong>
            <span className="pill pill-muted">draft_awaiting_meaning_review · claims_allowed: false</span>
          </div>
          <div className="controls" style={{ marginTop: "0.6rem", marginBottom: "0.5rem" }}>
            <label className="ctrl">
              Disproof Signal
              <select
                data-testid="drift-signal-select"
                value={driftSignal}
                onChange={(e) => setDriftSignal(e.target.value as DisproofSignal)}
              >
                {DISPROOF_SIGNAL_OPTIONS.map((signal) => (
                  <option key={signal} value={signal}>
                    {signal}
                  </option>
                ))}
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
              onClick={onCloseDriftForm}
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
    </>
  );
}
