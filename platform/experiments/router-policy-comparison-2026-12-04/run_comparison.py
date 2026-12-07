"""Save repeated paired mock-router policy comparisons as inspectable JSON evidence."""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import hashlib
import json
import platform
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
ROUTER_ROOT = ROOT / "platform/router"
sys.path.insert(0, str(ROUTER_ROOT))
from roofline_router.benchmark import run_policy_comparison  # noqa: E402

SOURCES = [
    ROUTER_ROOT / "roofline_router/benchmark.py",
    ROUTER_ROOT / "roofline_router/proxy.py",
    ROUTER_ROOT / "roofline_router/hysteresis.py",
]
POLICIES = ("always_on", "always_off", "hysteresis")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


async def run(repetitions: int) -> dict:
    trials = []
    for trial_number in range(1, repetitions + 1):
        reports = await run_policy_comparison(max_requests=100)
        trials.append({
            "trial": trial_number,
            "policies": {
                name: {
                    "requests": report.total_requests,
                    "p50_latency_ms": report.p50_latency_ms,
                    "p95_latency_ms": report.p95_latency_ms,
                    "p99_latency_ms": report.p99_latency_ms,
                    "prefix_hits": report.prefix_hits,
                    "speculation_on_requests": report.speculation_on_requests,
                    "speculation_off_requests": report.speculation_off_requests,
                    "speculation_toggles": report.speculation_toggles,
                }
                for name, report in reports.items()
            },
        })
    return {
        "evidence_class": "simulated",
        "acceptance": False,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "repository_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "source_sha256": {
            str(path.relative_to(ROOT)): sha256(path)
            for path in [*SOURCES, Path(__file__).resolve()]
        },
        "scenario": {
            "router": "platform/router/roofline_router/benchmark.py",
            "low_threshold": 18,
            "high_threshold": 24,
            "phase_requests": {"low": 24, "burst": 32, "recovery": 16},
            "requests_per_policy_per_trial": 72,
            "workers": 2,
            "mock_worker_delays_ms": {"base": 12, "burst": 55},
            "speculation_delay_factors": {"load_at_most_12": 0.8, "load_above_12": 1.35},
            "prefix_hit_delay_factor": 0.65,
            "policy_order": list(POLICIES),
            "repetitions": repetitions,
        },
        "trials": trials,
        "limitations": [
            "Mock async delays do not model model quality, actual inference kernels, or GPU telemetry.",
            "The phase workload is synthetic and is not a representative production trace.",
            "Runs are sequential in a fixed policy order; this is exploratory, without order randomization or confidence intervals.",
            "A result here cannot establish serving-family support, energy, cost, real goodput, or production readiness.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("--repetitions must be at least 1")
    output = args.output or Path(__file__).resolve().parent / "results.json"
    result = asyncio.run(run(args.repetitions))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"wrote {output}")
    for name in POLICIES:
        p95 = [trial["policies"][name]["p95_latency_ms"] for trial in result["trials"]]
        print(f"{name}: median_p95_ms={sorted(p95)[len(p95)//2]:.3f}, range_ms={min(p95):.3f}..{max(p95):.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
