import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  buildAtlasDriftPayload,
  buildAtlasDriftUrl,
  DEFAULT_DRIFT_ATLAS_SLUG,
  DISPROOF_SIGNAL_OPTIONS,
  encodeBase64Url,
} from "../src/components/audit/auditHelpers";
import type { DriftFeedbackProposalResponse } from "../src/types/contracts";

const STRICT_BASE64URL_RE = /^[A-Za-z0-9\-_]+$/;

function decodeBase64UrlUtf8Json(encoded: string): Record<string, unknown> {
  assert.equal(STRICT_BASE64URL_RE.test(encoded), true, "expected URL-safe base64url without padding");
  const normalized = encoded.replace(/-/g, "+").replace(/_/g, "/");
  const pad = normalized.length % 4 === 0 ? "" : "=".repeat(4 - (normalized.length % 4));
  const json = Buffer.from(normalized + pad, "base64").toString("utf8");
  const parsed: unknown = JSON.parse(json);
  assert.ok(parsed && typeof parsed === "object" && !Array.isArray(parsed), "expected JSON object");
  return parsed as Record<string, unknown>;
}

const goldenDriftProposal: DriftFeedbackProposalResponse = {
  proposal_id: "drift-2026-0108",
  created_at: "2026-12-13T18:15:00Z",
  status: "draft_awaiting_meaning_review",
  review_required: true,
  claims_allowed: false,
  atlas_promotion_authorized: false,
  telemetry_mode: "simulated",
  proposal_sha256: "d".repeat(64),
  source_run_id: 108,
  source_module: "serving",
  hardware_id: "h100_sxm_80gb",
  passed_kill_criteria: false,
  disproof_signal: "triggers_disproof",
  target_atlas_slug: DEFAULT_DRIFT_ATLAS_SLUG,
  reason: "TTFT breach — Δ +22.5 ms during disaggregated prefill replay on H100",
  ledger_run_id: 109,
};

describe("Cross-repo wire contract: RooflineOS -> Atlas (?drift_b64=)", () => {
  it("emits a /blind?drift_b64= URL whose decoded JSON satisfies Atlas decodeDriftProposalParam", () => {
    const urlStr = buildAtlasDriftUrl("https://atlas.example.org", goldenDriftProposal);
    const parsedUrl = new URL(urlStr);

    assert.equal(parsedUrl.origin, "https://atlas.example.org");
    assert.equal(parsedUrl.pathname, "/blind");

    const encoded = parsedUrl.searchParams.get("drift_b64");
    assert.ok(encoded, "expected drift_b64 query parameter");

    const decoded = decodeBase64UrlUtf8Json(encoded);
    assert.deepEqual(decoded, buildAtlasDriftPayload(goldenDriftProposal));

    // Atlas decodeDriftProposalParam required wire contract assertions
    assert.equal(typeof decoded.proposal_id, "string");
    assert.ok((decoded.proposal_id as string).trim().length > 0);
    assert.equal(typeof decoded.proposal_sha256, "string");
    assert.equal((decoded.proposal_sha256 as string).trim().length, 64);
    assert.equal(decoded.claims_allowed, false);
    assert.ok(
      DISPROOF_SIGNAL_OPTIONS.includes(decoded.disproof_signal as DriftFeedbackProposalResponse["disproof_signal"]),
    );
    assert.equal(typeof decoded.source_run_id, "number");
    assert.equal(Number.isFinite(decoded.source_run_id) && (decoded.source_run_id as number) >= 0, true);
    assert.equal(decoded.source_run_id, 108);
    assert.equal(decoded.source_module, "serving");
    assert.equal(decoded.hardware_id, "h100_sxm_80gb");
    assert.equal(decoded.target_atlas_slug, DEFAULT_DRIFT_ATLAS_SLUG);
    assert.equal(decoded.reason, goldenDriftProposal.reason);
    assert.equal(decoded.status, "draft_awaiting_meaning_review");
  });

  it("forces claims_allowed=false even if an upstream response object is coerced", () => {
    const coercedProposal = {
      ...goldenDriftProposal,
      claims_allowed: true,
    } as unknown as DriftFeedbackProposalResponse;

    const urlStr = buildAtlasDriftUrl("https://atlas.example.org", coercedProposal);
    const encoded = new URL(urlStr).searchParams.get("drift_b64");
    assert.ok(encoded);

    const decoded = decodeBase64UrlUtf8Json(encoded);
    assert.equal(decoded.claims_allowed, false);
  });
});

describe("Cross-repo wire contract: Atlas -> RooflineOS (?handoff_b64=)", () => {
  it("decodes a golden Atlas /floor MissionSpec ?handoff_b64= fixture with UTF-8 JSON and claims_allowed=false", () => {
    const goldenFloorFixture = {
      mission_spec: {
        contract_type: "MissionSpec",
        contract_version: "1.0.0",
        id: "mission:guide-floor:70b-int4-h100_sxm_80gb",
        title: "Guide Floor Budget: 70B INT4 on 1x NVIDIA H100 SXM (80 GB HBM3)",
        outcome: "Simulated 37.6 GB footprint — Memory-Bandwidth Bound (Decode); verify against hardware SLOs.",
        workload: {
          family: "serving",
          profile: {
            profile_version: "rooflineos.serving.v1",
            hardware_id: "h100_sxm_80gb",
            model_params_b: 70,
            num_devices: 1,
            target_bits: 4,
            context_tokens: 32768,
          },
        },
        constraints: [
          { name: "ttft_ms", operator: "lte", value: 500, unit: "ms", hard_limit: true },
          { name: "tpot_ms", operator: "lte", value: 35, unit: "ms", hard_limit: true },
        ],
      },
      evidence_bundles: [
        {
          contract_type: "EvidenceBundle",
          contract_version: "1.0.0",
          id: "evidence:guide-floor:h100_sxm_80gb",
          source: "frontier-signal-atlas/platform/frontend/src/components/floor/HardwareBudgetSimulator.tsx",
          claims_allowed: false,
        },
      ],
    };

    const handoffUrl = new URL(`https://rooflineos.example.org/?handoff_b64=${encodeBase64Url(goldenFloorFixture)}`);
    const encoded = handoffUrl.searchParams.get("handoff_b64");
    assert.ok(encoded, "expected handoff_b64 query parameter");

    const decoded = decodeBase64UrlUtf8Json(encoded);
    assert.deepEqual(decoded, goldenFloorFixture);

    const missionSpec = decoded.mission_spec as Record<string, unknown>;
    const workload = missionSpec.workload as Record<string, unknown>;
    const constraints = missionSpec.constraints as Array<Record<string, unknown>>;
    const evidenceBundles = decoded.evidence_bundles as Array<Record<string, unknown>>;

    assert.equal(missionSpec.contract_type, "MissionSpec");
    assert.equal(missionSpec.contract_version, "1.0.0");
    assert.equal(workload.family, "serving");
    assert.equal(constraints.length, 2);
    assert.equal(evidenceBundles.length, 1);
    assert.equal(evidenceBundles[0].contract_type, "EvidenceBundle");
    assert.equal(evidenceBundles[0].claims_allowed, false);
  });

  it("decodes a golden Atlas /studio MissionSpec ?handoff_b64= fixture with pinned sha256 and claims_allowed=false", () => {
    const goldenStudioFixture = {
      mission_spec: {
        contract_type: "MissionSpec",
        contract_version: "1.0.0",
        id: "mission:course:paged-attention-kv-cache",
        title: "MIT 6.5940 EfficientML: PagedAttention & KV-Cache Fragmentation",
        outcome: "Slicing KV memory into fixed pages — Δ utilization rises without contiguous slack.",
        workload: {
          family: "serving",
          profile: {
            profile_version: "rooflineos.serving.v1",
            hardware_id: "h100_sxm_80gb",
            model_params_b: 70,
            target_bits: 4,
            source_repo: "mit-65940-efficient-ai-concepts-research",
            fundamental_limit: "waiting_or_movement",
          },
        },
        constraints: [
          { name: "ttft_ms", operator: "lte", value: 500, unit: "ms", hard_limit: true },
          { name: "tpot_ms", operator: "lte", value: 35, unit: "ms", hard_limit: true },
        ],
      },
      evidence_bundles: [
        {
          contract_type: "EvidenceBundle",
          contract_version: "1.0.0",
          id: "evidence:mit-65940-efficient-ai-concepts-research:paged-attention-kv-cache",
          source: "sources/lecture-12-llm-serving.pdf",
          sha256: "e".repeat(64),
          claims_allowed: false,
        },
      ],
    };

    const encoded = encodeBase64Url(goldenStudioFixture);
    const decoded = decodeBase64UrlUtf8Json(encoded);
    assert.deepEqual(decoded, goldenStudioFixture);

    const missionSpec = decoded.mission_spec as Record<string, unknown>;
    const evidenceBundles = decoded.evidence_bundles as Array<Record<string, unknown>>;

    assert.equal(missionSpec.contract_type, "MissionSpec");
    assert.equal(evidenceBundles[0].contract_type, "EvidenceBundle");
    assert.equal(evidenceBundles[0].sha256, "e".repeat(64));
    assert.equal(evidenceBundles[0].claims_allowed, false);
  });
});
