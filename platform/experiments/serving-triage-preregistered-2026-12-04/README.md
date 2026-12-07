# Preregistered CPU serving diagnostic — 2026-12-04

## Outcome

This measured a local llama-cpp-python endpoint against the frozen 10-case developer-operations triage suite, with one full-suite warmup and five scored sequential repetitions per candidate.

| Candidate | Quality by trial | Pooled p95 request latency | Process high-water RSS | Preregistered gate |
|---|---|---:|---:|---|
| Qwen2.5-0.5B-Instruct-Q4_0 | 0.60, 0.60, 0.60, 0.60, 0.60 | 444.142 ms | 811,280 KiB | Fail: below the 0.80 quality floor |
| Qwen2.5-1.5B-Instruct-Q4_0 | 0.80, 0.80, 0.80, 0.80, 0.80 | 795.676 ms | 1,993,256 KiB | Pass for this narrow diagnostic only |

The p95 is over 50 sequential per-request wall-clock durations per candidate. Both candidates met the preregistered 1,500 ms diagnostic ceiling. The 0.5B model consistently missed task routing for `test` and `investigate`, evidence-class preservation, and secret-redaction instructions. The 1.5B model consistently missed `investigate` and `code` classification, and passed exactly at the quality threshold.

The CPU process-time deltas during scored trials were 42.83 s for 0.5B and 79.72 s for 1.5B. Linux process high-water RSS includes model loading, warmup, and scored requests. `lscpu` reported five exposed CPUs and an AMD EPYC 9V74 80-Core Processor label in this virtualized environment. The harness did not measure energy or device-level telemetry.

## Reproduction and provenance

- Frozen protocol: [`PREREGISTRATION.md`](PREREGISTRATION.md), SHA-256 `6e3b3b6ff86a87f267c3b7ef1607d2fef588ecbda1618b7dca66751e4c5395c0`.
- Canonical task-suite SHA-256: `c56eb71fc94bcd94a1b5243e39db9ecd3929f3295a6bc8ff4eea23a6b030245d`.
- Result manifest: [`results/manifest.json`](results/manifest.json), SHA-256 `5b8e6491faad6219954199a2e579fa4a04aba517f1d6986485db6b329ceff78f`.
- The manifest pins RooflineOS evaluator revision `2d9e5da6c1216ba937aa8c119ed76599a669cb90`, the evaluator source SHA-256 `0f511e3332d8e84b3ac3902a925b0a31eca86a6f6c9a39aae3f71e529ff75208`, runner, endpoint adapter, model artifacts, runtime wheel, candidate order seed, each immutable run reference, and each warmup/scored report hash. Evidence validator SHA-256: `be52b349b73c523143a0c305ad530bf33e9132a919bb2ebb497ada658531b509`.
- Reports contain case outcomes, request/output digests, and timing without saving prompt completions. Warmup reports and all ten scored reports are in `results/`.
- The cached artifacts were verified against the preregistered model and runtime wheel SHA-256 values before launch. The runner checked that loopback port 8080 was free, launched the expected local adapter process, and shut it down after each model.

## Evidence boundary

This establishes one bounded observation for each named artifact/runtime/workload tuple. It is not a regime-aware router comparison, production workload, independent human review, or family acceptance. Latency is sequential client round-trip time, not TTFT/TPOT or sustained-load goodput. The local endpoint does not sign responses; model identity, target identity, and hardware identity remain unverified. Task quality remains `operator_supplied`, `claims_allowed=false`, and no Atlas decision or production action was created. See the [serving family gate](../../../vision/acceptance/platform-family-acceptance-matrix.md).

The evidence validator can be rerun with `python3 verify_evidence.py --model-root /workspace/scratch/llama-runtime`; it recomputes suite identity, per-report hashes and scores, pooled p95 values, gate decisions, and cached artifact hashes.

## Cross-repository held-receipt import

One scored 1.5B trial is now exercised end to end from a clean pair of checkouts through RooflineOS report import and Atlas AgentOS review:

```sh
FRONTIER_SIGNAL_ATLAS_ROOT=/path/to/fresh-pair/frontier-signal-atlas \
  python3 platform/e2e/verify_cross_repo_plan_review.py \
  --operator-report platform/experiments/serving-triage-preregistered-2026-12-04/results/qwen25-15b-q4_0/trial-01.json \
  --operator-suite platform/experiments/serving-triage-preregistered-2026-12-04/task-suite.json
```

- Imported case report SHA-256: `a0fc53d7534df93ad866c56c5aa8bb4987529139249a6dcfdcea1a2286f22f73`.
- Fresh tested revisions: RooflineOS `aead541f3f4e36579d8df50323994323d75f7b91`; Atlas AgentOS `f08cecfd265ef28b5b992b60ec950e636a21cdfe`.
- RooflineOS records the report as `operator_import`, signs the exact stored report, and leaves `report_origin_verified=false` at intake. Atlas verifies that Roofline signed the unchanged import and preserves `report_origin=operator_import`, task quality `operator_supplied` at 0.80, request latency `operator_supplied`, and endpoint attestation false. All seven plan-review verifiers pass and replay is deterministic.
- The final DecisionReceipt is `hold`, with `claims_allowed=false` and `execution_authorized=false`.
- The PlanBundle remains a simulated reference; its hardware candidate is not matched to this local CPU report. This journey proves durable evidence transport and conservative review of a real local run artifact. It does not prove target/model/hardware identity, plan-to-target compatibility, or serving-family acceptance.
