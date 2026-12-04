# Paired API JWKS verification

## Implemented scope

RooflineOS and Atlas AgentOS API principal verifiers accept one explicitly configured signing-key source: a static PEM, an operator-managed PEM set, or `PLATFORM_AUTH_JWKS_URL`. JWKS mode requires HTTPS and uses a three-second total read bound, a 64 KiB response cap, no redirects, no environment proxies, at most 32 unique key IDs, and only public RSA RS256 keys with 2048–8192-bit moduli. The in-process cache defaults to 300 seconds and accepts 30–3600 seconds. Unknown key IDs do not force a refresh while a cache is current; new keys become visible after expiry. Configuration ambiguity, endpoint failures, malformed responses, and unsupported key material fail closed.

This adds receiver-side key discovery at an operator-provided JWKS URL. It does not discover that URL from OIDC metadata, issue or exchange tokens, bind a deployment workload identity, authorize production writes, change the protected-route profile gate, or verify a live identity provider. Static PEM modes remain supported. Report attestations use separate key configuration.

For JWT subjects prefixed `service:`, the verifier also requires `PLATFORM_AUTH_SERVICE_POLICIES_JSON`. The receiver derives service roles from the exact subject mapping and intersects its configured scopes with token scopes. Token-supplied roles do not grant service authority. The mapping rejects the `reviewer` and `atlas_curator` roles for services, preventing machine principals from approving gates or promoting Atlas claims. Missing policy configuration fails closed; unmapped subjects are denied.

## Fresh paired checkout

The paired source revisions were checked out as real sibling directories, preserving Atlas source-pin assumptions:

- RooflineOS / FabricOS: `072351fbcbcc235f688a0082d2214a66b83a5e1e`
- Frontier Signal Atlas / AgentOS: `25fc7ce33b2e2ccf242ef8b2f35e1c1b14711cc0`

The test JWKS endpoint used `httpx.MockTransport`; no external identity provider was contacted. Tokens were signed with temporary test-only RSA keys. Results:

- RooflineOS `python -m pytest -q platform/backend/tests`: **86 passed**.
- RooflineOS `python scripts/verify_site.py`: **passed**, 8 files, 0 broken links, 0 CDN leaks, 0 clichés.
- Atlas `python -m pytest -q platform/backend/tests`: **175 passed**. The clean checkout used the two repositories as siblings and a GitHub-form `origin` URL for the publication-host assertion.
- Atlas `python scripts/validate_all.py`: **passed**, 90/90 trend packets, 111 signals, 23/23 collision bet memos, 103 generated HTML files, and 0 internal-link errors.
- Both checkouts remained clean after validation. Pytest reported existing AnyIO and Starlette/httpx deprecation warnings.

This proves verifier software behavior under the test configuration, not deployed issuer availability, workload token issuance/exchange, cross-service authorization, tenant propagation, or production readiness. Production writes remain disabled.
