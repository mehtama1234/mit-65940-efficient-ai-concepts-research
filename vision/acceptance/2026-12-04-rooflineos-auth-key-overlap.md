# RooflineOS signing-key overlap acceptance — 2026-12-04

## Outcome

RooflineOS signed identity verification now supports operator-configured overlapping RS256 verification keys through `PLATFORM_AUTH_PUBLIC_KEYS_JSON`, a JSON object mapping `kid` values to PEM public keys. With this mode configured, tokens must carry a recognized `kid`; tokens signed by either currently active key verify during an overlap window, and a missing or retired key ID fails with HTTP 401. The existing `PLATFORM_AUTH_PUBLIC_KEY_PEM` mode remains available for compatibility, but does not support `kid` selection or rotation overlap.

This enables an operator-managed overlap period; it does not fetch JWKS, discover keys remotely, automate key rollover, or establish the safety of the operator's key-management process. The service continues to accept only RS256 tokens and preserves its configured issuer, audience, scope, role, expiry, subject, and tenant checks. This change applies to RooflineOS uses of `require_principal`; Atlas AgentOS has a separate identity implementation.

## Verification

- Focused identity and mission compiler tests: 14 passed.
- Full RooflineOS backend suite: 57 passed.
- `scripts/verify_site.py`: passed (8 files, no broken links, CDN leaks, or clichés).
- Cross-repository journey: passed with 5 simulated candidates, 10 synthetic task cases, 7 AgentOS verifiers, a hold receipt, `claims_allowed=false`, and `execution_authorized=false`.

## Limits

Tokens identify signed subjects and tenants; they do not establish verified natural-person identity. Key overlap is configured manually in each RooflineOS process and has no JWKS refresh, key-use audit, automated retirement, or service-token delegation. Atlas's separate verifier does not gain this key-set behavior in this slice. Production writes and target execution remain disabled by the existing profile gates.

## Reproducible revisions

- RooflineOS implementation commit: `62c987284b70d23a096470fde0ffbc1f69f08bf8`.
- Paired AtlasOS commit: `e2a766fcab4712edc3b289b1002272143e437ee3`.
- Both were checked from detached fresh Git worktrees under `/tmp/key-rotation-pair/`.
- Fresh RooflineOS backend suite: 57 passed; `scripts/verify_site.py` passed.
- Fresh cross-repository journey passed with five simulated plan candidates, ten synthetic task cases, seven AgentOS verifiers, and a hold receipt. `claims_allowed=false`; `execution_authorized=false`.
- The journey source pin was `frontier-signal-atlas/mml/ai-native-software-factories-and-vericoding.json`, SHA256 `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`.
