# Cross-Repository AgentOS Run Authorization Acceptance

This increment scopes persisted AgentOS DepartmentRuns to signed tenant identities and verifies the RooflineOS-to-Atlas run, read, replay, and cross-tenant denial path. It is one bounded identity slice; it does not establish complete platform identity or tenant isolation.

## Exact source revisions

| Repository | Revision | Ref |
|---|---|---|
| RooflineOS / MIT 6.5940 | `5e195105425e002909fea21525c83ebb727b7a4f` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas / AgentOS | `bed5921cfa3800b460055e3f7e4886b22ff902ff` | `codex/agentos-fail-fast-plan-verifiers` |

The changes are proposed in the open RooflineOS draft PR #1 and Atlas draft PR #6. Neither has been merged.

## Enforced boundary

- AgentOS launch requires `agent:run` and an operator or service role. Read, detail, stream, and telemetry routes require `agent:read` and filter by the run's tenant. Replay requires `agent:run`, preserves the tenant, and leaves the original event history unchanged.
- Approval requires `agent:approve` and a reviewer role. The run creator cannot approve their own run. Approval events identify the signed subject and tenant claims.
- Existing databases migrate to nullable run owner and creator fields; legacy unowned runs are not exposed through protected run routes.
- Identity is RS256 with explicit issuer, audience, key, and environment profile. Production defaults fail closed. An explicit local/test fixture supports local browser verification only.
- Root-to-Atlas E2E uses distinct signed service audiences/tokens and verifies anonymous denial, launch, read, replay, and other-tenant denial. Reviewer separation is independently exercised by Atlas backend and browser tests.

Signed subjects are claims, not verified people. This does not isolate MissionSpec, PlanBundle, ExperimentRun, DecisionReceipt, or all stored artifacts by tenant. Service-token delegation/issuance, key rotation and discovery, target identity, bounded egress, and authorization across every mutation route remain open. No production write is authorized.

## Verification evidence

- RooflineOS backend: **54 passed** on the paired fresh checkout at root `4e975dc` and Atlas `bed5921`; the current root E2E edit only removes the optional second approval journey, and the exact commit E2E was rerun successfully.
- Atlas backend: **84 passed** in an isolated virtual environment on the paired fresh checkout.
- Cross-repository HTTP journey on exact revisions: **passed**. It reported five feasible plan candidates, ten synthetic evaluator cases (score `0.9`), seven Atlas verifiers, replay, and source hash `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`. The DecisionReceipt remained `hold`, `claims_allowed=false`, and `execution_authorized=false`.
- Atlas `scripts/validate_all.py`: **passed** (90/90 trends, 111 signals, 23/23 bets, 103 HTML files); frontend build and browser E2E passed all five surfaces on the fresh paired checkout.
- Root `scripts/verify_site.py`: **passed** (8 files) on the fresh paired checkout.
- Root CI for `5e195105425e002909fea21525c83ebb727b7a4f`: MIT Research run `47262811616`, RooflineOS & Signal-Desk run `47262811600`, and RooflineOS Platform run `47262811481` all passed.
- The prior root Platform CI run `47262184403` failed in the optional separate human-gate approval journey. That journey was removed from the cross-repository smoke path because the independently maintained Atlas backend and browser suites cover reviewer separation and approval. It does not change the protected root-to-Atlas plan review/replay acceptance path.

## Next acceptance gates

1. Add durable tenant ownership and cross-tenant negative tests for every mission, plan, evaluation, receipt, and artifact record.
2. Implement service identity issuance/delegation for each service hop and key discovery/rotation with unknown-key and overlap tests.
3. Protect all mutation and sensitive-artifact routes; establish verifiable human and target identities with separation of duties.
4. Continue the flagship measured serving path with reproducible packaging, workload-matched task/SLO evidence, staged execution, rollback, and reviewable receipts.

Until these gates pass, keep claims disabled and describe all synthetic evaluator results as synthetic rather than hardware measurements.
