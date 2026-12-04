# Bounded Task Evaluator Acceptance

This slice closes one missing transition in the flagship serving path: RooflineOS can execute a small, mission-pinned text suite against an explicitly allowlisted OpenAI-compatible target and append an auditable result. Target and evaluator identity remain unverified; the result is still `operator_supplied`, non-authorizing evidence. No measured target SLO is claimed.

## Exact source revisions

| Repository | Revision | Ref |
|---|---|---|
| RooflineOS / MIT 6.5940 | `be20ff266d908a0dbc049255067a1498911ea798` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas / AgentOS | `51d2a4b71ccfbb393a2531f3b1b44f522f066445` | `codex/agentos-fail-fast-plan-verifiers` |

The changes are proposed in [RooflineOS draft PR #1](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/pull/1) and [Atlas draft PR #6](https://github.com/mehtama1234/frontier-signal-atlas/pull/6). Both remain unmerged.

## Implemented boundary

- `POST /api/v1/mission/contracts/{plan_id}/run-task-evaluation` and `POST /api/v1/mission/contracts/{plan_id}/import-task-evaluation` require configured `ROOFLINE_TASK_EVALUATION_OPERATOR_TOKEN` (at least 32 characters) and `ROOFLINE_TASK_EVALUATION_OPERATOR_ID` (at most 200 characters) values plus the matching bearer credential. They fail closed when configuration is missing or the token is too short and reject missing or invalid credentials. A successful report records the configured operator label and that the shared credential validated.
- The operator ID is a configured shared-credential principal label, not a verified individual, role, tenant, or approval. It does not authenticate the target/model or allow production execution; target identity remains false/unverified.
- The suite is canonical JSON with a SHA-256 and expected case count already present in the MissionSpec. This runner supports at most 100 text cases with a deterministic all-substrings rubric.
- The target must match `ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS`. That dedicated egress allowlist is separate from router-inspection permissions. The optional bearer key comes from `ROOFLINE_TASK_EVALUATION_API_KEY`; the key is not stored in the report.
- Each request uses the OpenAI-compatible chat completion API with at most 256 output tokens. Responses are streamed through an 8 KiB reader and capped at 64 KB each. A suite run has a 55-second wall-time budget and no retries.
- The append-only report records each case ID and pass/fail result, plus output SHA-256 and duration when a response exists and a bounded error when it does not; a transcript digest pins those result rows. Prompt and completion text are not retained. Incomplete runtime cases are failed and remain in the record.
- Reusing the same idempotency key and request returns the existing run and receipt without contacting the runtime again. A changed candidate, model, target origin, or target label conflicts; a suite that no longer matches the MissionSpec pin is rejected.
- RooflineOS recomputes the score and appends an `ExperimentRun` plus a `hold` `DecisionReceipt`. Atlas AgentOS checks the report artifact digest, suite/candidate/count, pass ratio, quality floor, and completeness; runtime errors fail its quality gate even when the numeric score meets the floor.
- The score remains `operator_supplied`; target and evaluator identity are false/unverified. TTFT, TPOT, goodput, hardware telemetry, and production authorization remain unavailable.

## Fresh-checkout verification

Both repositories were checked out as clean detached clones at the revisions above. Validation left both checkouts clean.

- RooflineOS backend tests: **53 passed**; `scripts/verify_site.py`: **passed**.
- Atlas backend tests: **80 passed**; `scripts/validate_all.py`: **passed** (90/90 trend packets, 111 signals, 23/23 bet memos, 103 HTML files with valid links).
- Cross-repo HTTP journey: **passed**. The anonymous evaluation request was rejected with HTTP 401; the configured shared test credential then ran ten synthetic cases. Nine passed, producing a `0.9` score; Atlas AgentOS completed seven verifiers; deterministic replay preserved the result. The receipt remained `hold`, with `claims_allowed=false` and `execution_authorized=false`.
- Exact fresh-checkout revisions: RooflineOS `be20ff266d908a0dbc049255067a1498911ea798`; Atlas `51d2a4b71ccfbb393a2531f3b1b44f522f066445`.
- `git diff --check`: **passed** in both repositories.

**GitHub CI on the implementation revisions:** RooflineOS Platform CI run `47253175956` passed, and RooflineOS & Signal-Desk CI run `47253175981` passed (backend/router tests, observability smoke, frontend build, browser E2E, Zero-GPU labs, and site gate). Atlas Validate run `47252872571`, Atlas CI & Pages run `47252872642`, and Signal-Desk Studio run `47252872579` all passed.

**GitHub CI on the exact pair above:** RooflineOS Platform CI `47255189630`, RooflineOS & Signal-Desk CI `47255189610`, and MIT Research & Signal Desk CI `47255189573` passed. Atlas Validate `47255180119`, Atlas CI & Pages `47255180104`, and Signal-Desk Studio `47255180137` passed.

## Limits and next gates

The E2E target is a local deterministic test double, not a model or hardware endpoint. This verifies bounded HTTP execution, suite pin enforcement, report persistence, independent Atlas checks, and replay. It does not authenticate an actual runtime, retain full outputs, evaluate general answer quality beyond the declared substring rubric, execute more than 100 cases, or measure serving SLOs. The [platform authorization boundary](../platform-authorization-boundary.md) defines the cross-repo identity, scope, service-call, and tenant-isolation acceptance gates. Remaining gates are individual operator identity and authorization, authenticated evaluator/runtime identity, tenant-isolated retrievable raw-output artifacts with retention/deletion policy, workload-matched target SLO measurements, and staged operation with independent approval and rollback.
