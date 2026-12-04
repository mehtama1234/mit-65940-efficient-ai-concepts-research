# Cross-repository task-report origin acceptance — 2026-12-04

RooflineOS now separates a declared report origin from whether that origin is independently verified. `report_origin` is `operator_import` for an imported report and `rooflineos_task_evaluator` for a bounded suite run performed by RooflineOS. Both the report and its extension carry `report_origin_verified=false`. The legacy `operator_supplied_report` field now indicates the import path only. Atlas AgentOS verifies that the duplicated origin agrees, rejects contradictory origin/timing metadata, and labels records without origin metadata `legacy_unclassified`.

These are origin declarations, not a service signature. Atlas cannot authenticate the RooflineOS process, evaluator implementation, target endpoint, model weights, or hardware from these fields. Cross-service task-quality evidence remains `operator_supplied`; Atlas downgrades evaluator-host timing to `operator_supplied` and preserves the source timing class separately. The result remains a human-review hold with `claims_allowed=false` and execution unauthorized.

## Exact implementation revisions

- RooflineOS / MIT 6.5940: `f004c29aa6c2d39b64238b330f52c0613ecd60cf` (`codex/operator-task-evaluation-import`).
- AtlasOS / AgentOS: `e4c97fb80b1919f18415f30aae8edb669d192605` (`codex/agentos-fail-fast-plan-verifiers`).
- Fresh Atlas test revision, including explicit generated/imported/legacy origin and mismatch tests: `512b6a2e387aee26da7db2f6566fea6669e1c6b0`.

## Fresh-checkout verification

Both revisions were checked out into clean detached worktrees.

- RooflineOS backend: 72 passed; Router: 9 passed.
- Atlas backend: 115 passed; `scripts/validate_all.py` passed (90/90 trend packets, 23/23 bet memos, 103 valid HTML pages).
- Paired `platform/e2e/verify_cross_repo_plan_review.py`: passed with pinned Atlas evidence SHA-256 `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`, five simulated plans, ten synthetic task cases scoring 0.9, seven verifiers, and replay. The final receipt was `hold`; `claims_allowed=false`; `execution_authorized=false`; target identity remained false.

The paired workflow is synthetic contract evidence, not a real model, endpoint, or hardware measurement. Full checks and constraints are recorded in the [Atlas acceptance record](https://github.com/mehtama1234/frontier-signal-atlas/blob/codex/agentos-fail-fast-plan-verifiers/vision/acceptance/2026-12-04-task-report-origin.md).

## RooflineOS service attestation follow-up

RooflineOS can now sign an RS256 attestation over the canonical report digest plus MissionSpec, PlanBundle, ExperimentRun, candidate, and declared origin references. The signature is carried beside the report in the RooflineOS extension, and Atlas AgentOS verifies it against a configured static key or an operator-managed `kid` key set. The key ID is required when using the key set. Partial signing configuration fails closed; when signing is not configured, the report remains usable only as an unverified declaration.

`task_report_origin_verified=true` in AgentOS now means that the configured RooflineOS signing key authenticated that exact report digest and its origin binding. It does not identify the model endpoint, weights, evaluator binary actually running, hardware, or the person who requested the run. Task quality remains `operator_supplied`; evaluator-host timing remains operator-supplied across the service boundary; target telemetry remains unavailable; and the receipt stays `hold` with claims disabled and execution unauthorized. Key discovery/rotation remains manual.

- RooflineOS signer implementation and test: see `platform/backend/app/services/report_attestation.py` and the task-evaluator route acceptance.
- Atlas signature verification rejects unknown key IDs and signatures bound to another report.
- Paired service journey signs with an ephemeral RooflineOS key and verifies it through Atlas's configured key set. Ten synthetic cases scored 0.9; seven verifiers and replay passed; receipt remained `hold`.
- This test uses a local synthetic OpenAI-compatible target; it does not establish real model or hardware identity.

## Fresh detached-checkout evidence for the attestation

Implementation revisions:
- RooflineOS signer and journey: `7c1cceba5993638c443bcc4e1bffe7385df01b38`.
- Atlas AgentOS verifier: `9f5bdb9266b379f0e6f592cd7c7693760521f266`.

Both revisions were checked out into clean detached worktrees. With `FRONTIER_SIGNAL_ATLAS_ROOT` and `REPOS_ROOT` pointed at the explicit workspace checkouts, RooflineOS backend passed **72 tests**, Atlas backend passed **120 tests**, RooflineOS site verification passed (8 files, no broken links/CDN leaks), and Atlas `scripts/validate_all.py` passed (90/90 trends, 23/23 bet memos, 103 valid HTML pages). The paired HTTP journey passed from those exact revisions: source SHA-256 `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`, five simulated candidates, ten synthetic task cases (0.9), seven AgentOS verifiers, signature verification by configured `kid`, and deterministic replay. AgentOS recorded verified report origin while preserving `operator_supplied` task quality, false target identity, `DecisionReceipt=hold`, `claims_allowed=false`, and `execution_authorized=false`. Both detached worktrees were clean afterward.

Hosted CI passed for RooflineOS PR head `51e8e47e4f5d4d974ef0476cc65f4da294b851bc` (which pins Atlas verifier `9f5bdb9`): [RooflineOS & Signal-Desk CI 47295852720](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47295852720), [RooflineOS Platform CI 47295852829](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47295852829), and [MIT Research & Signal Desk CI 47295852760](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47295852760) all passed. Platform CI ran the pinned cross-repository signature journey and seven-workspace browser suite.
