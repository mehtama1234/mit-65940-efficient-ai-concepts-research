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
