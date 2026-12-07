# Serving diagnostic preregistration — 2026-12-04

## Question

Can either cached Qwen2.5 CPU artifact sustain a small developer-operations triage workload while preserving task decisions and the target's local latency budget? This is a bounded target diagnostic, not proof of general serving-plane support.

## Workload and pinned candidates

- Suite: [`task-suite.json`](task-suite.json), 10 exact cases covering task routing, metadata/log extraction, release hold behavior, evidence-class preservation, and synthetic-secret redaction.
- Suite identity: `serving-agent-ops-triage:2026-12-04-v1`; canonical SHA-256 is recorded in `results/manifest.json` after this preregistration is frozen.
- Candidates, both Qwen2.5-Instruct GGUF Q4_0 files served through the same loopback llama-cpp-python adapter:
  - Qwen2.5-0.5B: SHA-256 `7671c0c304e6ce5a7fc577bcb12aba01e2c155cc2efd29b2213c95b18edaf6ed`.
  - Qwen2.5-1.5B: SHA-256 `dcd819ff094852c38faba6873d8ff0c9d51eadb2844539e52042ae5d647bbfdb`.
- Runtime: `llama-cpp-python==0.3.38`, CPU wheel SHA-256 `9a27213ff2b65614f3a25d87cf1721829588ed475650e84ded16a8dedb033426`; context 2,048; 4 inference threads; batch 128; temperature 0; at most 96 generated tokens.
- The candidate order is selected by deterministic seed `20261204`, written to the manifest before either scored run begins.

## Gates fixed before execution

- Warmup: one complete suite per candidate, excluded from scored metrics.
- Repetition: five complete, sequential scored suites per candidate; no retry or omitted case. Any incomplete repetition fails that candidate gate.
- Task quality: each scored suite must pass at least 8 of 10 cases. Candidate gate requires all five repetitions to meet this floor.
- Latency SLO: each candidate's pooled p95 per-request wall-clock latency must be at most 1,500 ms, with one request in flight. Candidate gate requires both the quality and latency gates.
- Report per-case and per-run pass rates, request latency distribution, suite wall time, process high-water RSS, and process CPU-time delta. These CPU process readings are local OS observations, not target hardware attestation, energy, cost, or device telemetry.
- Compare candidates on the same suite and runtime settings. No adaptive-router claim is tested because this adapter does not route between targets.

## Evidence boundary

The local shim and environment are operator controlled. The task evaluator receives no endpoint signature; target identity and model identity stay unverified, task quality remains `operator_supplied`, claims remain disabled, and no Atlas decision or deployment receipt is authorized by this diagnostic. A pass would support only this named local artifact/runtime/workload tuple. A failure rejects that tuple under these preregistered gates; it does not establish that another quantization, target, or workload fails.

The suite is a small synthetic triage workload with string-substring grading. It is not a production trace, an independent human quality review, or a family-wide benchmark. Keep this distinction in every report.
