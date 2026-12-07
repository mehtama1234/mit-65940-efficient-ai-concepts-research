# Target response attestation v1

This contract describes the signed JWT claims returned by a target endpoint for each bounded evaluation request. The JWT header must use `alg=RS256` and an operator-configured `kid`. The target endpoint signs one response claim set binding a fresh challenge, immutable ExperimentRun reference, case, canonical request digest, completion digest, target origin, and model label.

The JSON Schema defines the claim shape and explicit protocol version. Implementations must also verify the signature, issuer and audience, challenge/run/case/hash equality, key policy, and time window. A valid token proves possession of the configured endpoint key for the signed claims. It does not prove active model weights, hardware, evaluator identity, human identity, or task quality.

Atlas target trust entries require Unix-second `not_before` and `not_after` bounds. A key can be staged alongside its successor to support overlap; each signed token's `iat` and `exp` must fit entirely within that key's configured interval. Intervals are limited to one year. To revoke a compromised key immediately, remove its `kid` from the trusted map. This policy is operator-managed; it does not fetch keys or rotate them automatically.

`fixtures/valid-claims.json` is a schema fixture only; its dates and digests are synthetic. `fixtures/invalid-unsupported-version.json` must be rejected. Implementations in both repositories carry byte-identical copies, checked by the paired RooflineOS-to-Atlas CI journey.
