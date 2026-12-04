# Closed-Loop Platform Acceptance Update — Task Evaluation Report Import

This record captures a bounded bridge between a serving mission's declared task suite and the append-only run ledger. It accepts an operator-supplied report; it does not run the task suite or authenticate the evaluator or target.

## Exact source revisions

| Repository | Revision | Ref at verification |
|---|---|---|
| RooflineOS / MIT 6.5940 | `4afa08c2c11786a6127b92352ac9d9ee558cdc2c` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas / AgentOS | `4f2c3eb5effae90a2c969426d003de2fe7170a39` | `codex/agentos-fail-fast-plan-verifiers` |

The verified implementation is proposed in [RooflineOS draft PR #1](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/pull/1). Its latest CI head was `6ba9c2422879e2535ab90387deb605d4d9314f49`, which adds only this acceptance wording to the implementation commit above.

## Implemented boundary

- Serving MissionSpecs must declare one `task_quality >= <ratio>` requirement, pin the task-evaluation suite SHA-256, and state its expected case count in the `rooflineos.serving.v1` workload profile.
- `POST /api/v1/mission/contracts/{plan_id}/import-task-evaluation` accepts a candidate, matching suite reference and pinned hash, an operator-named target and evaluator revision, and bounded per-case pass/fail results.
- The route rejects mismatched suite references/hashes, duplicate case identifiers, partial case sets, unknown candidates, reports over 1 MB, and changed content on an idempotency retry. It recomputes the pass ratio, retains the complete operator report, and records its canonical SHA-256 as an ExperimentRun artifact.
- The run labels the score `operator_supplied` and records that target identity is unverified. A score below the mission floor produces a failed run. Any score produces a `hold` DecisionReceipt with `gate_status: human_review_required`, `claims_allowed: false`, and execution unauthorized.

## Verification

- `python3 -m pytest -q platform/backend/tests/test_mission_compiler.py`: **9 passed**.
- `python3 -m pytest -q platform/backend/tests`: **48 passed**.
- `python3 platform/e2e/verify_cross_repo_plan_review.py`: **passed**. It read Atlas source SHA-256 `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`, compiled five RooflineOS plan candidates, and passed five AgentOS verifiers. Final state remained pending human decision, with claims and execution disabled.
- `git diff --check`: **passed**.
- RooflineOS Platform CI run [47246479910](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47246479910): `platform-verify` **passed** on PR head `6ba9c24`.
- RooflineOS & Signal-Desk CI run [47246479989](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47246479989): frontend build, backend/router tests, observability smoke test, desktop/mobile browser E2E, and research/site gate all **passed**.
- MIT 6.5940 Research & Signal Desk CI run [47246479986](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47246479986): `validate-and-build` **passed**; `deploy` was **skipped** for the PR.

## Remaining limits

The report is supplied by an operator and includes asserted target and evaluator identifiers. This adapter does not verify the suite bytes against an independently acquired dataset, execute a model or task, verify the target identity, measure TTFT/TPOT or hardware telemetry, or support deployment. It is an auditable intake path, not task-evaluation capability or measured evidence. Authenticated evaluation, target-backed SLOs, and an approved canary remain open acceptance gates.
