# Extraction Decision Tenant-Isolation Acceptance

This increment applies signed identity and tenant filtering to Atlas extraction `DecisionRun` records and their directly linked review artifacts. It builds on the broader RooflineOS and Atlas north-star journey without claiming platform-wide isolation.

## Exact source revisions

| Repository | Revision | Ref |
|---|---|---|
| RooflineOS / MIT 6.5940 | `c6b3d631cae1f0477f672bf565a1be09a30505b2` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas | `34eb91ead3ec9f927275b3dfaa670ebe4ccc0678` | `codex/agentos-fail-fast-plan-verifiers` |

Both repository changes are on their existing open draft PRs (#1 and #6). Neither is merged.

## Enforced boundary

- Extraction DecisionRun creation requires signed `decision:run` plus `operator`; list, read, cost preview, and receipt routes require `decision:read`; review requires `decision:review` plus `reviewer`; outcome writes require `decision:observe` plus `operator`.
- Run history and all reads filter by `owner_tenant_id`. Blind-review session lookup, answer recording, and receipt generation resolve through the parent run's tenant. Outcome observations require the parent run to belong to the caller's tenant.
- Published comparison replays use stable tenant-specific IDs, so two tenants do not contend for one deterministic run row.
- Review receipts include the signed authorizing subject and tenant claims. These are signed claims, not verified human identities, and extraction DecisionRun review does not yet prevent the creating subject from also holding reviewer permission.
- Existing databases receive nullable owner and creator columns plus a tenant index. Legacy unowned rows are hidden through protected endpoints.
- AgentOS verifier alerts now select the latest DecisionRun within the AgentOS run's tenant, preventing a verifier event from attaching an observation to another tenant's decision.
- Default production profile fails closed. Local browser tests use the explicit local-only identity fixture.

This increment does not tenant-scope Atlas claims/reviews/watchlists, imported RooflineOS MissionSpec/PlanBundle/evaluation records, arbitrary artifacts, or every Atlas API route. It does not add service-token delegation, key rotation, human identity verification, target identity, or production writes.

## Fresh-checkout verification

Fresh Git worktrees at the exact revisions above produced the following evidence:

- Atlas backend plus frozen factorial-verifier suite: **92 passed**.
- Atlas `scripts/validate_all.py`: **passed** (90/90 trends, 111 signals, 23/23 bets, 103 HTML pages).
- Atlas fresh frontend `npm ci`, `npm run build`, and browser E2E: **passed** across all five surfaces with zero console, page, or network errors.
- RooflineOS backend: **54 passed**.
- RooflineOS-to-Atlas HTTP journey: **passed**; five plan candidates, ten synthetic task cases (score `0.9`), seven AgentOS verifiers, replay, hold receipt, `claims_allowed=false`, and `execution_authorized=false`.
- RooflineOS `scripts/verify_site.py`: **passed** (8 files).
- Cross-repo E2E source hash: `2ac3cd6f876c6edad3a661b59add90265f2d11624c85fe7c86e7ee86a70cf28c`.
- Atlas CI on `34eb91e`: Atlas CI & Pages `47264301188`, Validate `47264301225`, and Signal-Desk Studio `47264301155` all passed.
- RooflineOS CI on `c6b3d63`: Platform `47264323374` passed; MIT Research `47264323127` passed; RooflineOS & Signal-Desk `47264323236` was still completing its browser E2E when this record was drafted.

## Next gates

1. Extend tenant ownership to all imported MissionSpec, PlanBundle, ExperimentRun, DecisionReceipt, Atlas review, watchlist, and artifact records.
2. Enforce distinct creator/reviewer identities for extraction decisions and bind audit actors to verifiable human identities where required.
3. Add per-hop service identity delegation, key discovery/rotation, target identity, and comprehensive authorization of write and egress routes.
4. Continue the flagship serving path toward reproducible target execution and workload-matched task/SLO measurements; keep synthetic results clearly labeled.

Until these gates pass, do not describe the platform as tenant-isolated or production-ready as a whole. Keep claims disabled and production writes off.
