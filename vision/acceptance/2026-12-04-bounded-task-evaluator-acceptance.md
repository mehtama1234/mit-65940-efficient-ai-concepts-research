# Bounded Task Evaluator Acceptance

This slice closes one missing transition in the flagship serving path: RooflineOS can execute a small, mission-pinned text suite against an explicitly allowlisted OpenAI-compatible target and append an auditable result. Target and evaluator identity remain unverified; the result is still `operator_supplied`, non-authorizing evidence. No measured target SLO is claimed.

## Exact source revisions

| Repository | Revision | Ref |
|---|---|---|
| RooflineOS / MIT 6.5940 | `efa3f0685b864cafa0046f8748ceba991264fa9f` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas / AgentOS | `4425df6e1c436ca6653305c237d0ae33059e6bf3` | `codex/agentos-fail-fast-plan-verifiers` |

The changes are proposed in [RooflineOS draft PR #1](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/pull/1) and [Atlas draft PR #6](https://github.com/mehtama1234/frontier-signal-atlas/pull/6). Both remain unmerged.

## Implemented boundary

- `POST /api/v1/mission/contracts/{plan_id}/run-task-evaluation` requires a candidate, an exact MissionSpec-pinned suite, an operator target label, model ID, and idempotency key.
- The suite is canonical JSON with a SHA-256 and expected case count already present in the MissionSpec. This runner supports at most 100 text cases with a deterministic all-substrings rubric.
- The target must match `ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS`. That dedicated egress allowlist is separate from router-inspection permissions. The optional bearer key comes from `ROOFLINE_TASK_EVALUATION_API_KEY`; the key is not stored in the report.
- Each request uses the OpenAI-compatible chat completion API with at most 256 output tokens. Responses are streamed through an 8 KiB reader and capped at 64 KB each. A suite run has a 55-second wall-time budget and no retries.
- The append-only report records each case ID and pass/fail result, plus output SHA-256 and duration when a response exists and a bounded error when it does not; a transcript digest pins those result rows. Prompt and completion text are not retained. Incomplete runtime cases are failed and remain in the record.
- Reusing the same idempotency key and request returns the existing run and receipt without contacting the runtime again. A changed candidate, model, target origin, or target label conflicts; a suite that no longer matches the MissionSpec pin is rejected.
- RooflineOS recomputes the score and appends an `ExperimentRun` plus a `hold` `DecisionReceipt`. Atlas AgentOS checks the report artifact digest, suite/candidate/count, pass ratio, quality floor, and completeness; runtime errors fail its quality gate even when the numeric score meets the floor.
- The score remains `operator_supplied`; target and evaluator identity are false/unverified. TTFT, TPOT, goodput, hardware telemetry, and production authorization remain unavailable.

## Fresh-checkout verification

Both repositories were checked out as clean detached clones at the revisions above. Validation left both checkouts clean.

- RooflineOS backend tests: **52 passed**; `scripts/verify_site.py`: **passed**.
- Atlas backend tests: **80 passed**; `scripts/validate_all.py`: **passed** (90/90 trend packets, 111 signals, 23/23 bet memos, 103 HTML files with valid links).
- Cross-repo HTTP journey: **passed**. A local synthetic target double returned expected substrings for nine cases and a miss for one. RooflineOS recorded a `0.9` score; Atlas AgentOS completed seven verifiers; deterministic replay preserved the same result. The final receipt remained `hold`, with `claims_allowed=false` and `execution_authorized=false`.
- Exact fresh-checkout revisions: RooflineOS `efa3f0685b864cafa0046f8748ceba991264fa9f`; Atlas `4425df6e1c436ca6653305c237d0ae33059e6bf3`.
- `git diff --check`: **passed** in both repositories.

**GitHub CI on the implementation revisions:** RooflineOS Platform CI run `47253175956` passed, and RooflineOS & Signal-Desk CI run `47253175981` passed (backend/router tests, observability smoke, frontend build, browser E2E, Zero-GPU labs, and site gate). Atlas Validate run `47252872571`, Atlas CI & Pages run `47252872642`, and Signal-Desk Studio run `47252872579` all passed.

## Limits and next gates

The E2E target is a local deterministic test double, not a model or hardware endpoint. This verifies bounded HTTP execution, suite pin enforcement, report persistence, independent Atlas checks, and replay. It does not authenticate an actual runtime, retain full outputs, evaluate general answer quality beyond the declared substring rubric, execute more than 100 cases, or measure serving SLOs. Next gates are authenticated evaluator/runtime identity, retrievable raw-output artifacts with retention policy, workload-matched target SLO measurements, and staged operation with independent approval and rollback.
