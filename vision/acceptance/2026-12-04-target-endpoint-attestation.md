# Target endpoint attestation — paired acceptance — 2026-12-04

## Result

The paired implementation demonstrates challenge-bound possession of a configured synthetic target endpoint key, verified independently by Atlas AgentOS. This is a narrow provenance improvement in the flagship mission loop. It does not demonstrate model-weight identity, hardware identity, evaluator build identity, human identity, or measured task quality. Keep `target_identity_verified=false`, task quality `operator_supplied`, `claims_allowed=false`, `execution_authorized=false`, and `DecisionReceipt=hold`.

## Exact implementation revisions

| Repository | Revision | Role |
|---|---|---|
| RooflineOS / MIT 6.5940 | `88cad739543bdd5e741a983364293be34a8a1738` | Creates a fresh challenge, binds signed per-case response hashes to the immutable ExperimentRun, and stores attestations in the signed task report. |
| Frontier Signal Atlas / AtlasOS + AgentOS | `db67f2e2db991c3b92b1c962cee01e18c055e7ff` | Independently validates RS256 signatures and trust-map constraints; keeps endpoint attestation distinct from model/hardware verification. |
| RooflineOS CI pin update | `0fdc4780a6e330eb9f635e6287adf1f97177d226` | Pins the paired CI verifier to the exact Atlas implementation above. |

## Checks and journey

- RooflineOS backend suite: 72 passed from a detached checkout with `REPOS_ROOT=/workspace` and `FRONTIER_SIGNAL_ATLAS_ROOT=/workspace/scratch/atlas-target-attestation-db67f2e`.
- Atlas AgentOS suite: 127 passed from a detached checkout with `REPOS_ROOT=/workspace`.
- Cross-repo verifier: 10 synthetic cases scored 0.9; report origin verified; target endpoint attested; model/hardware identity false; seven AgentOS verifiers passed and replay succeeded; final receipt held with claims and execution unauthorized.
- RooflineOS site validation passed (8 files; no broken links, CDN leaks, or flagged clichés). Atlas validation passed (90/90 trends, 111 signals, 23/23 bet memos, 103 HTML pages).
- Hosted checks for `0fdc4780a6e330eb9f635e6287adf1f97177d226` all passed: Research & Signal Desk CI run `47301148619`, RooflineOS & Signal-Desk CI run `47301148641`, and RooflineOS Platform CI run `47301148617`.

The paired smoke used fresh detached worktrees at both implementation revisions. The exact source-pinned Atlas evidence file had SHA-256 `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`.

## Boundary and next gates

The target trust map is operator-provisioned and separate from RooflineOS report-signing keys. The endpoint signs a per-run challenge, ExperimentRun ID, case ID, canonical request hash, completion hash, target/model labels, origin, and timestamps. This proves possession of the configured endpoint key for the test response. It does not bind actual active weights or accelerator hardware. Target-key rotation, a standalone versioned wire contract with shared fixtures, the complete negative/failure matrix, a named supported runtime adapter, and independently measured workload quality/SLOs remain open. No production writes were enabled.

## Versioned contract follow-up

The target response is now explicitly `attestation_type=signal-desk.target-response`, `attestation_version=1`. Both repositories carry byte-identical schema and valid/invalid fixtures under `contracts/target-response-attestation/v1/`; the paired verifier rejects missing or differing copies. The verifier rejects unsupported versions and unexpected JWT claims. This versions the synthetic endpoint protocol; it does not authenticate model weights or hardware.

- Atlas contract and verifier: `241a15bd1b16147b49b83a7bd846cc3ab17027e2`.
- Shared schema SHA-256: `a0e371efa97d95b355f68e1c1f12caf9fc23d6730d892a0840865ba763d8c8af`.
- Valid-claims fixture SHA-256: `bf8a05a4337d038633362f48f8b1f4fafe604365ee105536e194e31ebebf22d0`.
- Unsupported-version fixture SHA-256: `fbcceaad53f560fffb861c5c94732fb5022a8c0bd9afa23ead81bdc7189d14e4`.
- Fresh local checkouts: RooflineOS 73 backend tests passed; Atlas AgentOS 129 backend tests passed; focused paired journey passed (10 synthetic cases, 7 verifiers, replay, hold receipt); site and Atlas corpus/site validators passed.
- RooflineOS CI now pins the Atlas contract at the exact revision above. Hosted checks for the resulting Root head are pending.
