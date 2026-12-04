# RooflineOS serving and fleet tenant boundary — 2026-12-04

## Outcome

Serving simulation, local proxy benchmarking, fleet status inspection, and denied fleet policy requests now require distinct signed operator scopes: `serving:simulate`, `serving:bench`, `serving:fleet-read`, and `serving:fleet-policy`. Fleet targets remain constrained by the configured exact-origin allowlist. Unauthenticated requests do not perform network access.

Serving simulation, benchmark, fleet inspection, and denied policy rows store tenant and subject claims. Fleet inspection appends the bounded response to the ledger for audit. Fleet policy application remains disabled; after authorization and validation it records the denied attempt and returns 503 without a remote write.

The `serving`, `live_router_bench`, `router_fleet_status`, and `router_fleet_policy_denied` ledger modules are tenant-private. Ledger list, diff, CSV, and metrics views omit these rows for anonymous readers, other tenants, and legacy unowned records. Shared unowned simulation records remain visible.

## Verification

- Focused serving, fleet, telemetry, identity, and ledger tests: 27 passed.
- RooflineOS backend suite: 69 passed.
- Frontend typecheck and production build: passed.
- Desktop/mobile E2E: all seven workspaces passed in light and dark modes; zero console errors, failed API calls, or overflow.
- Cross-repo Atlas → RooflineOS → AgentOS mission review: five simulated candidates; ten synthetic evaluator cases; seven verifiers; replay and experiment passed; final receipt `hold`, with `claims_allowed=false` and `execution_authorized=false`.
- Site verifier and `git diff --check`: passed.
- Fresh paired clones were independently checked at RooflineOS `d023c3275bc35485504cd4823c2b2454c0a118fc` and Atlas `e2a766fcab4712edc3b289b1002272143e437ee3`, both clean. The complete final verification passed against this exact pair.
- The initial clean-clone suite exposed that `/api/v1/runs` is public shared history while tenant-owned rows are read through `/api/v1/ledger/runs`. The test now proves the private serving row is absent from public history and visible through the owner's protected ledger read.

## Limits

This slice does not add per-tenant rate or spend quotas, a general egress proxy, verified human identities, measured target SLOs, canary/rollback authorization, or production fleet policy writes. Local proxy and planning results remain simulated or synthetic; no measured-target claim is enabled.
