# Closed-Loop Platform Authorization Boundary

## Purpose

This document defines the identity and authorization seam for AtlasOS, FabricOS/RooflineOS, and AgentOS. It is an architecture and acceptance target; the current applications do not yet satisfy it.

RooflineOS task-evaluation and mission APIs and Atlas AgentOS protected routes verify RS256 bearer tokens against explicit issuer/audience/key configuration. They accept a legacy static PEM, an operator-configured overlapping PEM set selected by JWT `kid`, or an explicitly configured HTTPS JWKS endpoint with bounded response size, timeout, redirect policy, and in-memory key cache. JWKS discovery refreshes keys after the configured cache window; it does not issue tokens or establish a workload-identity exchange. RooflineOS requires route-specific scopes and `operator`; AgentOS run/replay requires `agent:run` plus an operator/service role, read/stream/telemetry requires `agent:read`, and approval requires `agent:approve` plus reviewer. AgentOS `DepartmentRun` records store tenant and creator claims, and run reads, telemetry, replay, and approval are tenant-filtered. A signed subject token alone does not prove an individual human. Other Atlas entities, RooflineOS mission/plan ownership, artifacts, and all other mutation routes remain outside these increments. This is not platform-wide or production authorization. See the [JWKS verification acceptance](acceptance/2026-12-04-jwks-verification.md), [AtlasOS key-overlap acceptance](https://github.com/mehtama1234/frontier-signal-atlas/blob/codex/agentos-fail-fast-plan-verifiers/vision/acceptance/2026-12-04-agentos-key-overlap.md), and [paired checkout evidence](acceptance/2026-12-04-atlas-key-overlap-pair.md).

For subjects prefixed `service:`, both API verifiers also require the receiver's `PLATFORM_AUTH_SERVICE_POLICIES_JSON` mapping. It derives roles from an exact service-subject allowlist and intersects configured scopes with scopes in the signed token; token-supplied roles do not grant service authority. Missing configuration fails closed, unmapped services are denied, and `reviewer` / `atlas_curator` roles cannot be assigned to service principals. This is receiver-side policy configuration, not an identity provider or token exchange.

## Authorization model

The serving identity provider issues short-lived signed access tokens. Each API verifies the token locally against a configured issuer and audience, an allowlisted signing algorithm, and cached/rotatable trusted public keys. Validation requires a subject, expiration, not-before where present, tenant identity, and explicit roles/scopes. APIs reject unsigned tokens, wrong issuers/audiences, expired tokens, unknown keys, missing tenant identity, and unrecognized authorization context. A caller cannot set its own principal, tenant, role, approval, or audit actor in the request body.

Local development may use an explicit local-only identity fixture. Deployed profiles must fail closed if issuer, audience, or trusted signing keys are absent. There is no implicit development fallback in a deployed profile.

| Capability | Example scope | Required boundary |
|---|---|---|
| Read public research and deterministic planning | `atlas:read`, `fabric:plan` | May be available without a user account only for explicitly public, non-persistent inputs and bounded computation. |
| Append a claim review or watchlist observation | `atlas:review`, `atlas:watchlist-write` | Authenticated reviewer/operator; preserve source and review history. |
| Launch, replay, or advance an AgentOS run | `agent:run` | Authenticated subject and tenant; enforce per-run budgets and tenant-filtered inputs/artifacts. |
| Approve a gate or authorize an action | `agent:approve`, `fabric:execute` | Named human approver with appropriate role; approval subject must differ from the requesting agent/service where policy requires separation of duties. |
| Propose repository publication | `atlas:propose` | Authorized publisher identity; create a reviewable PR only, retain human merge gate. |
| Simulate serving, inspect an allowed router fleet, run the local proxy benchmark, or request a fleet policy change | `serving:simulate`, `serving:fleet-read`, `serving:bench`, `serving:fleet-policy` | Signed operator identity; tenant-owned simulation and fleet audit records; exact target allowlist for outbound inspection. Policy mutation stays disabled pending approval, canary, and rollback. |
| Read or delete retained raw artifacts | `artifact:read`, `artifact:delete` | Tenant ownership, role-checked access, retention/deletion policy, and audit event for every read or deletion. |

Pure reads and deterministic computations must remain separate from persistent writes, outbound provider calls, publication, and runtime changes. A `POST` method alone does not determine risk; the implementation must classify each route by durable mutation, external cost/egress, and operational effect.

## Route inventory to protect

The current FastAPI route surfaces include at least these state-changing or externally consequential groups:

- **Atlas / AgentOS:** Meaning Review creation, watchlist status and observation writes, review-ledger proposal creation, agent run launch/replay/gate approval, decision submission/review, outcome submission, and blind-review judgments.
- **RooflineOS / FabricOS:** contract compilation that persists MissionSpec/PlanBundle contracts, task-report import/run, live router benchmarks, router policy changes, ledger calibration, and any staged/production adapter operation.
- **Both planes:** generated artifacts and reports that become durable or are exposed through later read routes.

The inventory must be maintained from the route definitions and tests as APIs change. Protecting only one route group cannot be represented as platform-wide identity or authorization.

## Service identity across planes

Human access tokens and machine credentials have different audiences and permissions. Atlas, RooflineOS, and AgentOS service calls use a distinct service identity or a validated delegated identity with explicit audience and scope. Do not forward a target API key, repository token, or general-purpose user bearer credential across services. Each hop records the calling service, delegated subject when present, tenant, authorization decision, and input artifact digests.

### Service-token decision

Cross-plane service credentials are issued by a deployment workload-identity provider (or a standards-based token exchange backed by that provider). Atlas, RooflineOS, and AgentOS verify those credentials; application code in these repositories does not mint service bearer tokens or keep a shared signing private key. A caller obtains a short-lived token for the exact receiving service and sends it only to that audience over the configured service connection. If the deployment cannot provide a trusted workload identity, the integration stays disabled rather than falling back to a static environment token, user bearer, repository credential, or locally generated token.

The receiver validates the signature and key ID, exact issuer and receiver audience, allowed signing algorithm, expiry and not-before, calling service identity, tenant context where records are tenant-owned, and the requested route scope. A receiver-side service policy maps the verified workload identity to permitted roles and scopes; caller-supplied role names do not grant authority. The token should identify the workload as the authenticated actor (`sub` or the provider's equivalent) and may carry an explicitly delegated user subject only when a trusted exchange preserves that subject and records the calling service separately (`act` or equivalent). A service subject is never treated as a human approver. Human approval remains a separate identity and action.

For example, an AgentOS workload asking RooflineOS to compile a mission receives a RooflineOS-audience token limited to the required compile operation and tenant. RooflineOS records the authenticated AgentOS workload, tenant, authorization decision, request ID, and canonical MissionSpec/EvidenceBundle digests. A later callback into AgentOS requires a separately issued AgentOS-audience token; the RooflineOS token is not reused. Neither hop authorizes router policy changes, deployment, Atlas claim promotion, or publication unless the receiver independently validates the required scope and approval.

Service audit events retain issuer, workload identity, optional delegated subject, tenant, receiver/audience, granted scope, authorization outcome, request/correlation ID, and input/output artifact digests. They never retain access tokens, private keys, or unrelated provider credentials. Token exchange, key discovery/rotation, audience validation, service-to-service authorization, tenant propagation, and failure behavior must be exercised in a fresh paired checkout. Expired, wrong-audience, wrong-service, wrong-tenant, insufficient-scope, unknown-key, and unavailable-identity-provider cases fail closed. A timeout, cancellation, or retry must not create duplicate durable work or erase the denied/failed attempt.

This is the implementation contract, not evidence that a workload identity provider or service-to-service call is deployed. Current local paired checks use separately configured test principals and signed report provenance; they do not prove production workload identity. Production writes remain disabled until a concrete provider binding and the acceptance gates below are independently verified.

Target authentication is separate from operator authentication. An authenticated operator selecting a URL does not prove which model or hardware answered. Runtime identity requires an adapter-specific trust mechanism and a separately verifiable runtime/model manifest; hardware attestation is a further claim and remains unavailable until a supported attestation source is tested.

## Tenant and artifact boundary

Before enabling multi-user access or retaining raw prompts/completions:

1. Add an immutable tenant owner to every durable mission, run, review, receipt, and artifact reference.
2. Derive tenant ownership from the verified token, never from a request field.
3. Apply tenant predicates in the storage access layer and in background/replay jobs, not only in HTTP handlers.
4. Test that a principal from tenant A cannot list, fetch, replay, approve, export, or delete tenant B records, including by guessing IDs.
5. Define artifact encryption, authorized retrieval, deletion/expiry, backup behavior, and audit retention.
6. Record access and deletion events without copying raw secret or bearer values into logs.

Until those checks pass, raw prompt/completion artifacts remain unavailable; minimized case outcomes and content digests may be retained with their evidence class and limitation labels.

## Acceptance gates

1. **Token verification:** integration tests use a local test issuer and keys to prove valid tokens pass and forged signatures, unsigned tokens, wrong issuer/audience, expiry, unknown key, and missing tenant fail closed. Rotation from old to new signing keys has a documented overlap window.
2. **Route authorization:** tests assert each mutation/egress route requires its intended scope. A read-only token cannot write, an evaluator cannot approve, an agent cannot self-approve, and an unauthorized publisher cannot create a PR proposal.
3. **Tenant isolation:** storage-level tests cover list, get, replay, approval, export, artifact retrieval, and deletion across two tenants.
4. **Audit identity:** receipts derive actor and tenant from verified claims, contain the authorization decision and relevant input hashes, and never retain bearer tokens.
5. **Service-to-service identity:** fresh-checkout E2E obtains short-lived receiver-specific tokens from the configured workload-identity provider or its trusted token exchange; verifies issuer/audience/scope and service identity at every cross-repo hop; confirms tenant and optional delegated-subject propagation; and proves that static-token fallback, audience reuse, self-approval, and credential logging are rejected.
6. **Deployment profile:** production startup fails closed without identity configuration; local fixtures are not reachable or enabled in the deployed profile.

Only after these gates pass may the platform describe user identity, role authorization, or tenant isolation as supported. Production writes and raw-output retention remain disabled until then.

## Implemented increment: RooflineOS task evaluation

- For RooflineOS APIs, `PLATFORM_AUTH_ISSUER`, `PLATFORM_AUTH_AUDIENCE`, and exactly one of `PLATFORM_AUTH_PUBLIC_KEY_PEM`, `PLATFORM_AUTH_PUBLIC_KEYS_JSON`, or `PLATFORM_AUTH_JWKS_URL` are required for protected writes; missing or ambiguous configuration returns 503. JWKS mode requires an HTTPS endpoint, no redirects or environment proxies, a 64 KiB response cap, a three-second total response bound, at most 32 keys, and a cache window set by `PLATFORM_AUTH_JWKS_CACHE_SECONDS` from 30 to 3600 seconds (default 300). Only public RSA RS256 signing keys with a modulus from 2048 to 8192 bits are accepted. A cached unknown `kid` is rejected without a forced fetch; key additions become visible after the cache expires. Endpoint errors, malformed key sets, and oversized responses fail closed. Static PEM and configured PEM-set modes remain supported for compatibility. A `service:` principal additionally needs a receiver-specific entry in `PLATFORM_AUTH_SERVICE_POLICIES_JSON`; otherwise verification fails closed. Entries contain only `roles` and `scopes`, with service roles derived from policy and effective scopes intersected with the token.
- The runtime profile defaults to `production`; these writes are enabled only in explicit `local` or `test` profiles. Production, staging, and unrecognized profiles fail closed until staged execution and approval gates are implemented.
- Verification is restricted to RS256 and requires issuer, audience, subject, expiration, tenant ID, and scopes. Run/import requires both `task-eval:run` scope and `operator` role. Invalid signatures, wrong issuer/audience, expired tokens, missing tenant, missing scope, or missing role fail closed.
- Idempotency keys are scoped to signed subject and tenant. The report stores identity claims and never stores the bearer token; it does not establish that the subject is an individual human.
- The legacy single-PEM configuration is one static verification key. The explicit JSON key-set mode accepts multiple active keys during manual rotation overlap. The configured JWKS mode fetches public keys from one operator-specified HTTPS endpoint and refreshes its cache after expiry; it does not fetch an OIDC discovery document, issue or exchange workload tokens, automate signing-key rotation, or prove the operator's identity/key-management process.
- The initial task-evaluation increment records tenant claims in ExperimentRun evidence but did not isolate durable contracts. Tenant isolation for the shared RooflineOS contract ledger is covered in the following increment. Atlas AgentOS run authorization is covered below; an application-to-application service call that issues or delegates its own scoped token is not yet implemented.

## Implemented increment: Atlas AgentOS run lifecycle

- `DepartmentRun` stores the signed tenant owner and creator subject. A startup migration adds nullable columns and a tenant index to existing databases; old rows with no owner are not visible through the protected run endpoints.
- Launch requires `agent:run` and operator or service role. Detail, stream, and aggregate telemetry require `agent:read` and filter by tenant. Replay requires `agent:run` and can only replay a run in the same tenant.
- Approval requires `agent:approve` and reviewer role, rejects the creator subject, and records the approving subject and tenant in the event history. This separates signed principals, not necessarily distinct humans.
- `PLATFORM_ENVIRONMENT` defaults to `production`; these endpoints fail closed outside explicit `local` or `test`. An explicit `PLATFORM_AUTH_LOCAL_FIXTURE=true` works only with `PLATFORM_ENVIRONMENT=local` for the local browser demo.
- This is scoped to AgentOS DepartmentRun data and endpoints. Extraction DecisionRun data is a separate Atlas-local increment recorded below. Atlas claims/reviews, watchlists, imported mission/plan data, and general artifacts are not tenant-filtered. API principal verification can use an operator-configured JWKS URL; this does not establish workload-token issuance or exchange.

## Implemented increment: Atlas extraction decisions

- Extraction `DecisionRun` records carry tenant-owner and creator-subject claims. Launch uses `decision:run`; reads and receipts use `decision:read`; human review uses `decision:review` with reviewer role; outcome writes use `decision:observe` with operator role.
- Decision history, run reads, review receipts, blind-review sessions, and outcome observations resolve through the run's tenant. Cross-tenant run and child-record access is hidden as not found. Published comparison replays use stable tenant-specific IDs.
- A startup migration adds nullable owner/creator columns and a tenant index. Existing rows without an owner are not exposed through the protected endpoints.
- Extraction decision review rejects the run creator's signed subject; migrated runs with no creator subject fail closed. A different same-tenant reviewer may read only a completed blind-session receipt and cannot resume or submit judgments to that reviewer's session. These signed claims prove different subjects, not different natural persons. Atlas acceptance evidence is in [the extraction review separation record](https://github.com/mehtama1234/frontier-signal-atlas/blob/codex/agentos-fail-fast-plan-verifiers/vision/acceptance/2026-12-04-extraction-review-separation.md).
- Tests cover anonymous rejection, missing scope/role, cross-tenant read/outcome denial, and repeatable migration. The Atlas extraction review surfaces now require the explicit local/test identity profile and fail closed by default in production.
- This does not scope Atlas claim/review/watchlist records or arbitrary artifacts. It does not provide workload-token issuance/exchange, automated key rotation, verified human identities, or production-ready identity operations.

## Implemented increment: RooflineOS platform contracts

- Append-only `EvidenceBundle`, `MissionSpec`, `PlanBundle`, `ExecutionPlan`, `ExperimentRun`, and `DecisionReceipt` rows store tenant owner and creating subject as ledger metadata. Tenant participates in record digest derivation, together with the canonical contract JSON and sorted parent IDs, so identical contract IDs in two tenants produce isolated ledger rows.
- `/compile-contract` requires `mission:compile` plus `operator`; `/contracts/{id}/verify-in-process` requires `mission:verify` plus `operator`; `/contracts/{id}` requires `mission:read` plus `operator`. Task suite execution and report import retain their `task-eval:run` plus `operator` gate and now read and append only within that principal's tenant.
- Reads and parent/lineage queries filter in SQLite by tenant. Guessing another tenant's contract ID returns 404. A startup migration adds nullable ownership fields and tenant-aware indexes; legacy unowned ledger rows stay hidden.
- Tests prove same-ID contracts may be separately created by two tenants, record digests differ, cross-tenant history and verifier access are denied, and anonymous callers cannot compile or read contracts.
- Scope is limited to the shared versioned contract ledger. Older simulation/recipe/fleet data remain outside its tenant boundary, except operator-supplied telemetry calibration now has its own tenant-scoped write/read/export path below. RS256 verification supports manually configured overlapping PEM keys or an operator-configured JWKS endpoint; service-token delegation, OIDC discovery, automated signing-key rotation, and verified human identity are not implemented.

## Implemented increment: RooflineOS telemetry calibration isolation

- Calibration import/rejection records now store the signed tenant and subject in `simulation_runs`. `telemetry:calibrate` plus `operator` is required to write; `ledger:read` plus `operator` exposes a tenant's calibration in `/runs`, `/diff`, CSV export, and `/metrics`.
- Unauthenticated ledger reads may still read shared, unowned simulation records, but tenant-owned calibration rows and legacy unowned calibration rows are excluded. Tenant reads combine shared simulation rows with only that tenant's calibration rows. Prometheus `/metrics` uses the same tenant filter.
- Startup migration adds owner/subject columns and an owner/module index. Run rows reject SQLite updates/deletes; this is database application-level protection, not protection from direct file/database replacement.
- The observability Compose profile explicitly enables a local fixture principal for its single-machine demo. This fixture is not a multi-user identity system and must not be enabled in networked deployments. Non-local/test identity profiles remain fail-closed.
- Tests cover scope/identity rejection, two-tenant list/diff/export/metrics isolation, and a migration from an older ledger schema. Other simulation and router-fleet records remain outside this boundary.

## Implemented increment: RooflineOS quantization, edge, and cluster records

- Quantization recipe compilation requires `quant:compile` plus the `operator` role; edge planning requires `edge:plan` plus `operator`; cluster planning requires `cluster:plan` plus `operator`.
- `quant_recipes`, `edge_builds`, and `cluster_plans` store the verified principal's tenant and subject. Startup migrations add the ownership fields and tenant/time indexes; these tables reject row updates and deletes.
- The E2E harness explicitly selects the single-machine local fixture profile for its interactive planner workflows. Deployed profiles continue to fail closed without signed identity configuration.
- API tests cover anonymous, wrong-scope, and wrong-role denials and verify that tenant/subject metadata is taken from signed claims for two tenants. Migration and append-only tests use an older schema fixture.
- Tenant history endpoints now expose `/api/v1/quant/recipes` (`quant:read`), `/api/v1/edge/builds` (`edge:read`), and `/api/v1/cluster/plans` (`cluster:read`) to signed operators. Each read is bounded to 100 records with stable ID cursors and filters by tenant and attributed creator; migrated rows without those claims stay hidden. These endpoints preserve the simulated classification and `claims_allowed=false`. This does not authenticate image/tensor upload handling, scope router-fleet records, establish human identity, or authorize production writes. See the [planner history tenant-read acceptance](acceptance/2026-12-04-rooflineos-planner-history-tenant-read.md).

## Implemented increment: RooflineOS serving and router-fleet operations

- Serving simulation requires `serving:simulate`; the in-process proxy benchmark requires `serving:bench`; router-fleet inspection requires `serving:fleet-read`; a denied policy request requires `serving:fleet-policy`. All require the `operator` role and verified signed tenant identity, except for the explicit local-only demo fixture.
- Serving and fleet ledger rows store tenant and subject claims. Fleet inspection also appends its bounded allowlisted result for audit. The policy endpoint continues to make no remote write and returns 503 after recording a tenant-owned denial event.
- `serving`, `live_router_bench`, `router_fleet_status`, and `router_fleet_policy_denied` are private ledger modules: tenant readers see only their own rows; anonymous views, other tenants, and legacy unowned rows do not expose them. Existing public shared simulation rows remain available.
- Tests verify route scopes, tenant ownership, ledger/list/diff filtering, rejection of unauthenticated fleet network requests, and hidden legacy rows. This does not impose per-tenant call quotas, provide a durable network egress proxy, or enable production policy writes.
