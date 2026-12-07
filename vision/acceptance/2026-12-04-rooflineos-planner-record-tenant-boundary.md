# RooflineOS planner record tenant boundary — 2026-12-04

## Outcome

The three RooflineOS planner routes that persist derived inputs now require signed `operator` principals: quant recipe compilation uses `quant:compile`, edge/robotics synthesis uses `edge:plan`, and cluster pretraining plans use `cluster:plan`. Tenant and subject are taken from verified claims and stored with each persisted row.

SQLite startup migration adds nullable ownership columns and `(owner_tenant_id, created_at)` indexes to `quant_recipes`, `edge_builds`, and `cluster_plans`. Existing unowned rows stay unowned. Each table rejects row updates and deletes through application database triggers. No tenant-aware history read routes exist for these tables yet.

The `platform/dev.sh` quickstart and browser E2E harness explicitly select the local single-principal fixture so local planner interactions remain available. Deployed profiles still fail closed without signed issuer, audience, and signing key configuration.

## Verification

- Focused route boundary, migration, and append-only tests plus API contracts: 5 passed.
- RooflineOS backend suite: 65 passed.
- Frontend TypeScript check and production build: passed.
- Desktop and mobile E2E: all seven workspaces passed in light and dark modes, zero console errors, failed API calls, or overflow.
- RooflineOS site verifier: passed (8 files; no broken links, CDN leaks, or clichés).
- `git diff --check`: passed.
- Independent fresh paired clones were checked out at RooflineOS `73353cdc2586326c9aa25e8d6d9052a24c5b98ba` and Atlas `e2a766fcab4712edc3b289b1002272143e437ee3`, both clean. The RooflineOS suite used `FRONTIER_SIGNAL_ATLAS_ROOT` pointing to that paired Atlas checkout, matching CI's fixture requirement.
- Cross-repo mission review passed with five simulated candidates, ten synthetic evaluator cases, seven AgentOS verifiers, replay and experiment passed; final `DecisionReceipt=hold`, `claims_allowed=false`, `execution_authorized=false`, source SHA-256 `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`.

## Limits

These records are not yet available through tenant-aware history endpoints. Existing rows are not retroactively assigned to a tenant. This does not authenticate uploaded tensor handling, router-fleet operations, or other non-contract records; signed subjects are not verified humans. SQLite triggers do not provide tamper-proof audit storage. Simulated physics results remain `claims_allowed=false`.

