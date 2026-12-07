# Atlas EvidenceBundle browser-session contract acceptance — 2026-12-04

This acceptance adds a narrow browser credential path for the read-only Atlas EvidenceBundle export. Atlas accepts a dedicated upstream-set cookie for this endpoint. It does not reuse the curator feedback-review cookie, whose path stays restricted to the review surface.

## Tested repository revisions

| Repository | Revision | Branch |
|---|---|---|
| RooflineOS / MIT 6.5940 | `62c04ec8e993920b20f61396ead6f02873c74024` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas / AtlasOS + AgentOS | `210843333e69f6a2cc40075294ede8582c640043` | `codex/agentos-fail-fast-plan-verifiers` |

All tests used detached clean worktrees under an isolated sibling root.

## Browser credential contract

The evidence endpoint accepts either the existing signed bearer-token path or a separate `atlas_evidence_session` cookie. A cookie-authenticated request must verify as an `atlas_curator` principal with a non-empty tenant claim and the `atlas:evidence:read` scope. A bearer header takes precedence if present. The route does not issue, refresh, or set cookies.

The upstream gateway must set `atlas_evidence_session` with `Secure`, `HttpOnly`, `SameSite=Strict`, and `Path=/api/v1/atlas/contracts/evidence-bundles`. The existing `atlas_curator_session` remains restricted to `/api/v1/platform/feedback`. This read-only GET does not require CSRF protection. The AgentOS browser API helper already sends same-origin credentials.

Tests verify the separate cookie succeeds with the required curator scope, the old feedback cookie name is not accepted on the evidence route, and missing scope or an operator role in the curator-only cookie receives 403. Existing route tests verify anonymous denial, missing bearer scope, empty tenant, and production denial when identity verification is unconfigured.

## Reproducible checks

- Atlas backend suite: **183 passed**.
- Atlas frontend production build passed.
- Five-surface Studio browser E2E passed with zero console, page, or HTTP errors. Its interactive flow uses the explicit local fixture; it does not exercise the production cookie in a real browser.
- Clean-pair RooflineOS → Atlas E2E used the scoped signed service token, loaded source-pinned evidence from the selected Atlas checkout, compiled five simulated candidates, and passed seven AgentOS verifiers with replay.
- The synthetic ten-case task suite scored `0.9`; the final DecisionReceipt remained `hold`, with claims and execution authorization disabled.

## Limits

No identity provider, gateway issuer, or production cookie was configured. The cookie path is an integration contract tested with a local signed JWT, not proof of deployed human identity or session lifecycle. The evidence corpus remains public and shared. The E2E target is synthetic and establishes no real model quality, SLO, hardware identity, or production readiness.
