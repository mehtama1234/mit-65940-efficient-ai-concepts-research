# RooflineOS + Frontier Signal Atlas: Closed-Loop Control Plane

## Executive direction

Build a control plane that makes system decisions traceable from research evidence to a compiled deployment policy, live serving observations, and a reviewed next experiment. It should help an operator answer four questions:

1. What evidence and physical constraints support this mission?
2. What hardware, precision, memory, and serving policy satisfy its stated limits?
3. What did the running system measure after deployment?
4. Which observation would change the policy or falsify the original explanation?

This is a decision-support and control system. It must label analytical estimates, deterministic simulations, in-process proxy measurements, and measurements from external systems separately. No result becomes an empirical claim merely because it appears in the UI or ledger. Draft research remains `claims_allowed: false` until its review gate is satisfied.

## Repository review and observed starting point

The review started from `mehtama1234/mit-65940-efficient-ai-concepts-research` at `189c608` on `main`. Its implemented surface includes the RooflineOS FastAPI backend, the installable `roofline-router`, the React/Vite Studio, a SQLite run ledger, mission compilation and bundle export, in-process proxy verification, a Frontier Signal Atlas bridge, 12 deterministic labs, source-pinned research packets, and a Playwright verifier. Phase A and B are now committed on `main` as `2207bda` and `60b66e2`; Phase C is the active workstream. Keep the current checkout and verified remote head authoritative when refreshing this record.

The checked out Atlas repository is `mehtama1234/frontier-signal-atlas` at `fdac0a2`, not the `0b42e99` revision named in the original handoff. Its current `main` contains a larger Signal Desk and decision-workbench platform than the brief describes. `scripts/validate_all.py` validates trend packets, signals, reviews, bet memos, generated labs, and the site. That validation passes on the checked out revision. Treat this checked out tree as the live baseline; do not infer that the older brief's counts or file inventory describe it.

Existing RooflineOS capabilities already cover analytical serving simulation, Prometheus parsing for a configured source, an in-process `roofline-router` benchmark, in-process policy verification, a run ledger, and an Atlas signal-to-mission link. The current missing Phase A step is a managed connector to independently running router processes and a load generator that sends OpenAI-compatible requests to an operator-selected endpoint. The current benchmark is an in-process deterministic harness and does not stand in for a remote deployment measurement.

The Atlas is a broader research and evidence workflow, not simply a catalog for efficient AI trends. Its current platform includes evidence capture, meaning review, signal watchlists, decision runs, experiments, and generated site surfaces. RooflineOS should connect to its stable, validated research artifacts without taking ownership of Atlas review decisions or weakening their provenance gates.

### Progress checkpoint — Phase C complete

The persistent goal runs through Phases A–D and is complete only when each phase meets its documented exit conditions, the full regression gate passes, and verified commits are pushed to the intended upstream branch. Phase A added remote fleet inspection/policy application and bounded OpenAI-compatible load measurement, with durable receipts and browser coverage. Phase B added source-hash-pinned telemetry calibration and measured/theoretical overlays. Phase C (`9a6ee98`) adds upload-backed Safetensors inspection with explicit origin limits, and expands Atlas synthesis across efficient-AI, test-time-compute, and physical-AI themes. The Atlas source checkout remains at `fdac0a2` and was not modified.

Phase C verification on the pushed tree: router pytest 9/9; backend pytest 31/31; all 12 deterministic labs passed; static-site verification passed with 0 broken links, 0 CDN leaks, and 0 prohibited phrases; backend mission compile and live-router verification passed; frontend typecheck/build passed; browser E2E passed on desktop and mobile in light and dark modes with no console errors, failed API requests, or horizontal overflow; Atlas validation passed with 90/90 trend packets, 111 signals, 23/23 bet memos, and 103 generated HTML files. Backend pytest reports one upstream Starlette/httpx deprecation warning.

Phase D implementation is complete locally: a version-pinned Prometheus/Grafana profile runs with Studio and router, serves the Studio's provenance-labeled calibration metrics, requires a Grafana password, binds published ports to localhost, and persists the SQLite/TSDB/Grafana state in named volumes. The live Compose smoke started all four services, imported a synthetic calibration fixture, verified both Prometheus targets and calibration labels, checked ledger hash retention, and confirmed the provisioned dashboard. Router tests pass 9/9, backend 35/35, all 12 labs pass, site and CLI gates pass, frontend build and desktop/mobile E2E pass, and Atlas validation passes. The GitHub workflow now runs the browser suite and stack smoke on pushes and pull requests; its post-push run is the final pending goal check.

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

**Status: complete** (`2207bda`). The release gate covers remote fleet inspection and explicit policy application, bounded OpenAI-compatible load measurement, per-target outcomes and SQLite receipts, plus backend and browser tests. The user-facing flow preserves the distinction between a policy accepted by a router and an observed production benefit.

**Phase A exit conditions:** a mock and a real local router can be inspected; a policy apply changes that router's observable thresholds and creates an audit record; a load test generates an OpenAI-compatible request stream and a provenance-complete receipt; failures remain visible and do not appear as successful measurements.

### Phase B — Measured telemetry and calibration

**Status: complete** (`60b66e2`). The current physics kernel is analytical; `LiveMetricsAdapter` also provides point-in-time vLLM/Prometheus fields with a simulated fallback. Neither can by itself identify effective HBM bandwidth: the importer must require aligned measurements of arithmetic intensity and achieved throughput. A normal `nvidia-smi` scrape or vLLM latency series is retained as source telemetry but is rejected as insufficient for fitting `B_eff` if those inputs are absent.

The initial calibration contract accepts raw JSONL rows and Prometheus exposition with a shared `sample_id` label. The request supplies `hardware_id`, source name/reference, and exact raw text. Each fit row must provide a unique sample ID, timezone-aware timestamp, arithmetic intensity in FLOPs/byte, achieved TFLOP/s, and a `memory_bound` or `compute_bound` regime. At least three memory-bound samples are required. The importer uses the median of `achieved_tflops / arithmetic_intensity` over those samples for `B_eff`, reports median absolute deviation, and derives `I_ridge = peak_tflops / B_eff`. It reports the sample IDs and selection rule. KV migration overhead is independently summarized only when at least three positive, timestamped `kv_migration_latency_ms` values are present. Missing fields remain unavailable; no theoretical value is substituted into the measured result.

JSONL keys are `sample_id`, `timestamp`, `arithmetic_intensity_flops_per_byte`, `achieved_tflops`, `regime`, and optionally `kv_migration_latency_ms`. Optional drift inputs are `observed_tpot_ms` paired with `compiled_slo_tpot_ms`, and `speculation_acceptance` paired with `compiled_min_speculation_acceptance` (both acceptance values are ratios from 0 to 1). Prometheus metrics use the `roofline_calibration_` prefix: `arithmetic_intensity_flops_per_byte`, `achieved_tflops`, `regime`, `kv_migration_latency_ms`, `observed_tpot_ms`, `compiled_slo_tpot_ms`, `speculation_acceptance`, and `compiled_min_speculation_acceptance`. Each series carries `sample_id` and timezone-aware `timestamp` labels; the regime series also carries `regime="memory_bound"` or `regime="compute_bound"`. A raw nvidia-smi or vLLM scrape without these aligned fields is rejected and its failed import is recorded with the submitted text hash.

The importer hashes the exact submitted text, enforces body/sample limits, stores source format, declared source identity, hardware, source SHA-256, selected sample count, fit method, drift flags, and calibration output in the SQLite ledger. The hash pins only submitted bytes; RooflineOS does not authenticate the stated origin or prove that supplied rows came from hardware. Results use `telemetry_mode: operator_supplied_telemetry` and `claims_allowed: false`. Optional measured TPOT and speculation acceptance values are compared only with explicit numeric thresholds included in that same import. A crossed threshold creates a drift flag and failed acceptance result; it does not change the active router policy. Mission Control overlays the fitted curve and ridge beside the analytical curve, labels both modes, and shows sample count and spread.

**Phase B exit conditions:** complete and incomplete JSONL/Prometheus payloads have tests; missing/invalid evidence cannot produce a fit; source hashes verify against the submitted bytes; calibrated values and drift flags survive a ledger readback; the UI distinguishes measured and theoretical curves; and an end-to-end fixture demonstrates a valid fit without claiming that the fixture is real hardware telemetry.

### Phase C — Real weight statistics and cross-domain missions

**Status: complete** (`9a6ee98`). The BitSmith synthetic profiler remains distinct from the bounded uploaded Safetensors path; upload receipts pin bytes but explicitly state that source origin is unverified. The Atlas bridge filters source-hash-pinned packets from three validated themes, preserves disproof tests and review status, and leaves unsupported mappings unresolved.

The BitSmith synthetic profiler generates seeded synthetic activation/weight matrices and measures quantization error on those matrices. Phase C adds a separate uploaded-tensor path; it must never relabel the synthetic profiler's output as a real checkpoint measurement.

The initial tensor contract accepts a size-limited `.safetensors` upload containing named activation samples shaped `[..., K]` and a weight matrix shaped `[K, N]`. It rejects pickle-based `.pt` uploads. Validate file signature, tensor names, shape, finite numeric values, per-tensor and total element limits before profiling. The receipt includes upload SHA-256, declared tensor keys, original shapes/dtypes, sample/element counts, channel axis, `telemetry_mode: uploaded_safetensors_tensors`, and `claims_allowed: false`. Produce per-channel activation and weight kurtosis/outlier summaries plus named SmoothQuant, AWQ, and SVD residual-scale candidates. Label the SVD path as a bounded randomized low-rank calibration estimate, disclose rank/seed, and do not imply task accuracy or deployability without an evaluation gate.

Extend the Atlas bridge to the verified efficient-AI, test-time-compute/self-improvement, and physical-AI/control/world-model theme IDs. Keep only validated packets with non-empty source SHA-256, theme ID, six-limit endpoint, and disproof test; retain their original repo/path/hash, theme, review status, and evidence fields. Cross-domain mission requests must select at least two signals from distinct themes. Return one mission-compiler candidate for each explicitly mapped, supported preset, with exact compiled hardware, memory, and cost budgets, plus all source links. Unknown mappings are surfaced as unresolved; do not silently send them to a generic preset. A candidate is still a physics-kernel simulation, not a field deployment claim.

**Phase C exit conditions:** a synthetic `.safetensors` fixture tests file parsing and stats; malformed, oversized, non-finite, key-missing, and shape-mismatched uploads fail safely; the source hash and tensor metadata appear in a ledger receipt; per-channel scale fields and method/rank/seed metadata are tested; source packets from at least two themes retain their hashes/limits/disproof tests; cross-theme requests produce compiled candidate budgets and reject one-theme/unknown-signal requests; and browser tests distinguish uploaded tensors from synthetic profiles.

### Phase D — Production operation and continuous evaluation

**Status: complete.** Implementation, local acceptance, and post-push GitHub verification passed. The Atlas checkout and resolver are pinned in CI so backend and browser tests consume the same verified sibling source as local work.

The versioned observability profile is in `platform/monitoring/`. It starts the Studio, router, Prometheus, and Grafana together. The dashboard and datasource are provisioned from checked-in files; Prometheus retains data for at most 15 days or 2 GB. Calibration imports are exported from the SQLite ledger with stable hardware/provenance labels. Their exact hashes remain in the ledger to avoid a new Prometheus series for every import. The real-stack smoke test verifies the services, both scrape targets, an imported calibration metric, its provenance labels, the ledger hash, and Grafana dashboard provisioning.

CI includes desktop/mobile Playwright E2E and the real observability stack smoke on every push and pull request. Control and observability ports bind to localhost by default. Grafana requires an explicit administrator password, anonymous access and sign-up are disabled, and no test uses real telemetry or credentials. Compose persists the SQLite file in a dedicated volume and does not mount over the installed backend package. BuildKit accepts an optional temporary trusted CA bundle for package installation in TLS-inspected build environments while preserving certificate verification. Remote fleet-control deployment still requires a separately designed authentication, authorization, and network policy; local-only defaults are the accepted boundary for this phase.

Final verification was recorded on `7d79ac28c8fe27c98b52d3cee2c6e05bdfe83855`: RooflineOS & Signal-Desk CI run `47202230836` and RooflineOS Platform CI run `47202230844` both passed. Both used the pinned Atlas checkout `fdac0a2d862a4cd312fbe956ad584385e9d31018`. The broader repository research workflow's test job passed; its separate Pages deployment job returned HTTP 404 because GitHub Pages is not enabled for the repository. This hosting setting does not affect the RooflineOS Phase D acceptance gates or the static-site verification gate.

**Phase D exit conditions:** the observability compose profile starts all four services; the provisioned dashboard shows router and calibration metrics with documented scrape/retention settings; CI executes desktop/mobile E2E and stack smoke on pull requests and pushes; tests cover invalid calibration exclusion and credential-free target handling; deployment boundaries and local rollback steps are documented; and dashboards never present operator-supplied or simulated data as authenticated production measurements.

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

At minimum, before a release: router and backend pytest; all 12 labs; static-site verification; backend compile and in-process live verification; frontend typecheck/build with local-only assets; backend Playwright E2E at desktop and mobile; Frontier Signal Atlas `scripts/validate_all.py`; Phase A mocked-router, policy-apply, load-test, provenance, and failure-path checks; and the Phase D Compose smoke with Prometheus/Grafana provisioning. Record exact commit IDs and outputs. Push only reviewed, clean changes to the intended branch, and report any permission or CI blocker without claiming release completion.

## Immediate implementation sequence

1. Run the complete router/backend/labs/site/CLI/frontend/browser/Atlas gates and the Compose/Grafana smoke against the Phase D implementation.
2. Review permissions, port bindings, persistent database volume, TLS verification, metric labels, dashboard copy, and generated-file churn.
3. Confirm the intended upstream branch is a clean fast-forward target, then commit and push Phase D and its CI integration fixes.
4. Verify the pushed commits and their GitHub CI runs; record final commit IDs and results for Phases A–D.
5. Complete the persistent goal after the pushed Phase D acceptance gates pass.
