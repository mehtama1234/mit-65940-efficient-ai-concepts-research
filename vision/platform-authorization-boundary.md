# Closed-Loop Platform Authorization Boundary

## Purpose

This document defines the identity and authorization seam for AtlasOS, FabricOS/RooflineOS, and AgentOS. It is an architecture and acceptance target; the current applications do not yet satisfy it.

The current RooflineOS task-evaluation write gate uses a configured bearer secret and principal label. It prevents anonymous execution/import and rejects short credentials, but it does not identify an individual, establish roles, partition tenants, authenticate the target model, or secure the rest of either application. Do not use this gate as evidence of production authentication.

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
| Apply serving policy or perform external evaluation | `serving:policy-write`, `task-eval:run` | Authenticated operator/service identity, explicit target policy, persisted budget and audit record. |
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
5. **Service-to-service identity:** fresh-checkout E2E verifies issuer/audience/scope at every cross-repo hop with separate machine credentials or explicit delegation.
6. **Deployment profile:** production startup fails closed without identity configuration; local fixtures are not reachable or enabled in the deployed profile.

Only after these gates pass may the platform describe user identity, role authorization, or tenant isolation as supported. Production writes and raw-output retention remain disabled until then.
