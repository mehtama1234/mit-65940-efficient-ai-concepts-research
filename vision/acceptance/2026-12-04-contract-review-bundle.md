# Deterministic contract review bundle — 2026-12-04

This acceptance adds the reproducible packaging transition to the source-pinned Atlas → RooflineOS → AgentOS flagship journey. RooflineOS exports the exact persisted `EvidenceBundle`, `MissionSpec`, and `PlanBundle` for review. The archive is a review artifact, not an executable deployment package.

## Exact source revisions

| Repository | Revision | Ref |
|---|---|---|
| RooflineOS / MIT 6.5940 | `c8c32b4e5b56391dfc6a890e742023aa2d91f0d8` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas / AtlasOS + AgentOS | `c86de3f29687ee71c6c5a6f5f5ab01f34496528b` | `codex/agentos-fail-fast-plan-verifiers` |

The paired journey ran from clean sibling clones of these exact revisions.

## Export and authority boundary

- `GET /api/v1/mission/contracts/{plan_id}/export-review-bundle` requires a signed `mission:read` operator principal. Plan, mission, and evidence records are loaded from the tenant-owned append-only contract store; the caller cannot substitute package inputs.
- Before export, RooflineOS rechecks each persisted record digest, validates contract schemas, verifies MissionSpec-to-PlanBundle and EvidenceBundle-to-PlanBundle hashes, and checks parent links. A mismatch returns a conflict and no package.
- The archive contains canonical JSON for the exact evidence, mission, and plan plus `README-REVIEW.md` and `package-manifest.json`. The manifest hashes every content file and retains source references and evidence hashes.
- ZIP member ordering, timestamps, permissions, and storage method are fixed. Repeated export of unchanged records yields identical archive bytes and the response includes the archive SHA-256.
- Anonymous requests receive 401, an operator lacking `mission:read` receives 403, and another tenant without that record receives 404.
- No `launch.sh` or other deployment command is included. The manifest keeps `claims_allowed`, `execution_authorized`, `deployment_authorized`, and `production_writes_authorized` false, and labels the plan evidence `simulated`.

## Verification

- Focused backend test `test_contract_compile_persists_immutable_records_and_parent_links`: **1 passed**. It checks authorization, tenant denial, byte-for-byte repeatability, archive SHA-256, content manifest coverage, and all no-authority flags.
- Clean paired HTTP journey: **passed**. It exported the package twice before task evaluation, verified every content-file digest and exact MissionSpec/PlanBundle bytes, then completed the existing bounded synthetic evaluation, seven AgentOS verifiers, deterministic replay, and Atlas curator review.
- Hosted RooflineOS Platform CI passed on the implementation revision: [47375069154](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47375069154). The companion RooflineOS & Signal-Desk workflow passed at [47375068742](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47375068742), and MIT Research & Signal Desk passed at [47375068674](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47375068674).
- Journey outcome remained `DecisionReceipt=hold`, `claims_allowed=false`, and `execution_authorized=false`. Ten synthetic task cases scored `0.9`; target hardware identity remained unverified.

## Limits

The archive manifest is an integrity map, not a digital signature or proof of who produced the package. Its evidence class remains simulated and source claims are not independently established by export. This does not execute a package, establish target SLOs, authorize production writes, or complete the end-to-end platform goal.
