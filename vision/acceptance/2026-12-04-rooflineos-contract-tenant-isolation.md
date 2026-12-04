# RooflineOS Contract-Ledger Tenant-Isolation Acceptance

This increment scopes RooflineOS's shared versioned platform-contract ledger to signed tenants. It covers the evidence-to-mission-to-plan-to-run-to-receipt contract family, including contract history and the in-process verifier. It does not claim platform-wide isolation.

## Exact source revisions

| Repository | Revision | Ref |
|---|---|---|
| RooflineOS / MIT 6.5940 | `024e02ef3e1695fe3ae523e142d20a170e5a40a0` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas | `34eb91ead3ec9f927275b3dfaa670ebe4ccc0678` | `codex/agentos-fail-fast-plan-verifiers` |

The revisions are proposed in the open draft PRs #1 and #6. Neither is merged.

## Enforced boundary

- The append-only contract ledger stores an owner tenant and creating subject for `EvidenceBundle`, `MissionSpec`, `PlanBundle`, `ExecutionPlan`, `ExperimentRun`, and `DecisionReceipt` rows.
- Tenant ownership is derived from signed RS256 claims. The tenant participates in the storage digest, alongside canonical contract content and sorted lineage parents. Tenants may hold separate rows with the same deterministic contract ID.
- Contract compile requires `mission:compile` plus `operator`. In-process verification requires `mission:verify` plus `operator`. Contract history reads require `mission:read` plus `operator`. Task-suite run/import keeps `task-eval:run` plus `operator` and accesses only records owned by that tenant.
- Ledger get and parent/lineage lookups filter in SQLite by tenant. Cross-tenant requests that guess a contract ID receive 404. Anonymous compile/history access is rejected.
- A startup migration adds nullable ownership columns and tenant-aware indexes. Legacy rows with null ownership are hidden through the scoped API.
- The source contract payloads and public Atlas evidence are unchanged. RooflineOS still reports the final cross-repo receipt as `hold`, with `claims_allowed=false` and `execution_authorized=false`.

The scope excludes older simulation, recipe, edge, cluster, and fleet records plus non-contract APIs. It does not add key rotation, service-token delegation, human identity verification, target identity, or production writes. A signed subject claim alone is not a verified human identity.

## Fresh paired-checkout verification

Fresh sibling worktrees were used at the exact revisions above so the cross-repo test discovered Atlas evidence from Atlas rather than the RooflineOS checkout.

- RooflineOS backend: **56 passed**.
- Cross-repository HTTP journey: **passed**. It exercised signed contract compilation, cross-tenant contract-history denial, signed task-suite execution, seven AgentOS verifiers, and deterministic replay. The run reported five feasible plan candidates and ten synthetic task cases (score `0.9`).
- RooflineOS `scripts/verify_site.py`: **passed** (8 files).
- Atlas backend and factorial receipt-verifier suite: **92 passed** on Atlas revision `34eb91e`; Atlas validation and five-surface frontend browser E2E also passed from a fresh checkout.
- Cross-repo E2E source hash: `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`.
- Atlas CI runs `47264301188` and `47264301225` passed. Atlas Signal-Desk Studio run `47264301155` was still installing browser dependencies when this record was written. Root CI for `024e02e` had not yet started.

## Next gates

1. Tenant-scope older RooflineOS operational records and all remaining write/read APIs, or explicitly retire those routes from multi-user deployments.
2. Apply distinct creator/reviewer identity checks across human approval paths and verify human identity where policy requires it.
3. Implement per-hop service-token issuance/delegation, key discovery/rotation, and target/runtime identity.
4. Continue the flagship path through reproducible packaging, workload-matched target task/SLO measurements, staged approval, rollback, and reviewable Atlas proposals.

Until these gates pass, do not describe the whole platform as tenant-isolated or production-ready. Claims remain disabled and production writes remain off.
