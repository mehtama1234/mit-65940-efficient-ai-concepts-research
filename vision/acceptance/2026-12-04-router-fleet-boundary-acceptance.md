# Closed-Loop Platform Acceptance Update — Router-Fleet Boundary

This snapshot extends the [bounded Prometheus acceptance update](2026-12-04-bounded-prometheus-acceptance.md). It records exact revisions and verification evidence for an adapter-specific network-boundary change. It is not a production-readiness claim or completion of the platform north star.

## Exact source revisions

| Repository | Revision | Ref at verification |
|---|---|---|
| RooflineOS / MIT 6.5940 | `b89d1a4ab94386e56577baa46f25e3f502643a62` | `main` |
| Frontier Signal Atlas / AgentOS | `455612b48694976ecf854224eb6b8aab97b50763` | `codex/agentos-fail-fast-plan-verifiers`, open draft PR [#6](https://github.com/mehtama1234/frontier-signal-atlas/pull/6) |

Both exact revisions were checked out into independent clean directories under `/tmp/router-fleet-acceptance`.

## Verification

- RooflineOS backend suite in the working checkout: **47 passed**.
- RooflineOS backend suite from the fresh clone: **47 passed**.
- RooflineOS cross-repository E2E from the fresh clone: **passed**, using the source packet SHA-256 `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`, five plan candidates, and five AgentOS verifiers. Final result: `DecisionReceipt=hold`, `claims_allowed=false`, `execution_authorized=false`.
- RooflineOS observability Compose configuration: **passed**. Site verification: **passed**, with zero broken links, CDN leaks, and clichés.
- RooflineOS Platform CI run [47240260304](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47240260304): **success** on exact revision `b89d1a4`.
- Atlas backend suite: **75 passed**; Atlas data and generated-site validation passed.
- Atlas Studio CI run [47238012450](https://github.com/mehtama1234/frontier-signal-atlas/actions/runs/47238012450): both `studio` and `e2e-playwright` jobs **passed** on exact revision `455612b`.

## Boundary implemented

Router-fleet status inspection now accepts only origins in `ROOFLINE_ROUTER_FLEET_ALLOWED_ORIGINS`; by default, the allowlist contains localhost and loopback router origins on port 8080. The observability Compose profile sets the internal `roofline-router:8080` origin. Status requests do not follow redirects. A disallowed origin is rejected before any outbound request. Remote policy application remains disabled and produces a denied audit record.

This restriction applies to router-fleet inspection only. The metrics adapter has its own allowlist. Neither adapter-level policy provides global egress filtering, authentication, tenant isolation, or production authorization. Router fleet origins beyond the local defaults must be explicitly configured by the operator.

## Remaining end-to-end gaps

This slice does not execute a target deployment, evaluate user task quality, establish real serving SLOs, authenticate reviewers, authorize production writes, or promote Atlas claims. The Atlas change remains in draft PR #6 pending human review. Shared enforceable cross-repository resource budgets, task-quality evaluation, target-backed measurements, durable approval identity, recovery/restore, and production-grade tenant and network isolation remain open roadmap work.
