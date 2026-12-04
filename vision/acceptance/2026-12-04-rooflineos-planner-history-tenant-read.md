# RooflineOS planner history tenant reads — 2026-12-04

## Outcome

The quantization, edge/robotics, and cluster pretraining records now have scoped history APIs:

- `GET /api/v1/quant/recipes` requires signed `quant:read` plus `operator`.
- `GET /api/v1/edge/builds` requires signed `edge:read` plus `operator`.
- `GET /api/v1/cluster/plans` requires signed `cluster:read` plus `operator`.

Each API returns at most 100 rows, uses a stable descending database-ID cursor, filters within SQLite by the signed tenant, and omits rows with missing creator attribution. Legacy rows without owner/subject metadata remain hidden. Responses retain `telemetry_mode=simulated_physics_kernel` and `claims_allowed=false`. Owner/ID indexes support the cursor queries; append-only database triggers remain in place.

## Verification

- Focused tenant-read and tenant-write tests: 11 passed.
- Detached fresh RooflineOS checkout at `72b7855c821798a84d55427a6a9534135f91959c`, paired with detached Atlas checkout `1e74179710212ccd071e1cb2f9885cf96f150847` for canonical contracts: `FRONTIER_SIGNAL_ATLAS_ROOT=/tmp/atlas-pair-for-roofline /tmp/roofline-history-fresh-env/bin/pytest -q` from `platform/backend` — 72 passed, one upstream Starlette/httpx deprecation warning (10.78 seconds).
- Paired end-to-end smoke on those same detached commits: `FRONTIER_SIGNAL_ATLAS_ROOT=/tmp/atlas-pair-for-roofline ROOFLINE_PYTHON=/tmp/roofline-history-fresh-env/bin/python /tmp/roofline-history-fresh-env/bin/python platform/e2e/verify_cross_repo_plan_review.py` — pinned evidence SHA `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`, five simulated candidates, ten synthetic cases with 0.9 score, seven verifiers, replay, and final hold receipt with claims/execution disabled.
- Implementation commit: `72b7855c821798a84d55427a6a9534135f91959c` (`Add tenant-scoped planner history APIs`).

## Limits

This slice scopes history for the three planner record families only. It does not provide history reads for other simulation, upload, serving, or fleet records; authenticate the operator's natural-person identity or external model/target; or establish production readiness. The values remain simulated planner outputs, not hardware measurements.
