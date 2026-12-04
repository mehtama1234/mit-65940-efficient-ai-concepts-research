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

Atlas now runs an in-process startup scanner that resumes expired, checkpointed `roofline-plan-review` runs through the existing hash verification and worker lease. It is confined to local deterministic review, makes no provider calls or external writes, records a system recovery event, and preserves `DecisionReceipt=hold`, `claims_allowed=false`, and `execution_authorized=false`. Root's four paired CI checkouts now pin Atlas `f08cecfd265ef28b5b992b60ec950e636a21cdfe` so hosted acceptance exercises the scanner implementation. Fresh detached pair (RooflineOS `070cfc8b47ac9273ef7c5d4eeced35c7b3b42ab4`, Atlas `f08cecfd265ef28b5b992b60ec950e636a21cdfe`) passed the cross-repository mission journey, RooflineOS task-evaluator tests (3), Atlas backend suite (154), Atlas `scripts/validate_all.py` (90/90 trends, 111 signals, 23/23 bet memos, 103 valid HTML pages), and RooflineOS `scripts/verify_site.py`. The mission remained simulated, task quality `operator_supplied`, and the receipt stayed on hold. All hosted checks passed on those implementation heads: RooflineOS Research [47319684720](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47319684720), RooflineOS/Signal-Desk [47319684899](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47319684899), RooflineOS Platform [47319684781](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47319684781), and Atlas CI/Pages [47319602743](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47319602743), validation [47319602753](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47319602753), Studio/Playwright [47319602739](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47319602739). See the paired [AgentOS recovery acceptance](https://github.com/mehtama1234/frontier-signal-atlas/blob/codex/agentos-fail-fast-plan-verifiers/vision/acceptance/2026-12-04-agentos-plan-review-recovery.md).

## Preregistered local serving diagnostic — 2026-12-04

This follow-up measured the pinned Qwen CPU artifacts against a 10-case synthetic developer-operations triage suite. The preregistered quality floor was 0.80 in every one of five scored runs; sequential pooled request p95 had to be at most 1,500 ms. Each model received one unscored full-suite warmup. The test protocol is a narrow experiment, not a workload-family pass.

| Candidate | Five scored run results | Pooled sequential p95 | Process high-water RSS | Diagnostic gate |
|---|---|---:|---:|---|
| Qwen2.5-0.5B-Instruct Q4_0 | 0.60 in all five runs | 444.142 ms | 811,280 KiB | Fail quality floor |
| Qwen2.5-1.5B-Instruct Q4_0 | 0.80 in all five runs | 795.676 ms | 1,993,256 KiB | Pass this diagnostic only |

- Evaluator revision: RooflineOS `2d9e5da6c1216ba937aa8c119ed76599a669cb90`; evaluator source SHA-256 `0f511e3332d8e84b3ac3902a925b0a31eca86a6f6c9a39aae3f71e529ff75208`.
- Frozen protocol: `platform/experiments/serving-triage-preregistered-2026-12-04/PREREGISTRATION.md`, SHA-256 `6e3b3b6ff86a87f267c3b7ef1607d2fef588ecbda1618b7dca66751e4c5395c0`; canonical suite SHA-256 `c56eb71fc94bcd94a1b5243e39db9ecd3929f3295a6bc8ff4eea23a6b030245d`.
- The manifest pins the two model artifact hashes, CPU wheel hash, adapter and runner hashes, candidate order, warmup/scored run references, report hashes, and metrics. Manifest SHA-256 `5b8e6491faad6219954199a2e579fa4a04aba517f1d6986485db6b329ceff78f`. `verify_evidence.py` rechecks report hashes, scores, p95 calculations, gate results, and the cached artifacts.
- Both candidates met this diagnostic's latency ceiling. The 1.5B candidate missed the `investigate` and `code` task-routing cases on every run and only met the quality threshold exactly. The 0.5B candidate missed four of ten tasks consistently.
- Evidence boundary: local un-attested endpoint; model and hardware identity unverified; task quality `operator_supplied`; latency is sequential HTTP round-trip time; no controller-versus-static comparison, concurrency goodput, energy measurement, human review, Atlas receipt, or production action. See the detailed [diagnostic report](../../platform/experiments/serving-triage-preregistered-2026-12-04/README.md).

## Measured serving report through Atlas hold receipt — 2026-12-04

A scored local Qwen trial is now carried as a durable RooflineOS `ExperimentRun` through Atlas AgentOS plan review and deterministic replay. From a fresh paired checkout (RooflineOS `aead541f3f4e36579d8df50323994323d75f7b91`; Atlas `f08cecfd265ef28b5b992b60ec950e636a21cdfe`), the command in the [serving diagnostic report](../../platform/experiments/serving-triage-preregistered-2026-12-04/README.md) imported trial 01 of the 1.5B candidate; report SHA-256 `a0fc53d7534df93ad866c56c5aa8bb4987529139249a6dcfdcea1a2286f22f73`.

- RooflineOS stored the exact 10-case report with `report_origin=operator_import`, a signed report digest, `operator_supplied` task quality of 0.80, and `operator_supplied` request timing.
- Atlas verified the RooflineOS report signature against the imported report and mission/plan/run identities, passed all seven verifiers, and replayed the verification unchanged.
- The endpoint supplied no per-case signature. Target, active model, and hardware identity remain unverified. The PlanBundle is only a simulated reference and its hardware candidate is not matched to the local CPU report.
- The final AgentOS `DecisionReceipt` is `hold`, `claims_allowed=false`, and `execution_authorized=false`. This demonstrates measured-report transport and human-gated review; it does not pass the serving-family target match or operational readiness gates.
- Hosted Root checks on integration commit `aead541f3f4e36579d8df50323994323d75f7b91` passed: Research [47324123188](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47324123188), RooflineOS/Signal-Desk [47324122991](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47324122991), and Platform [47324123252](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47324123252). The Platform run executed both the original synthetic challenge-bound journey and this imported-report hold-receipt journey.
- The documentation commit `8d04f1969104b65e05b73e2c51b47afc91b794ef` also passed hosted validation/build [47324632898](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47324632898), platform verification [47324632885](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47324632885), and RooflineOS/Signal-Desk [47324632950](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47324632950), including backend, frontend, site, observability, and browser E2E jobs. The deploy job was skipped by workflow conditions.

The paired journey is now a hosted step in RooflineOS Platform CI. Keep the [family acceptance matrix](platform-family-acceptance-matrix.md) open until a named workload and target pass matched quality/SLO, identity, concurrency, and rollback gates.

## Local Qwen signed-manifest journey — 2026-12-04

From clean paired checkouts at RooflineOS `7be31911ac5e7eaaba9efe53b35549b790126b87` and Atlas `dfef75d78e4d231114cde2cb25e3497b820ca70a`, the 1.5B Qwen Q4_0 model ran through a local CPU target that signed every challenge-bound response. RooflineOS signed the exact resulting report. Atlas verified the ten target response signatures, the allowlisted model/runtime manifest, the RooflineOS report signature, and deterministic replay through all seven AgentOS plan-review verifiers.

- Task quality was 0.80 operator-supplied over the synthetic pinned ten-case suite. Sequential evaluator-side request latency was p50 363.947 ms and p95 765.145 ms for this single run; these values do not establish TTFT/TPOT, offered-load goodput, concurrency behavior, energy, or cost.
- The signed manifest pins model artifact SHA-256 `dcd819ff094852c38faba6873d8ff0c9d51eadb2844539e52042ae5d647bbfdb`, runtime wheel SHA-256 `9a27213ff2b65614f3a25d87cf1721829588ed475650e84ded16a8dedb033426`, and adapter-plus-wheel build SHA-256 `da540e67dff32025fbd17f606401f9b50015eac4433489353e10cc2255d3b772`.
- Evidence is in the [reviewable evidence bundle](../../platform/experiments/qwen-signed-manifest-crossrepo-2026-12-04/README.md). Its offline verifier rechecks all bundle file hashes, ten target signatures, report signature, manifest pin, and hold receipt.
- Trust boundary: the target key and allowlist were generated by the same bounded E2E invocation; this demonstrates signature plumbing, not external key enrollment. The signed manifest does not independently prove active device weights. Model identity, target identity, and hardware attestation remain false. The host is an operator-reported KVM guest showing five CPUs and an AMD EPYC 9V74 label; the PlanBundle candidate remains simulated H100 and does not match this CPU runtime.
- The final Atlas `DecisionReceipt` is `hold`, `claims_allowed=false`, and `execution_authorized=false`. This run is exploratory and is not a preregistered comparison, human-reviewed quality study, or serving-family pass.
- Hosted Root checks on implementation commit `7be31911ac5e7eaaba9efe53b35549b790126b87` passed: validation/build [47327708547](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47327708547), platform verification [47327708514](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47327708514), and RooflineOS/Signal-Desk [47327708379](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47327708379), including site, backend, frontend, observability, and browser E2E jobs. The deploy job was skipped by workflow conditions.

The broader [serving-family gate](platform-family-acceptance-matrix.md) remains open until a supported plan matches the measured target and a representative held-out workload passes comparative SLO, concurrency, resource, review, and rollback gates.
