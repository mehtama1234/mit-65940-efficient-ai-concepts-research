import type {
  DriftFeedbackProposalResponse,
  LedgerDiffResponse,
  LedgerRun,
} from "../../types/contracts";

export type DisproofSignal = DriftFeedbackProposalResponse["disproof_signal"];
export type ReferenceBoardMode = "none" | "ledger" | "sealed";

export interface AuditModuleOption {
  value: string;
  label: string;
}

export interface DriftFeedbackTarget {
  runId: number;
  defaultReason: string;
}

export interface AtlasDriftPayload extends Record<string, unknown> {
  proposal_id: string;
  proposal_sha256: string;
  source_run_id: number;
  source_module: string;
  hardware_id: string;
  disproof_signal: DisproofSignal;
  target_atlas_slug: string;
  reason: string;
  status: DriftFeedbackProposalResponse["status"];
  claims_allowed: false;
}

export const DEFAULT_DRIFT_ATLAS_SLUG = "speculative-decoding-and-disaggregated-serving";

export const AUDIT_MODULE_OPTIONS: ReadonlyArray<AuditModuleOption> = [
  { value: "", label: "All Modules" },
  { value: "mission_compiler", label: "mission_compiler" },
  { value: "mission_live_verify", label: "mission_live_verify" },
  { value: "serving", label: "serving" },
  { value: "live_router_bench", label: "live_router_bench" },
  { value: "drift_feedback_proposal", label: "drift_feedback_proposal" },
];

export const DISPROOF_SIGNAL_OPTIONS: ReadonlyArray<DisproofSignal> = [
  "triggers_disproof",
  "weakens",
  "baseline",
  "strengthens",
];

export function encodeBase64Url(obj: Record<string, unknown>): string {
  const json = JSON.stringify(obj);
  const bytes = new TextEncoder().encode(json);
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function buildAtlasDriftPayload(proposal: DriftFeedbackProposalResponse): AtlasDriftPayload {
  return {
    proposal_id: proposal.proposal_id,
    proposal_sha256: proposal.proposal_sha256,
    source_run_id: proposal.source_run_id,
    source_module: proposal.source_module,
    hardware_id: proposal.hardware_id,
    disproof_signal: proposal.disproof_signal,
    target_atlas_slug: proposal.target_atlas_slug,
    reason: proposal.reason,
    status: proposal.status,
    claims_allowed: false,
  };
}

export function buildAtlasDriftUrl(
  atlasOrigin: string,
  proposal: DriftFeedbackProposalResponse,
): string {
  const payload = buildAtlasDriftPayload(proposal);
  return `${atlasOrigin}/blind?drift_b64=${encodeBase64Url(payload)}`;
}

export function formatKillGateStatus(passed: boolean, verbose = false): string {
  if (verbose) {
    return passed ? "KILL GATE PASS" : "KILL GATE FAIL";
  }
  return passed ? "PASS" : "FAIL";
}

export function formatDeltaValue(delta: number | null): string {
  if (delta === null) return "—";
  return delta > 0 ? `+${delta}` : String(delta);
}

export function buildReplayShareUrl(currentHref: string, runId: number): string {
  const url = new URL(currentHref);
  url.searchParams.set("tab", "mission");
  url.searchParams.set("run_id", String(runId));
  return url.toString();
}

export function buildLedgerCsvExportUrl(limit = 100): string {
  return `/api/v1/ledger/export.csv?limit=${limit}`;
}

export function formatRunSummaryJson(run: LedgerRun): string {
  return JSON.stringify(run.summary, null, 2);
}

export function formatReplayDriftReason(run: LedgerRun): string {
  return `Run #${run.id} (${run.module} on ${run.hardware_id}) requires independent Atlas Meaning Review.`;
}

export function formatDiffDriftReason(diff: LedgerDiffResponse): string {
  return `Diff #${diff.run_a.id} -> #${diff.run_b.id} (${diff.changed_count} changed fields on ${diff.run_b.hardware_id}) flagged for Atlas review.`;
}
