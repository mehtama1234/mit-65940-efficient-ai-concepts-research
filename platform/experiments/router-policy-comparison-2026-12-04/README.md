# Roofline router policy comparison — 2026-12-04

## Result

Five repetitions replayed the same 72-request synthetic low-load, burst, and recovery sequence against two mock workers under each of three settings: speculation always on, always off, and adaptive hysteresis with thresholds 18/24.

| Policy | Median run p95 (ms) | Range across five runs (ms) | Policy actions per run |
|---|---:|---:|---|
| Always on | 49.663 | 49.422–49.752 | 72 on, 0 off |
| Always off | 37.320 | 37.281–37.420 | 0 on, 72 off |
| Adaptive hysteresis | 48.861 | 48.829–48.981 | 63 on, 9 off, 2 transitions |

Within the mock's declared latency model, fixed always-off beat hysteresis by 11.541 ms at run-level p95 (about 24%). Hysteresis had a lower median p50 than always-off in most repetitions, while the tail stayed close to always-on. This falsifies a universal claim that the current 18/24 hysteresis policy wins p95 for every diurnal mixture represented by this simulator. It does not establish that fixed always-off is better on a real model or target.

## Exact evidence and reproduction

- RooflineOS / MIT 6.5940 revision: 3d6683e018fc6ddb676b85ef7e502086eb63cb6a.
- Raw per-run results, environment, scenario, limitations, and source hashes: [results.json](results.json).
- Result JSON SHA-256: 18b5702c79d6fda3bc2ca72bde837c57ca1a4a1919700a9bafd5c5d0566744a0.
- Router tests: pytest -q platform/router/tests/test_router.py — 10 passed.
- Reproduce from the repository root with python3 platform/experiments/router-policy-comparison-2026-12-04/run_comparison.py --repetitions 5.
- Compare one output table with cd platform/router && python3 -m roofline_router.benchmark --compare-policies.

## Evidence boundary

This is a **simulated** policy-mechanism check. Worker responses are mock JSON and latency comes from asyncio.sleep factors in benchmark.py; there is no model, supported serving runtime, task-quality evaluator, signed target, hardware identity, independent measurement, offered-load benchmark, resource/cost/energy telemetry, or Atlas decision receipt. The runs use a fixed policy order and no randomized order or confidence intervals. It does not pass the regime-aware serving family gate; the gate requires a representative task trace, matched named runtime/target, quality and SLO criteria, and real concurrency/resource observations.
