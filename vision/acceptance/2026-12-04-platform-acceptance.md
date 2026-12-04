# Closed-Loop Platform Acceptance Snapshot — 2026-12-04 (target endpoint attestation)

This snapshot records what was independently exercised from clean repository clones. It is evidence for the listed revisions and checks, not a production-readiness claim or completion of the platform north star.

## Exact source revisions

| Repository | Revision | Ref at verification |
|---|---|---|
| RooflineOS / MIT 6.5940 implementation | `88cad739543bdd5e741a983364293be34a8a1738` | `codex/operator-task-evaluation-import`, draft PR [#1](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/pull/1) |
| Frontier Signal Atlas / AgentOS implementation | `db67f2e2db991c3b92b1c962cee01e18c055e7ff` | `codex/agentos-fail-fast-plan-verifiers`, draft PR [#6](https://github.com/mehtama1234/frontier-signal-atlas/pull/6) |
| RooflineOS paired CI pin | `0fdc4780a6e330eb9f635e6287adf1f97177d226` | `codex/operator-task-evaluation-import`, draft PR [#1](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/pull/1) |
| Atlas target-attestation v1 contract | `241a15bd1b16147b49b83a7bd846cc3ab17027e2` | `codex/agentos-fail-fast-plan-verifiers`, draft PR [#6](https://github.com/mehtama1234/frontier-signal-atlas/pull/6) |
| Atlas target-key validity and overlap | `799af94cd0730a31a4a6016e1deb768ca865cc73` | `codex/agentos-fail-fast-plan-verifiers`, draft PR [#6](https://github.com/mehtama1234/frontier-signal-atlas/pull/6) |
| Atlas target-attestation failure matrix | `e582f81efdbba3d14e204af62c420595c8eee5a9` | `codex/agentos-fail-fast-plan-verifiers`, draft PR [#6](https://github.com/mehtama1234/frontier-signal-atlas/pull/6) |

Both checkouts were cloned independently under one parent directory so the documented sibling-repository integration resolved without workspace-only state.

## Checks completed

- Atlas AgentOS suite from a detached checkout: **147 passed**; `python3 scripts/validate_all.py` passed (90/90 trend packets, 111 signals, 23/23 bet memos, 103 generated HTML pages).
- RooflineOS backend suite from a detached checkout: **73 passed**; `scripts/verify_site.py` passed (8 files, no broken links/CDN leaks/flagged clichés).
- Paired cross-repository journey: pinned Atlas evidence SHA-256 `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`; five simulated RooflineOS plan candidates; ten synthetic task cases scored 0.9; report origin and challenge-bound synthetic target endpoint key were verified; seven AgentOS verifiers passed and replay succeeded.
- Final E2E state: target endpoint attested; model/hardware identity unverified; task quality `operator_supplied`; `DecisionReceipt=hold`; `claims_allowed=false`; `execution_authorized=false`.
- The v1 target response schema and fixtures are byte-identical across checkouts (schema SHA-256 `a0e371efa97d95b355f68e1c1f12caf9fc23d6730d892a0840865ba763d8c8af`); both repos validate an accepted claims fixture and reject an unsupported version. See [target endpoint attestation acceptance](2026-12-04-target-endpoint-attestation.md).
- Hosted RooflineOS checks on paired-CI pin revision `0fdc4780a6e330eb9f635e6287adf1f97177d226` all passed: [Research & Signal Desk CI 47301148619](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47301148619), [RooflineOS & Signal-Desk CI 47301148641](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47301148641), and [RooflineOS Platform CI 47301148617](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47301148617). The platform workflow checked out the exact Atlas verifier revision above.
- Atlas hosted checks all passed on implementation revision `db67f2e2db991c3b92b1c962cee01e18c055e7ff`: Validate Frontier Signal Atlas `47300702796`, Atlas CI & GitHub Pages `47300702747`, and Signal-Desk Studio including Playwright `47300702787`.
- After introducing the versioned contract, hosted Root checks all passed on `66bc4f6adf141b1e2f3a208868aaed3f564285bc`: Research `47303104760`, RooflineOS & Signal-Desk `47303104935`, and RooflineOS Platform `47303104941`. Hosted Atlas checks all passed on v1 contract implementation `241a15bd1b16147b49b83a7bd846cc3ab17027e2`: Atlas CI & Pages `47302904410`, validation `47302904486`, and Studio/Playwright `47302904435`.
- Target-key rotation now allows planned overlap within per-key validity windows capped at 365 days; the verifier rejects signatures that begin before activation or expire beyond retirement. Automated key distribution/scheduled rotation remain open.
- The Atlas failure matrix now exercises tampered hashes, target/origin/model mismatches, expiry, malformed tokens/keys, invalid signatures/algorithms/versions, duplicate cases, replay, and absent signatures. The absent-signature route stays unverified. Atlas validation `47305673317` and CI/Pages `47305673336` passed on `e582f81efdbba3d14e204af62c420595c8eee5a9`. Studio/Playwright run `47305673310` initially timed out on the AgentOS human-gate approval button after its other four surfaces passed; retry attempt 2 passed the AgentOS surface and the full five-surface suite.
- Hosted checks for the exact overlap policy and paired Root pin all passed: Atlas `799af94` validation `47304023842`, CI/Pages `47304023843`, Studio/Playwright `47304024080`; Root `a35cc3e` Research `47304251539`, RooflineOS/Signal-Desk `47304251460`, and Platform `47304251562`.
- Latest Root docs-head CI on `d8a3abd88630a684b4ce26fcd9f47a4d629eebf4` passed: Research `47305885975`, Platform `47305886011`, and RooflineOS/Signal-Desk `47305886130`.
- Current North Star and acceptance update on `a39630f0a597e31833e6f9c7a4f5b4cbcc7d325e` also passed Root Research `47306658700`, Platform `47306658368`, and RooflineOS/Signal-Desk `47306658464`.

Detailed endpoint boundary: [target endpoint attestation acceptance](2026-12-04-target-endpoint-attestation.md).

## Support boundary

The cross-repository acceptance covers pinned evidence transport, simulated serving-plan alternatives, local deterministic verifiers, immutable run records, and a conservative hold receipt. It does not execute a target deployment, evaluate user task quality, establish real serving SLOs, authenticate a reviewer, authorize production writes, or promote Atlas claims. Those remain explicit end-to-end roadmap work.

## AgentOS restart-recovery slice — 2026-12-04

The read-only `roofline-plan-review` workflow now persists its input snapshot and digest, acquires a bounded worker lease, and exposes a tenant-authorized recovery endpoint for expired leases. Recovery resumes from committed verifier outputs and rejects active leases or hash mismatches. It clears the temporary recovery snapshot after successful completion; claims remain disabled and the receipt remains on hold.

- Exact fresh pair: RooflineOS `e69b00f6206bafce7c8ec3ae4eaadb6ebcd266d0`; Atlas `a873f3dd042e6dfd3c46d0239123c44220be9234`.
- Atlas backend: 153 passed. RooflineOS task-evaluator tests: 3 passed; site verifier passed.
- Paired mission smoke passed with five simulated candidates, ten synthetic target cases, seven AgentOS verifiers, and replay. V2 manifest attestation was allowlist-verified; target/model/hardware identity remained unverified; task quality remained `operator_supplied`; receipt was `hold`, claims and execution disabled.
- The database-reopen test exercises a fresh FastAPI lifespan in-process after closing and reopening the same SQLite file. It is not a hard-kill/process-supervisor test.
- This is limited to deterministic plan review. General AgentOS runs still use FastAPI `BackgroundTasks`; no durable queue or automatic recovery worker is claimed. Details: [AgentOS plan-review recovery acceptance](https://github.com/mehtama1234/frontier-signal-atlas/blob/codex/agentos-fail-fast-plan-verifiers/vision/acceptance/2026-12-04-agentos-plan-review-recovery.md).

## Paired CI pin refresh — 2026-12-04

The RooflineOS platform job exposed a stale integration pin: it checked out Atlas `799af94cd0730a31a4a6016e1deb768ca865cc73`, before the v2 target-response contract and current plan-review recovery changes. The contract comparison correctly failed on Atlas `README.md`; this was a cross-repository revision mismatch, not an application test failure. All three Atlas checkout steps in `.github/workflows/rooflineos-ci.yml` and the platform integration checkout in `.github/workflows/platform-ci.yml` now pin the exact accepted Atlas docs/code head `23b6df38cb2c5f13274cd6cd34a08d125ee658a4`. The paired journey passed locally against that checkout. Hosted Root checks on pin-refresh commit `4106190d15112d28c95155fad05dafdcd5ab698f` all passed: Research & Signal Desk [47318590634](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47318590634), RooflineOS Platform [47318590436](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47318590436), and RooflineOS & Signal-Desk [47318590517](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47318590517). The platform contract journey, frontend build, seven-workspace browser suite, and observability smoke all passed.

## AgentOS automatic plan-review recovery — 2026-12-04

Atlas now runs an in-process startup scanner that resumes expired, checkpointed `roofline-plan-review` runs through the existing hash verification and worker lease. It is confined to local deterministic review, makes no provider calls or external writes, records a system recovery event, and preserves `DecisionReceipt=hold`, `claims_allowed=false`, and `execution_authorized=false`. Root's four paired CI checkouts now pin Atlas `f08cecfd265ef28b5b992b60ec950e636a21cdfe` so hosted acceptance exercises the scanner implementation. The focused Atlas regression and full backend suite passed locally (3 focused recovery checks; 154 backend tests); fresh detached cross-repo validation and hosted checks are pending.
