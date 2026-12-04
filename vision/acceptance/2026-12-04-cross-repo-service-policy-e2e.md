# Cross-repository service policy E2E — 2026-12-04

This acceptance record verifies that the paired plan-review workflow configures receiver-side authorization for its service principals and enforces the token-scope intersection. The test uses temporary local signing keys and a synthetic target; it does not establish a deployed workload identity provider or production authorization.

## Exact revisions and fresh checkouts

| Repository | Revision | Branch |
|---|---|---|
| RooflineOS / MIT 6.5940 | `e857e388f87ba8f08429e828250fd87bc876060e` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas / AtlasOS + AgentOS | `9560cc8930adb22a999ac07d6162fea159d7dac7` | `codex/agentos-fail-fast-plan-verifiers` |

Both repositories were shallow-cloned into a clean sibling checkout. The exact run command was:

```sh
FRONTIER_SIGNAL_ATLAS_ROOT=/workspace/fresh-service-policy-e2e/frontier-signal-atlas \
  python3 platform/e2e/verify_cross_repo_plan_review.py
```

## Service authorization exercised

Atlas AgentOS received an exact service policy for `service:rooflineos-e2e` and `service:other-tenant`, assigning only the `agent_service` role and `agent:run` / `agent:read` scopes. The fixture's read-only token carried `agent:read`; AgentOS rejected its run-launch attempt with HTTP 403 after intersecting token scopes with the receiver policy. A second signed service principal from another tenant could not read the first run and received HTTP 404. The run/read policies do not include reviewer authority.

## Result

- Atlas returned pinned source evidence with SHA-256 `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`.
- RooflineOS compiled five simulated candidates without selecting one.
- A local synthetic OpenAI-compatible target evaluated ten cases; the report score was `0.9` and was checked against the mission suite. This is synthetic task-evaluator evidence, not model or hardware performance.
- Atlas AgentOS completed seven verifiers and replayed them successfully.
- The final `DecisionReceipt` was `hold`; `claims_allowed=false` and `execution_authorized=false`.

The RooflineOS backend suite passed **86 tests** and the Atlas backend suite passed **175 tests** on the corresponding source revisions. The cross-repository E2E passed from the clean paired checkout.

## Limits

The temporary test token issuer is local to the E2E. The run does not connect to OIDC discovery, a deployed JWKS provider, or a workload-token exchange service. The target is synthetic; model, evaluator, and hardware identity are not independently established; no TTFT, TPOT, goodput, energy, cost, canary, production write, or human approval was measured. The receipt therefore remains held.

**Source-root correction:** this first E2E passed the receiver-policy checks, but its Atlas subprocess received `REPOS_ROOT=/workspace`, which let source lookup resolve `final-jwks-accept-atlas/mml/...` instead of the selected clean pair. Do not use this run as evidence that the source bytes came from the recorded checkout. The harness now derives the paired root and asserts the returned source path. The corrected [receipt-to-Atlas feedback acceptance](2026-12-04-atlas-feedback-handoff.md) records the isolated rerun and next transition.
