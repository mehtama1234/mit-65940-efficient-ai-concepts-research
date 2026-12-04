# Target response attestation v3

V3 extends challenge-bound per-case response attestations for adaptive model routing. The target key signs a `router_id`, route-plan SHA-256, selected candidate ID, and the selected candidate's model, artifact, runtime, and manifest digests. An evaluation may use more than one candidate while keeping one route plan.

Atlas accepts each candidate only when its operator-managed trust entry contains the exact tuple of `selected_candidate_id`, `route_plan_sha256`, `model_id`, `model_artifact_sha256`, `runtime_build_sha256`, and `model_manifest_sha256`. The report's `model_id` identifies the router and must be in the target key's allowed model IDs. Each claim's `model_id` identifies its selected model and must also be allowed. Every case must be signed, and route-plan hashes must match throughout the run.

The trust entry also lists `allowed_tenant_ids`. Atlas binds verification to the authenticated tenant that owns the DepartmentRun; the tenant cannot be selected by the imported report. A valid signature and manifest allowlist for one tenant cannot authorize the same target evidence in another tenant.

The signature records what the trusted endpoint key asserts it selected. It does not independently execute the route policy, prove active device weights, attest hardware, or provide task-quality evidence. The route-plan artifact must remain separately hash-pinned and reviewable. Keep model identity and hardware claims false and task-quality evidence operator-supplied absent independent proof. V1 and v2 retain their existing single-model behavior.
