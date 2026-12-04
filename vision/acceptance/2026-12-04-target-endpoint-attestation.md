# Target endpoint attestation — paired acceptance — 2026-12-04

## Result

The paired implementation demonstrates challenge-bound possession of a configured synthetic target endpoint key, verified independently by Atlas AgentOS. This is a narrow provenance improvement in the flagship mission loop. It does not demonstrate model-weight identity, hardware identity, evaluator build identity, human identity, or measured task quality. Keep `target_identity_verified=false`, task quality `operator_supplied`, `claims_allowed=false`, `execution_authorized=false`, and `DecisionReceipt=hold`.

## Exact implementation revisions

| Repository | Revision | Role |
|---|---|---|
| RooflineOS / MIT 6.5940 | `88cad739543bdd5e741a983364293be34a8a1738` | Creates a fresh challenge, binds signed per-case response hashes to the immutable ExperimentRun, and stores attestations in the signed task report. |
| Frontier Signal Atlas / AtlasOS + AgentOS | `db67f2e2db991c3b92b1c962cee01e18c055e7ff` | Independently validates RS256 signatures and trust-map constraints; keeps endpoint attestation distinct from model/hardware verification. |
| Atlas target-response v1 contract and key validity policy | `799af94cd0730a31a4a6016e1deb768ca865cc73` | Defines shared v1 claims schema; requires per-key time windows, bounded to one year, supports overlap, and rejects out-of-window signatures. |
| Atlas target-attestation failure matrix | `e582f81efdbba3d14e204af62c420595c8eee5a9` | Adds regression cases for malformed, mismatched, expired, replayed, unsupported, and unsigned target evidence. |
| RooflineOS CI pin update | `0fdc4780a6e330eb9f635e6287adf1f97177d226` | Pins the paired CI verifier to the exact Atlas implementation above. |

## Checks and journey

- RooflineOS backend suite: 72 passed from a detached checkout with `REPOS_ROOT=/workspace` and `FRONTIER_SIGNAL_ATLAS_ROOT=/workspace/scratch/atlas-target-attestation-db67f2e`.
- Atlas AgentOS suite: 127 passed from a detached checkout with `REPOS_ROOT=/workspace`.
- Cross-repo verifier: 10 synthetic cases scored 0.9; report origin verified; target endpoint attested; model/hardware identity false; seven AgentOS verifiers passed and replay succeeded; final receipt held with claims and execution unauthorized.
- RooflineOS site validation passed (8 files; no broken links, CDN leaks, or flagged clichés). Atlas validation passed (90/90 trends, 111 signals, 23/23 bet memos, 103 HTML pages).
- Hosted checks for `0fdc4780a6e330eb9f635e6287adf1f97177d226` all passed: Research & Signal Desk CI run `47301148619`, RooflineOS & Signal-Desk CI run `47301148641`, and RooflineOS Platform CI run `47301148617`.

The paired smoke used fresh detached worktrees at both implementation revisions. The exact source-pinned Atlas evidence file had SHA-256 `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`.

## Boundary and next gates

The target trust map is operator-provisioned and separate from RooflineOS report-signing keys. The endpoint signs a per-run challenge, ExperimentRun ID, case ID, canonical request hash, completion hash, target/model labels, origin, and timestamps. This proves possession of the configured endpoint key for the test response. It does not bind actual active weights or accelerator hardware. Shared v1 schema/fixtures, manually managed overlapping key validity windows, and the target-attestation negative/failure matrix are implemented. Automated key distribution/rotation, a named supported runtime adapter, and independently measured workload quality/SLOs remain open. No production writes were enabled.

## Versioned contract follow-up

The target response supports explicitly versioned `attestation_type=signal-desk.target-response` claims for v1, v2, and v3. Both repositories carry byte-identical schemas and valid/invalid fixtures under `contracts/target-response-attestation/{v1,v2,v3}/`; the paired verifier rejects missing or differing copies. V1 proves challenge-bound endpoint-key possession. V2 additionally binds one signed model/runtime manifest to an operator-managed per-key allowlist. V3 binds each response to a selected candidate and its allowlisted model/runtime manifest under one route-plan hash, so a run may attest multiple candidates while rejecting route-plan drift or a candidate whose manifest changes mid-run. V3 still records what a trusted endpoint key asserts; it does not execute the route policy, independently prove active weights or hardware, or promote task-quality evidence. The paired journey requires a held receipt, `claims_allowed=false`, `model_identity_verified=false`, and `hardware_attested=false`.

The v3 verifier passed the Atlas schema and AgentOS verifier tests, including a mixed-candidate run and route-plan drift rejection. The RooflineOS paired smoke passed with 10 synthetic cases, 7 AgentOS verifiers, deterministic replay, and a hold receipt. Fresh-checkout evidence follows; hosted or release acceptance remains open.

## V3 fresh-checkout acceptance

- RooflineOS revision: `0594206f06c866cfc9e59f41177e6f4a3f2fa154` (includes the CI pin to the verified Atlas implementation).
- Atlas revision: `20c5e89411fa9f388727027c8412a5cf58d8fe74`.
- Both revisions were checked from detached fresh worktrees under `/workspace/fresh-pair-v3-final`.
- `pytest -q platform/backend/tests/test_target_attestation_contract.py platform/backend/tests/test_agent_verifier_gates.py` in Atlas: 65 passed.
- `pytest -q platform/backend/tests/test_task_evaluator.py` in RooflineOS: 3 passed; the paired E2E module and synthetic target passed Python compilation.
- `python3 platform/e2e/verify_cross_repo_plan_review.py` in the fresh RooflineOS worktree, pointed at the fresh Atlas checkout: five simulated plans, ten synthetic responses, two allowlisted candidate manifests under route-plan SHA-256 `4444444444444444444444444444444444444444444444444444444444444444`, seven AgentOS verifiers, and deterministic replay all passed. The receipt remained `hold`, with `claims_allowed=false` and `execution_authorized=false`.
- The task-quality score is synthetic and operator-supplied. This does not measure real serving quality, SLOs, resource use, hardware identity, or active model weights.
- Hosted Root checks on the CI-pin head `118f312e2ba1d37cbbf19bd8b10a134b33d01815` all passed: Research & Signal Desk [47331885285](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47331885285), RooflineOS & Signal-Desk [47331884807](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47331884807), and Platform [47331884790](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47331884790). The paired journey passed against Atlas `20c5e89411fa9f388727027c8412a5cf58d8fe74`.
- Hosted Atlas checks on the acceptance head `a9fa728cf62b97ad20e7d14a443ccc39efd98db5` all passed: validation [47331885662](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47331885662), CI & GitHub Pages [47331885572](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47331885572), and Studio/Playwright [47331885554](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47331885554).
- Production acceptance, measured workload quality/SLOs, active model-weight identity, and hardware attestation remain open.

## Tenant-scoped target-key authorization

Atlas now requires each target-key trust entry to list `allowed_tenant_ids`. Verification receives the tenant from the authenticated Atlas `DepartmentRun` record, never from the imported RooflineOS report. The verification result records the trust tenant and basis for audit. A correctly signed target response configured for tenant A is rejected when replayed into a run owned by tenant B; the resulting receipt remains `hold` with claims disabled.

The Atlas integration test covers the cross-tenant rejection. The paired synthetic run provides a positive same-tenant path.

- RooflineOS revision: `500452d40cbdaa85ee21910551c4a876319bf4ff`.
- Atlas revision: `dea02bccf14d9519c7683a76fa7612eac54f820c`.
- Both were checked from detached fresh worktrees in `/workspace/fresh-pair-tenant-500452d`.
- Atlas full backend suite: 158 passed; RooflineOS task-evaluator suite: 3 passed.
- Fresh paired journey: 10 synthetic responses, two allowlisted candidate manifests, seven AgentOS verifiers and replay; `DecisionReceipt=hold`, `claims_allowed=false`, and `execution_authorized=false`.
- The run demonstrates same-tenant trust and the Atlas tests reject cross-tenant reuse. This does not attest the target organization's identity or allow list correctness, and it does not demonstrate measured quality, production readiness, active weights, or hardware identity.
- After this code test, RooflineOS's CI checkout pin was advanced in revision `baddf05` to the Atlas tenant-scoped implementation above. The paired journey passed again from `/workspace/fresh-pair-tenant-final` at Root `baddf05` + Atlas `dea02bc`.
- Hosted checks passed on Root `baddf050dc473546d695507071ffa5be92ad0250`: Research & Signal Desk [47334326801](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47334326801), RooflineOS & Signal-Desk [47334326612](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47334326612), and RooflineOS Platform [47334326786](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47334326786). These include the Atlas-pinned paired journey and seven-workspace browser E2E.
- Atlas checks passed on `779594891bc1d8f6f0702ffc0a3c6d66bc5c7ef4`: validation [47334151133](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47334151133), Atlas CI & Pages [47334151109](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47334151109), and Signal-Desk Studio/Playwright [47334151123](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47334151123). Root's pinned Atlas runtime is `dea02bccf14d9519c7683a76fa7612eac54f820c`; Atlas docs-only checks were run against the acceptance branch head.

## V2 paired fresh-checkout evidence

- RooflineOS: `ccc5784163b7e02b7962bbde954a13ec05758eb4`.
- Frontier Signal Atlas: `09ae69032f26384d3e5260c72f0ae54bd712b9e5`.
- From detached clean checkouts, the RooflineOS task-evaluator tests passed (3); Atlas AgentOS verifier and contract tests passed (59); `scripts/verify_site.py` passed.
- `platform/e2e/verify_cross_repo_plan_review.py` passed across both checkouts: five simulated plan candidates, ten synthetic target cases, seven AgentOS verifiers, deterministic replay, v2 allowlisted manifest attestation verified, task quality stayed `operator_supplied`, and the receipt remained `hold` with claims and execution disabled.
- Atlas tests in a detached worktree require `REPOS_ROOT` to point at the checkout parent; the recorded run used `/workspace/fresh-checkouts`.
- These are synthetic integration checks. They do not establish active model weights, evaluator identity, hardware identity, real target performance, or production readiness.

- Atlas contract and verifier: `241a15bd1b16147b49b83a7bd846cc3ab17027e2`.
- Shared schema SHA-256: `a0e371efa97d95b355f68e1c1f12caf9fc23d6730d892a0840865ba763d8c8af`.
- Valid-claims fixture SHA-256: `bf8a05a4337d038633362f48f8b1f4fafe604365ee105536e194e31ebebf22d0`.
- Unsupported-version fixture SHA-256: `fbcceaad53f560fffb861c5c94732fb5022a8c0bd9afa23ead81bdc7189d14e4`.
- Fresh local checkouts: RooflineOS 73 backend tests passed; Atlas AgentOS 129 backend tests passed; focused paired journey passed (10 synthetic cases, 7 verifiers, replay, hold receipt); site and Atlas corpus/site validators passed.
- RooflineOS CI pins Atlas contract revision `241a15bd1b16147b49b83a7bd846cc3ab17027e2`. Hosted Root checks on `66bc4f6adf141b1e2f3a208868aaed3f564285bc` all passed: Research & Signal Desk [47303104760](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47303104760), RooflineOS & Signal-Desk [47303104935](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47303104935), and RooflineOS Platform [47303104941](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47303104941). The platform job passed backend tests, the paired Atlas → RooflineOS → AgentOS contract journey, frontend build, and seven-workspace Playwright.
- Atlas hosted checks on contract implementation `241a15bd1b16147b49b83a7bd846cc3ab17027e2` all passed: Atlas CI & GitHub Pages [47302904410](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47302904410), validation [47302904486](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47302904486), and Signal-Desk Studio with Playwright [47302904435](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47302904435).

## Target-key validity windows and overlap

Atlas target trust configuration requires per-`kid` Unix-second `not_before` / `not_after` bounds, capped at 365 days. A signed token's entire `iat`-to-`exp` interval must fit within its selected key's window. The trust map may contain old and new key IDs at once; tests sign different cases with both keys. Removing a compromised key ID immediately rejects it. Distribution, scheduled rotation, and revocation workflow remain operator-managed.

- Atlas verifier revision: `799af94cd0730a31a4a6016e1deb768ca865cc73`.
- Full Atlas backend suite: 133 passed; paired RooflineOS → Atlas journey passed with seven verifiers and a hold receipt.
- Root CI now pins Atlas `799af94cd0730a31a4a6016e1deb768ca865cc73`. Hosted Root checks on `a35cc3ea8f319b682c2e059407c6a32f49655319` all passed: Research & Signal Desk [47304251539](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47304251539), RooflineOS & Signal-Desk [47304251460](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47304251460), and RooflineOS Platform [47304251562](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47304251562). The platform run passed backend pytest, the paired contract journey, frontend build, and all seven workspaces in Playwright.
- Atlas hosted checks on the key-window implementation revision `799af94cd0730a31a4a6016e1deb768ca865cc73` all passed: validation [47304023842](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47304023842), Atlas CI & GitHub Pages [47304023843](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47304023843), and Studio/Playwright [47304024080](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47304024080).

## Target-attestation failure matrix

Atlas AgentOS tests fail closed for a bad request/completion digest, signed target/origin/model mismatch, report target/origin/model outside trust policy, invalid time window, malformed token or public key, modified signature, unsupported algorithm/version, unknown key ID, replayed challenge/run, and duplicate result case. A missing target signature remains an explicit unverified result and does not upgrade task quality.

- Atlas test/documentation revision: `e582f81efdbba3d14e204af62c420595c8eee5a9`.
- Focused verifier-gate suite: 55 passed; full Atlas backend suite: 147 passed.
- Atlas validation [47305673317](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47305673317) and CI & Pages [47305673336](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47305673336) passed on failure-matrix revision `e582f81efdbba3d14e204af62c420595c8eee5a9`. Studio/Playwright [47305673310](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47305673310) had an initial AgentOS approval-button timeout; retry attempt 2 passed the full five-surface suite on the same SHA. The paired Root CI pin remains `799af94`, the exact Atlas runtime implementation; this follow-up adds tests and acceptance documentation only.
- Root checks on acceptance head `d8a3abd88630a684b4ce26fcd9f47a4d629eebf4` passed: Research [47305885975](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47305885975), Platform [47305886011](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47305886011), and RooflineOS/Signal-Desk [47305886130](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47305886130).
