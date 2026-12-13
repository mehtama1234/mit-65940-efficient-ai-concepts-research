import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  buildAtlasDriftPayload,
  buildAtlasDriftUrl,
  buildLedgerCsvExportUrl,
  buildReplayShareUrl,
  DEFAULT_DRIFT_ATLAS_SLUG,
  encodeBase64Url,
  formatDeltaValue,
  formatDiffDriftReason,
  formatKillGateStatus,
  formatReplayDriftReason,
  formatRunSummaryJson,
} from "../src/components/audit/auditHelpers";
import type {
  DriftFeedbackProposalResponse,
  LedgerDiffResponse,
  LedgerRun,
} from "../src/types/contracts";

function decodeBase64UrlJson(encoded: string): Record<string, unknown> {
  const padded = encoded.replace(/-/g, "+").replace(/_/g, "/").padEnd(
    encoded.length + ((4 - (encoded.length % 4)) % 4),
    "=",
  );
  const json = Buffer.from(padded, "base64").toString("utf8");
  return JSON.parse(json) as Record<string, unknown>;
}

const sampleProposal: DriftFeedbackProposalResponse = {
  proposal_id: "drift-2026-0042",
  created_at: "2026-12-13T18:00:00Z",
  status: "draft_awaiting_meaning_review",
  review_required: true,
  claims_allowed: false,
  atlas_promotion_authorized: false,
  telemetry_mode: "simulated",
  proposal_sha256: "a".repeat(64),
  source_run_id: 42,
  source_module: "serving",
  hardware_id: "h100_sxm",
  passed_kill_criteria: false,
  disproof_signal: "triggers_disproof",
  target_atlas_slug: DEFAULT_DRIFT_ATLAS_SLUG,
  reason: "TTFT breach — Δ +18.4 ms across H100 prefix replay",
  ledger_run_id: 43,
};

describe("auditHelpers base64url drift encoding", () => {
  it("encodes UTF-8 JSON into URL-safe base64url without padding", () => {
    const encoded = encodeBase64Url({
      label: "H100 — Δ/s + 100%",
      claims_allowed: false,
    });
    assert.equal(/[+/=]/.test(encoded), false);
    assert.deepEqual(decodeBase64UrlJson(encoded), {
      label: "H100 — Δ/s + 100%",
      claims_allowed: false,
    });
  });

  it("round-trips ?drift_b64= URL payload with claims_allowed fixed to false", () => {
    const urlStr = buildAtlasDriftUrl("https://atlas.example.org", sampleProposal);
    const parsedUrl = new URL(urlStr);

    assert.equal(parsedUrl.origin, "https://atlas.example.org");
    assert.equal(parsedUrl.pathname, "/blind");

    const encoded = parsedUrl.searchParams.get("drift_b64");
    assert.ok(encoded, "expected drift_b64 query parameter");
    assert.equal(/[+/=]/.test(encoded), false);

    const decoded = decodeBase64UrlJson(encoded);
    assert.deepEqual(decoded, buildAtlasDriftPayload(sampleProposal));
    assert.equal(decoded.claims_allowed, false);
    assert.equal(decoded.proposal_id, sampleProposal.proposal_id);
    assert.equal(decoded.source_run_id, 42);
    assert.equal(decoded.reason, sampleProposal.reason);
  });
});

describe("auditHelpers URL and formatting helpers", () => {
  it("builds ledger CSV export URL with default and explicit limits", () => {
    assert.equal(buildLedgerCsvExportUrl(), "/api/v1/ledger/export.csv?limit=100");
    assert.equal(buildLedgerCsvExportUrl(250), "/api/v1/ledger/export.csv?limit=250");
  });

  it("formats kill gate status in compact and verbose modes", () => {
    assert.equal(formatKillGateStatus(true), "PASS");
    assert.equal(formatKillGateStatus(false), "FAIL");
    assert.equal(formatKillGateStatus(true, true), "KILL GATE PASS");
    assert.equal(formatKillGateStatus(false, true), "KILL GATE FAIL");
  });

  it("formats delta values for null, positive, zero, and negative inputs", () => {
    assert.equal(formatDeltaValue(null), "—");
    assert.equal(formatDeltaValue(3.5), "+3.5");
    assert.equal(formatDeltaValue(0), "0");
    assert.equal(formatDeltaValue(-7.25), "-7.25");
  });

  it("builds replay share URL while preserving origin, path, and unrelated params", () => {
    const shared = buildReplayShareUrl(
      "https://roofline.local/workbench?tab=audit&hardware=h100_sxm&run_id=5",
      99,
    );
    const parsed = new URL(shared);
    assert.equal(parsed.origin, "https://roofline.local");
    assert.equal(parsed.pathname, "/workbench");
    assert.equal(parsed.searchParams.get("tab"), "mission");
    assert.equal(parsed.searchParams.get("run_id"), "99");
    assert.equal(parsed.searchParams.get("hardware"), "h100_sxm");
  });

  it("formats run summary JSON and drift reasons consistently", () => {
    const run: LedgerRun = {
      id: 17,
      created_at: "2026-12-13T17:00:00Z",
      module: "mission_compiler",
      hardware_id: "b200_sxm",
      summary: { goodput_gain_pct: 12.4, kill_criterion_passed: true },
      passed_kill_criteria: true,
    };
    const diff: LedgerDiffResponse = {
      telemetry_mode: "simulated",
      claims_allowed: false,
      run_a: { id: 16, module: "serving", hardware_id: "h100_sxm", passed: true, created_at: "2026-12-13T16:00:00Z" },
      run_b: { id: 17, module: "serving", hardware_id: "b200_sxm", passed: false, created_at: "2026-12-13T17:00:00Z" },
      changed_count: 3,
      deltas: [],
    };

    assert.deepEqual(JSON.parse(formatRunSummaryJson(run)), run.summary);
    assert.equal(
      formatReplayDriftReason(run),
      "Run #17 (mission_compiler on b200_sxm) requires independent Atlas Meaning Review.",
    );
    assert.equal(
      formatDiffDriftReason(diff),
      "Diff #16 -> #17 (3 changed fields on b200_sxm) flagged for Atlas review.",
    );
  });
});
