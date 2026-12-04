# RooflineOS telemetry calibration tenant boundary — 2026-12-04

## Outcome

Operator-supplied calibration imports and rejected-input audit events now carry the signed principal's tenant and subject in the simulation ledger. `telemetry:calibrate` plus the `operator` role is required for writes. `ledger:read` plus `operator` limits tenant-owned calibration visibility in ledger list, diff, CSV export, and Prometheus metrics routes.

Unauthenticated ledger reads continue to expose unowned shared simulation records, but cannot enumerate, diff, export, or scrape tenant-owned calibration rows. Existing unowned calibration records are hidden from these surfaces. Tenant reads combine shared simulation records with only the caller's tenant's calibration rows. The SQLite startup migration adds nullable ownership fields and an index; simulation run rows reject updates and deletes through triggers.

The local observability Compose profile uses `PLATFORM_ENVIRONMENT=local` with `PLATFORM_AUTH_LOCAL_FIXTURE=true`, giving the local demo a single `local-fixture` principal. This is only a local development convenience. It does not create user accounts or authorize a multi-user deployment. Other unowned operational record families remain outside this slice.

## Verification

- Focused calibration/ledger/migration tests: 16 passed.
- RooflineOS backend suite: 61 passed.
- RooflineOS desktop/mobile browser E2E: all seven workspaces passed in both viewports with zero console errors, failed API calls, or layout overflow. The harness now starts the local Vite binary directly so teardown closes the actual server process and subsequent runs cannot reuse an orphaned preview server.
- Observability Docker Compose configuration validation: passed.
- RooflineOS site verifier: passed (8 files, no broken links, CDN leaks, or clichés).
- Identity tests cover anonymous write/read rejection, missing-scope denial, and tenant-specific list, diff, CSV, and `/metrics` visibility.

## Limits

This covers operator-supplied calibration rows only. Other simulation, recipe, edge, cluster, and fleet records remain outside this tenant boundary. Calibration source origin and hardware identity remain unverified; values remain labeled `operator_supplied_telemetry` and `claims_allowed=false`. SQLite triggers are not a tamper-proof audit system. The local fixture must not be enabled in networked or multi-user deployments.

Exact commit pair and fresh-checkout evidence will be added after verification.
