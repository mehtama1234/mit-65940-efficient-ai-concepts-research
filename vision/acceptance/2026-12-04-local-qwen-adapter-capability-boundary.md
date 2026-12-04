# Local Qwen adapter capability boundary — 2026-12-04

## Result

The loopback Qwen experiment adapter advertises its supported scope at `GET /capabilities` and rejects controls it does not implement. A request containing `extra_body.use_speculative_decoding` receives HTTP 422; the adapter does not silently run the request without applying the router's policy. Streaming and unsupported generation bounds are also rejected. Target response attestation, model identity, and hardware attestation remain unavailable.

## Exact implementation and evidence

- RooflineOS / MIT 6.5940 revision: `dc551cc6c0ee1f40675bbdc8c2a4a526fec395b3`.
- Adapter tests: 5 passed, using a stub model for HTTP behavior.
- Live smoke with the cached Qwen2.5-0.5B-Instruct Q4_0 model and CPU llama-cpp-python 0.3.38 wheel: the capability response advertised speculation disabled; the router-style request returned 422; the ordinary bounded evaluator request completed.
- The smoke scored 0.625 on the synthetic eight-case suite. Target identity stayed false and claims stayed disabled.
- Raw report, scenario and artifact/runtime/source hashes: [adapter capability smoke bundle](../../platform/experiments/local-qwen-cpu-probe-2026-12-04/results/adapter-capability-smoke-2026-12-04/manifest.json). Verify it with `python3 platform/experiments/local-qwen-cpu-probe-2026-12-04/verify_adapter_smoke.py --model-root /workspace/scratch/llama-runtime`.
- Hosted checks passed on the adapter implementation revision: Research & Signal Desk [47340059593](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47340059593), RooflineOS Platform [47340059621](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47340059621), and RooflineOS & Signal-Desk [47340059811](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/actions/runs/47340059811).

## Boundary

This is an adapter contract check, not an adaptive routing comparison. It does not prove externally enrolled target identity, active model weights, hardware identity, representative workload quality, concurrency goodput, cost, energy, or production readiness. The serving-family acceptance gate remains open.
