# Bounded Task Evaluator Acceptance

This slice closes one missing transition in the flagship serving path: RooflineOS can execute a small, mission-pinned text suite against an explicitly allowlisted OpenAI-compatible target and append an auditable result. Target and evaluator identity remain unverified; the result is still `operator_supplied`, non-authorizing evidence. No measured target SLO is claimed.

## Exact source revisions

| Repository | Revision | Ref |
|---|---|---|
| RooflineOS / MIT 6.5940 | `fc214a566015ca6876992b2d282f54ac5fcd20d7` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas / AgentOS | `fc1fc5659de8a9454edc1fa9feefe2cc537dcee5` | `codex/agentos-fail-fast-plan-verifiers` |

The changes are proposed in [RooflineOS draft PR #1](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/pull/1) and [Atlas draft PR #6](https://github.com/mehtama1234/frontier-signal-atlas/pull/6). Both remain unmerged.

## Implemented boundary

- `POST /api/v1/mission/contracts/{plan_id}/run-task-evaluation` and `POST /api/v1/mission/contracts/{plan_id}/import-task-evaluation` require configured `ROOFLINE_TASK_EVALUATION_OPERATOR_TOKEN` (at least 32 characters) and `ROOFLINE_TASK_EVALUATION_OPERATOR_ID` (at most 200 characters) values plus the matching bearer credential. They fail closed when configuration is missing or the token is too short and reject missing or invalid credentials. A successful report records the configured operator label and that the shared credential validated.
- The operator ID is a configured shared-credential principal label, not a verified individual, role, tenant, or approval. It does not authenticate the target/model or allow production execution; target identity remains false/unverified.
- The suite is canonical JSON with a SHA-256 and expected case count already present in the MissionSpec. This runner supports at most 100 text cases with a deterministic all-substrings rubric.
- The target must match `ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS`. That dedicated egress allowlist is separate from router-inspection permissions. The optional bearer key comes from `ROOFLINE_TASK_EVALUATION_API_KEY`; the key is not stored in the report.
- Each request uses the OpenAI-compatible chat completion API with at most 256 output tokens. Responses are streamed through an 8 KiB reader and capped at 64 KB each. A suite run has a 55-second wall-time budget and no retries.
- The append-only report records each case ID and pass/fail result, plus output SHA-256 and duration when a response exists and a bounded error when it does not; a transcript digest pins those result rows. Prompt and completion text are not retained. Incomplete runtime cases are failed and remain in the record.
- RooflineOS derives p50 and p95 `evaluator_client_round_trip` from its own monotonic wall clock. Scope is before HTTP POST through full response-body read and JSON parse; it includes network transit, server queue/compute, and response transit, but excludes suite scheduling and target-internal TTFT/TPOT. The source run labels this direct runtime measurement `measured`; an imported report is `operator_supplied`.
- Atlas AgentOS validates each duration, independently recomputes p50/p95, sample count, and report observation, and rejects a mismatched summary. Because the cross-service payload is not signed by an authenticated runtime, AgentOS exposes the imported latency summary as `operator_supplied`; it never promotes client round-trip time to TTFT, TPOT, goodput, or target hardware telemetry.
- Reusing the same idempotency key and request returns the existing run and receipt without contacting the runtime again. A changed candidate, model, target origin, or target label conflicts; a suite that no longer matches the MissionSpec pin is rejected.
- RooflineOS recomputes the score and appends an `ExperimentRun` plus a `hold` `DecisionReceipt`. Atlas AgentOS checks the report artifact digest, suite/candidate/count, pass ratio, quality floor, and completeness; runtime errors fail its quality gate even when the numeric score meets the floor.
- The score remains `operator_supplied`; target and evaluator identity are false/unverified. TTFT, TPOT, goodput, hardware telemetry, and production authorization remain unavailable.

## Fresh-checkout verification

Both repositories were checked out as clean detached clones at the revisions above. Validation left both checkouts clean.

- RooflineOS backend tests: **53 passed**; `scripts/verify_site.py`: **passed**.
- Atlas backend tests: **81 passed**; `scripts/validate_all.py`: **passed** (90/90 trend packets, 111 signals, 23/23 bet memos, 103 HTML files with valid links).
- Cross-repo HTTP journey: **passed**. The anonymous evaluation request was rejected with HTTP 401; the configured shared test credential then ran ten synthetic cases. Nine passed, producing a `0.9` score. RooflineOS recorded ten evaluator-host latency samples; Atlas independently recomputed the p95 and downgraded it to `operator_supplied`. The other seven verifiers and deterministic replay passed. The receipt remained `hold`, with `claims_allowed=false` and `execution_authorized=false`.
- Exact fresh-checkout revisions: RooflineOS `fc214a566015ca6876992b2d282f54ac5fcd20d7`; Atlas `fc1fc5659de8a9454edc1fa9feefe2cc537dcee5`.
- `git diff --check`: **passed** in both repositories.

**GitHub CI on the implementation revisions:** RooflineOS Platform CI run `47253175956` passed, and RooflineOS & Signal-Desk CI run `47253175981` passed (backend/router tests, observability smoke, frontend build, browser E2E, Zero-GPU labs, and site gate). Atlas Validate run `47252872571`, Atlas CI & Pages run `47252872642`, and Signal-Desk Studio run `47252872579` all passed.

**GitHub CI on the exact pair above:** RooflineOS Platform CI `47257488106` failed because its fixture pin referenced an Atlas revision predating the p95 observation; this was a CI integration pin mismatch, not a product-test failure. The same stale pin appeared in two additional RooflineOS CI jobs. Commit `bf06591bd0da907b041e4f3c823e795d622b128e` updates all three fixture pins to Atlas `fc1fc5659de8a9454edc1fa9feefe2cc537dcee5`. The corrected Platform CI `47258060846` passed, including backend tests, the cross-repo contract journey, frontend build, and all seven workspace browser E2E checks. On the same PR head, RooflineOS backend/router tests, frontend build, observability smoke, and site gate passed in run `47258060921`; browser E2E was still running when recorded. MIT Research & Signal Desk `47258060808` passed. Atlas Validate `47257488905`, Atlas CI & Pages `47257488926`, and Signal-Desk Studio `47257488890` passed.

## Limits and next gates

The E2E target is a local deterministic test double, not a model or hardware endpoint. This verifies bounded HTTP execution, suite pin enforcement, report persistence, independent Atlas checks, and replay. It does not authenticate an actual runtime, retain full outputs, evaluate general answer quality beyond the declared substring rubric, execute more than 100 cases, or measure serving SLOs. The [platform authorization boundary](../platform-authorization-boundary.md) defines the cross-repo identity, scope, service-call, and tenant-isolation acceptance gates. Remaining gates are individual operator identity and authorization, authenticated evaluator/runtime identity, tenant-isolated retrievable raw-output artifacts with retention/deletion policy, workload-matched target SLO measurements, and staged operation with independent approval and rollback.

## Follow-up: exclude ambient proxy configuration

The evaluator's bounded HTTP client now passes `trust_env=False` alongside `follow_redirects=False`. An exact-origin allowlist can therefore no longer be silently routed through a proxy selected by ambient `HTTP_PROXY` or `HTTPS_PROXY` variables. The allowlist still constrains the requested URL, and this change does not create a global egress firewall or authenticate the target.
