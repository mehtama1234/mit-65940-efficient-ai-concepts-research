# AtlasOS and RooflineOS key-overlap acceptance — 2026-12-04

## Revisions and checks

- RooflineOS/FabricOS checkout: `347737a5a559e62d3b7691b143e66d7990c59b75`.
- AtlasOS/AgentOS checkout: `f817dd0d6cd96a6614fba5b6fb638870a1f9a3dd`.
- Atlas backend suite from a canonical fresh checkout: 113 passed; one existing Starlette/httpx deprecation warning.
- Atlas `scripts/validate_all.py`: passed; 90/90 trend packets, 23/23 bet memos, and 103 HTML pages validated.
- `platform/e2e/verify_cross_repo_plan_review.py`: passed with Atlas source packet SHA-256 `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`, five simulated RooflineOS plans, ten synthetic task cases scoring 0.9, seven AgentOS verifiers, and successful replay.

The workflow ended in `verifiers_passed_pending_human_decision` with a `hold` receipt, `claims_allowed=false`, and `execution_authorized=false`. It exercises the paired API contract; the target is synthetic and its identity is unverified. It is not measured model or hardware performance.

Both API planes now accept operator-configured overlapping RS256 PEM key sets selected by token `kid`, with compatibility for the previous single-PEM mode. Unknown or missing key IDs fail closed in key-set mode. These settings do not fetch remote JWKS, automate rotation, delegate service identity, or establish verified human identities. See the [AtlasOS key-overlap implementation and tests](https://github.com/mehtama1234/frontier-signal-atlas/blob/codex/agentos-fail-fast-plan-verifiers/vision/acceptance/2026-12-04-agentos-key-overlap.md) and the [RooflineOS key-overlap acceptance](2026-12-04-rooflineos-auth-key-overlap.md).
