# Target response attestation v2

V2 adds challenge-bound statements for `model_artifact_sha256`, `runtime_build_sha256`, and `model_manifest_sha256` to each v1 response claim. The model manifest is canonical JSON that pins the model ID, artifact digest, quantization/format, runtime/build digest, and declared load parameters. Its canonical SHA-256 is repeated in each signed response.

AgentOS accepts v2 manifest digests only when the signed `kid` has a matching `model_manifest_allowlist` entry in operator-managed trust configuration. The allowlist entry binds `model_id`, `model_artifact_sha256`, `runtime_build_sha256`, and `model_manifest_sha256`. This verifies that the configured endpoint key signed the expected manifest claim for the challenge-bound responses.

This remains a signed runtime statement, not proof that those tensors were active in device memory. It does not provide hardware attestation, evaluator build identity, human identity, or task-quality evidence. Keep `model_identity_verified=false`, `hardware_attested=false`, task-quality evidence `operator_supplied`, and claims disabled unless separate evidence verifies those claims. V1 verification remains supported and makes no model-manifest claim.

The JSON Schema is the v2 claims shape. Implementations must additionally verify the RS256 signature, issuer/audience, target key window, challenge/run/case/request/completion bindings, target policy, and manifest allowlist. The example fixtures are synthetic. Both repositories carry byte-identical v2 files, checked by the paired integration journey.
