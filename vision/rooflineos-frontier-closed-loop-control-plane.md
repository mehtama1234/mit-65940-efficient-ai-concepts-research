# RooflineOS + Frontier Signal Atlas: Closed-Loop Control Plane

## Executive direction

Build a control plane that makes system decisions traceable from research evidence to a compiled deployment policy, live serving observations, and a reviewed next experiment. It should help an operator answer four questions:

1. What evidence and physical constraints support this mission?
2. What hardware, precision, memory, and serving policy satisfy its stated limits?
3. What did the running system measure after deployment?
4. Which observation would change the policy or falsify the original explanation?

This is a decision-support and control system. It must label analytical estimates, deterministic simulations, in-process proxy measurements, and measurements from external systems separately. No result becomes an empirical claim merely because it appears in the UI or ledger. Draft research remains `claims_allowed: false` until its review gate is satisfied.

## Repository review and observed starting point

The checked out research repository is `mehtama1234/mit-65940-efficient-ai-concepts-research` at `189c608` on `main`. Its implemented surface includes the RooflineOS FastAPI backend, the installable `roofline-router`, the React/Vite Studio, a SQLite run ledger, mission compilation and bundle export, in-process proxy verification, a Frontier Signal Atlas bridge, 12 deterministic labs, source-pinned research packets, and a Playwright verifier. The current baseline gates pass at this revision; see the task run record for exact commands and results.

The checked out Atlas repository is `mehtama1234/frontier-signal-atlas` at `fdac0a2`, not the `0b42e99` revision named in the original handoff. Its current `main` contains a larger Signal Desk and decision-workbench platform than the brief describes. `scripts/validate_all.py` validates trend packets, signals, reviews, bet memos, generated labs, and the site. That validation passes on the checked out revision. Treat this checked out tree as the live baseline; do not infer that the older brief's counts or file inventory describe it.

Existing RooflineOS capabilities already cover analytical serving simulation, Prometheus parsing for a configured source, an in-process `roofline-router` benchmark, in-process policy verification, a run ledger, and an Atlas signal-to-mission link. The current missing Phase A step is a managed connector to independently running router processes and a load generator that sends OpenAI-compatible requests to an operator-selected endpoint. The current benchmark is an in-process deterministic harness and does not stand in for a remote deployment measurement.

The Atlas is a broader research and evidence workflow, not simply a catalog for efficient AI trends. Its current platform includes evidence capture, meaning review, signal watchlists, decision runs, experiments, and generated site surfaces. RooflineOS should connect to its stable, validated research artifacts without taking ownership of Atlas review decisions or weakening their provenance gates.

## Product boundary and principles

- **Research plane:** Atlas and the course repository retain source paths, hashes, inspection scopes, 3-lens analysis, disproof tests, and human Meaning Review. Ingestion is read-only and preserves source identity.
- **Compilation plane:** RooflineOS turns declared workload/SLO, hardware, model, and evidence inputs into a reproducible candidate mission and deployment bundle. Every output records assumptions, software/policy versions, telemetry mode, and kill criteria.
- **Control plane:** Operators inspect one or more router instances, compare live state to the compiled policy, and explicitly apply a policy. Every attempt, result, and failure is auditable. A successful HTTP response means the router accepted a policy; it does not establish a production benefit.
- **Measurement plane:** Load tests and imported telemetry retain raw input references, timestamps, endpoint identity, workload profile, request/error counts, and metric definitions. Derived TTFT, TPOT, and goodput are reported only when the response stream supports those measurements.
- **Learning plane:** Drift and disproof conditions create reviewable candidate updates. They never silently rewrite a reviewed research packet or autonomously deploy a changed policy.
- **Safety and evidence:** Keep `claims_allowed: false` on generated and telemetry API results; label `simulated_physics_kernel`, `live_router_in_process_proxy`, `live_router_http`, and `sqlite_audit_ledger` distinctly. Preserve the six fundamental limits and a concrete disproof test for each research explanation. No external CDN assets or prohibited marketing language.

## End-to-end data path

```text
Atlas/course evidence ──read + provenance──> Mission compiler
         ▲                                      │
         │                                      ├── versioned deployment bundle
         │                                      ▼
Reviewed research candidate <── operator review <── Fleet connector
         ▲                                      │       ├── status + metrics polling
         │                                      │       └── explicit policy apply
         └── calibration/disproof receipt <── SQLite audit ledger
                                                ▲
OpenAI-compatible load trace ── measured receipt┘
```

The loop is intentionally human-governed at policy rollout and research acceptance. A measured receipt can support a new hypothesis; it cannot promote that hypothesis without source inspection and review.

## Phased execution plan

### Phase A — Live fleet operations and workload measurement

1. Add a backend fleet API that polls `/admin/status` and `/metrics` for a named list of router URLs, returning per-target success/error states and explicit `live_router_http` provenance.
2. Add an explicit policy-apply action for `(b_on, b_off, prefix_chars)` with schema validation, per-target result capture, timeout handling, and a SQLite ledger entry for every attempt, including failed attempts.
3. Add a Fleet panel in ElasticServe for adding/removing targets, refreshing status, reviewing the exact policy diff, and confirming one apply action. MissionControl can hand the compiled thresholds into that panel; compilation must not itself deploy.
4. Add `roofline-cli loadtest --target ... --concurrency-curve diurnal` with a bounded, replayable multi-turn prefix trace, explicit request and concurrency limits, SSE-compatible response parsing, and a JSON receipt. Calculate TTFT from first response byte/event, TPOT from generated token timing when available, and goodput only under a declared SLO. Mark missing metrics unavailable rather than estimate them.
5. Persist load-test receipts in the audit ledger with telemetry mode, trace hash, endpoint, policy snapshot when available, start/end times, status/error counts, and metric definitions. Keep raw traces optional and redact credentials.
6. Add deterministic mock-router integration tests and Playwright flows for status, failed targets, policy confirmation, receipt display, and ledger history. Run every existing regression gate.

**Phase A exit conditions:** a mock and a real local router can be inspected; a policy apply changes that router's observable thresholds and creates an audit record; a load test generates an OpenAI-compatible request stream and a provenance-complete receipt; failures remain visible and do not appear as successful measurements.

### Phase B — Measured telemetry and calibration

The current physics kernel is analytical; `LiveMetricsAdapter` also provides point-in-time vLLM/Prometheus fields with a simulated fallback. Neither can by itself identify effective HBM bandwidth: the importer must require aligned measurements of arithmetic intensity and achieved throughput. A normal `nvidia-smi` scrape or vLLM latency series is retained as source telemetry but is rejected as insufficient for fitting `B_eff` if those inputs are absent.

The initial calibration contract accepts raw JSONL rows and Prometheus exposition with a shared `sample_id` label. The request supplies `hardware_id`, source name/reference, and exact raw text. Each fit row must provide a unique sample ID, timezone-aware timestamp, arithmetic intensity in FLOPs/byte, achieved TFLOP/s, and a `memory_bound` or `compute_bound` regime. At least three memory-bound samples are required. The importer uses the median of `achieved_tflops / arithmetic_intensity` over those samples for `B_eff`, reports median absolute deviation, and derives `I_ridge = peak_tflops / B_eff`. It reports the sample IDs and selection rule. KV migration overhead is independently summarized only when at least three positive, timestamped `kv_migration_latency_ms` values are present. Missing fields remain unavailable; no theoretical value is substituted into the measured result.

JSONL keys are `sample_id`, `timestamp`, `arithmetic_intensity_flops_per_byte`, `achieved_tflops`, `regime`, and optionally `kv_migration_latency_ms`. Optional drift inputs are `observed_tpot_ms` paired with `compiled_slo_tpot_ms`, and `speculation_acceptance` paired with `compiled_min_speculation_acceptance` (both acceptance values are ratios from 0 to 1). Prometheus metrics use the `roofline_calibration_` prefix: `arithmetic_intensity_flops_per_byte`, `achieved_tflops`, `regime`, `kv_migration_latency_ms`, `observed_tpot_ms`, `compiled_slo_tpot_ms`, `speculation_acceptance`, and `compiled_min_speculation_acceptance`. Each series carries `sample_id` and timezone-aware `timestamp` labels; the regime series also carries `regime="memory_bound"` or `regime="compute_bound"`. A raw nvidia-smi or vLLM scrape without these aligned fields is rejected and its failed import is recorded with the submitted text hash.

The importer hashes the exact submitted text, enforces body/sample limits, stores source format, declared source identity, hardware, source SHA-256, selected sample count, fit method, drift flags, and calibration output in the SQLite ledger. The hash pins only submitted bytes; RooflineOS does not authenticate the stated origin or prove that supplied rows came from hardware. Results use `telemetry_mode: operator_supplied_telemetry` and `claims_allowed: false`. Optional measured TPOT and speculation acceptance values are compared only with explicit numeric thresholds included in that same import. A crossed threshold creates a drift flag and failed acceptance result; it does not change the active router policy. Mission Control overlays the fitted curve and ridge beside the analytical curve, labels both modes, and shows sample count and spread.

**Phase B exit conditions:** complete and incomplete JSONL/Prometheus payloads have tests; missing/invalid evidence cannot produce a fit; source hashes verify against the submitted bytes; calibrated values and drift flags survive a ledger readback; the UI distinguishes measured and theoretical curves; and an end-to-end fixture demonstrates a valid fit without claiming that the fixture is real hardware telemetry.

### Phase C — Real weight statistics and cross-domain missions

Accept explicit local paths or uploaded, size-limited Safetensors metadata and sampled tensors. Compute named statistics with tensor shape, sampling method, and source hash recorded. Extend the Atlas bridge to multiple validated themes, while retaining each source packet's provenance, review status, limits, and disproof condition. Compile cross-domain missions only when their constraints can be represented and tested; label unresolved mappings.

### Phase D — Production operation and continuous evaluation

Provision a Prometheus/Grafana profile with versioned dashboards and explicit retention defaults. Add CI browser coverage for the Atlas bridge and operational flows, secret-free test fixtures, and build-time CDN checks. Define deployment rollback, authentication, authorization, and network boundaries before exposing fleet control beyond a trusted local operator environment.

## System contracts and operational constraints

- A router fleet target is operator-supplied, named, and normalized. Do not store authorization headers, URL userinfo, or secrets in ledger records.
- Poll and push results are per-target. A partial fleet response is not a fleet-wide success.
- Policy thresholds must satisfy `0 <= b_on < b_off` and field bounds enforced by router config. `prefix_chars` is bounded and validated.
- The load generator defaults to a safe request count, supports an explicit max concurrency, and reports actual completion/error counts. It must not imply that synthetic traces represent a production distribution.
- HTTP load measurements are endpoint-specific. Do not label proxy-side wall-clock duration as GPU decode time. TPOT requires token/event timing; otherwise it is unavailable.
- Ledger entries include operation name, target identity without secrets, request/policy digest, response status, telemetry mode, and failure reason. Record attempts as well as success.
- External network calls need finite connect/read timeouts and redirect policy. The deployment must define who may reach the backend and which endpoints the backend may contact before remote control is enabled.
- Research updates follow each repo's `AGENTS.md`: pinned source and SHA-256, honest inspection scope, complete why-ladder, six-limit endpoint, explicit disproof test, and human review gate.

## Verification and release gate

At minimum, before a release: router and backend pytest; all 12 labs; static-site verification; backend compile and in-process live verification; frontend typecheck/build with local-only assets; backend Playwright E2E at desktop and mobile; Frontier Signal Atlas `scripts/validate_all.py`; and new Phase A mocked-router, policy-apply, load-test, provenance, and failure-path checks. Record exact commit IDs and outputs. Push only reviewed, clean changes to the intended branch, and report any permission or CI blocker without claiming release completion.

## Immediate implementation sequence

1. Record the verified baseline and current repository commit divergence.
2. Implement the fleet API/service and per-attempt ledger records.
3. Implement and verify bounded OpenAI-compatible load generation and receipts.
4. Expose fleet controls and compiled-policy handoff in ElasticServe/MissionControl.
5. Add integration and Playwright coverage; run the complete regression gate.
6. Review diffs for provenance, security boundaries, generated-file churn, and prohibited copy; commit and push only if the remote branch remains a clean fast-forward target.
