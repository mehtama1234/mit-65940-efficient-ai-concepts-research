# Source-bound serving mission authoring acceptance — 2026-12-04

This acceptance covers the first guided MissionSpec authoring step in Atlas AgentOS and a separate clean-pair RooflineOS-to-AgentOS contract journey. It does not claim that the browser form itself invokes the RooflineOS compiler or that the target was a real model.

## Tested repository revisions

| Repository | Revision | Branch |
|---|---|---|
| RooflineOS / MIT 6.5940 | `ec6ca7e0d5f057713dd7e3ed6cc69e611f4805a9` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas / AtlasOS + AgentOS | `48d4501fa1f94f3b1c7e7d51d052201e43b2ab23` | `codex/agentos-fail-fast-plan-verifiers` |

The checks ran from detached clean worktrees under one isolated sibling root. This prevented unrelated checkouts under `/workspace` from influencing Atlas source selection.

## Mission composer behavior

The AgentOS `roofline-plan-review` screen now creates an analysis-only serving MissionSpec from explicit task, evaluation-suite, target-hardware, model-size, device-count, latency, and task-quality inputs. It binds the selected Atlas EvidenceBundle ID, includes the AgentOS producer metadata, and refuses to generate when a source hash/revision or producer revision is unknown. The UI leaves launch disabled until the input includes a PlanBundle.

The Studio browser E2E built the contract, confirmed the selected Atlas bundle and its digest were retained, confirmed the AgentOS producer pin was used, and confirmed a mission draft could not launch before a PlanBundle was supplied. After supplying a matching synthetic PlanBundle, the read-only AgentOS review completed with seven verifiers and a `hold` receipt; `claims_allowed=false` and `execution_authorized=false`. All five Studio surfaces passed with zero console, page, or HTTP errors.

## Paired contract journey

The RooflineOS cross-repository E2E loaded a source-pinned Atlas packet from the selected clean sibling checkout, compiled five simulated RooflineOS candidates, and evaluated ten cases against a local synthetic target (score `0.9`). AgentOS passed seven verifiers, replayed the run, and retained a `hold` DecisionReceipt with claims and execution authorization disabled.

The Atlas backend suite passed **179 tests**. The Atlas frontend production build passed.

## Boundaries that remain open

- The browser composer accepts a manually transferred PlanBundle; it does not call RooflineOS or create a unified browser-to-compiler journey.
- The paired E2E uses local identity fixtures and a synthetic target. It does not establish an external identity provider, deployed service identity, real model quality, matched target SLOs, hardware identity, or production readiness.
- The Atlas EvidenceBundle route still lacks an explicit authorization check. RooflineOS must not connect directly to it until Atlas-owned evidence export and receiver-side identity/tenant checks are in place.
- A held receipt and local contract checks do not authorize deployment or promotion of research claims.
