"""Execute the preregistered local CPU serving diagnostic and write immutable reports."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import random
import socket
import subprocess
import sys
import tempfile
import threading
import time


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PROBE = REPO / "platform/experiments/local-qwen-cpu-probe-2026-12-04"
RUNTIME = Path("/workspace/scratch/llama-runtime")
PYTHON = sys.executable
sys.path.insert(0, str(REPO / "platform/backend"))
from app.services.task_evaluator import execute_task_suite  # noqa: E402


CANDIDATES = {
    "Qwen2.5-0.5B-Instruct-Q4_0": {
        "slug": "qwen25-05b-q4_0",
        "path": RUNTIME / "qwen2.5-0.5b-instruct-q4_0.gguf",
        "sha256": "7671c0c304e6ce5a7fc577bcb12aba01e2c155cc2efd29b2213c95b18edaf6ed",
    },
    "Qwen2.5-1.5B-Instruct-Q4_0": {
        "slug": "qwen25-15b-q4_0",
        "path": RUNTIME / "qwen2.5-1.5b-instruct-q4_0.gguf",
        "sha256": "dcd819ff094852c38faba6873d8ff0c9d51eadb2844539e52042ae5d647bbfdb",
    },
}
WHEEL = RUNTIME / "llama_cpp_python-0.3.38-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl"
SUITE = json.loads((HERE / "task-suite.json").read_text())
SUITE_CANONICAL = json.dumps(SUITE, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
SUITE_SHA256 = hashlib.sha256(SUITE_CANONICAL).hexdigest()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def wait_for_target(process: subprocess.Popen[bytes], timeout: float = 90.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"target exited during startup with code {process.returncode}")
        try:
            with socket.create_connection(("127.0.0.1", 8080), timeout=0.2):
                command = Path(f"/proc/{process.pid}/cmdline").read_bytes().decode(errors="replace")
                if "serve_openai_compat.py" not in command:
                    raise RuntimeError("port 8080 is not owned by the expected local serving adapter")
                return
        except OSError:
            time.sleep(0.1)
    process.terminate()
    raise TimeoutError("local target did not start within 90 seconds")


def require_free_port() -> None:
    try:
        with socket.create_connection(("127.0.0.1", 8080), timeout=0.2):
            raise RuntimeError("127.0.0.1:8080 already accepts connections; refusing to evaluate an unpinned process")
    except ConnectionRefusedError:
        pass
    except TimeoutError:
        raise RuntimeError("127.0.0.1:8080 did not refuse a connection; refusing to evaluate an unpinned process")
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(("127.0.0.1", 8080))
        except OSError as exc:
            raise RuntimeError("127.0.0.1:8080 is already in use; refusing to evaluate an unpinned process") from exc


def proc_metrics(pid: int) -> tuple[int | None, float | None]:
    try:
        status = Path(f"/proc/{pid}/status").read_text()
        high_water_kib = next((int(line.split()[1]) for line in status.splitlines() if line.startswith("VmHWM:")), None)
        raw_stat = Path(f"/proc/{pid}/stat").read_text()
        fields = raw_stat[raw_stat.rfind(")") + 2:].split()
        ticks = int(fields[11]) + int(fields[12])
        cpu_seconds = ticks / os.sysconf("SC_CLK_TCK")
        return high_water_kib, cpu_seconds
    except (FileNotFoundError, IndexError, ValueError, OSError):
        return None, None


def run_suite(*, model_id: str, run_ref: str, evaluator_revision: str) -> dict:
    return asyncio.run(execute_task_suite(
        suite=SUITE,
        expected_ref=SUITE["suite_id"],
        expected_sha256=SUITE_SHA256,
        expected_case_count=len(SUITE["cases"]),
        target_url="http://127.0.0.1:8080",
        target_id="local-loopback-qwen-cpu",
        model_id=model_id,
        evaluator_revision=evaluator_revision,
        run_ref=run_ref,
    ))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=HERE / "results")
    args = parser.parse_args()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "preregistration-copy.md").write_bytes((HERE / "PREREGISTRATION.md").read_bytes())
    (output_dir / "task-suite.json").write_bytes((HERE / "task-suite.json").read_bytes())
    order = list(CANDIDATES)
    random.Random(20261204).shuffle(order)
    evaluator_revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    model_hashes = {name: sha256(item["path"]) for name, item in CANDIDATES.items()}
    if any(model_hashes[name] != CANDIDATES[name]["sha256"] for name in CANDIDATES):
        raise RuntimeError("one or more cached model artifacts do not match the preregistered SHA-256")
    if sha256(WHEEL) != "9a27213ff2b65614f3a25d87cf1721829588ed475650e84ded16a8dedb033426":
        raise RuntimeError("cached CPU runtime wheel SHA-256 does not match preregistration")
    preregistration_path = HERE / "PREREGISTRATION.md"
    preregistration_sha256 = sha256(preregistration_path)
    manifest = {
        "status": "pre_run_frozen",
        "experiment_id": "serving-agent-ops-triage-preregistered-2026-12-04",
        "preregistration_sha256": preregistration_sha256,
        "task_suite_sha256": SUITE_SHA256,
        "evaluator_revision": evaluator_revision,
        "runner_sha256": sha256(Path(__file__)),
        "target_adapter_sha256": sha256(PROBE / "serve_openai_compat.py"),
        "runtime": {
            "package": "llama-cpp-python",
            "version": importlib.metadata.version("llama-cpp-python"),
            "wheel_sha256": sha256(WHEEL),
            "context_tokens": 2048,
            "threads": 4,
            "batch": 128,
            "temperature": 0,
            "max_output_tokens": 96,
        },
        "candidate_order_seed": 20261204,
        "candidate_order": order,
        "candidates": {
            name: {"artifact_sha256": model_hashes[name], "artifact_size_bytes": CANDIDATES[name]["path"].stat().st_size}
            for name in CANDIDATES
        },
        "gates": {"quality_floor_per_trial": 0.8, "required_passing_trials": 5, "trials": 5, "warmup_suites": 1, "pooled_p95_latency_ms_max": 1500, "concurrency": 1},
        "host": {"platform": platform.platform(), "machine": platform.machine(), "processor_label": platform.processor(), "exposed_cpu_count": os.cpu_count(), "nvidia_device_probe": "not performed in this experiment"},
        "results": {},
        "limitations": [
            "The local shim has no endpoint signature; target and active model identity are unverified.",
            "The workload is a small synthetic triage suite with substring grading, not a production trace or human review.",
            "Process RSS and CPU time are local OS observations, not target hardware attestation, energy, or cost measurements.",
            "This experiment does not compare a regime-aware router against a static serving baseline or create an Atlas decision receipt.",
        ],
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")

    for model_id in order:
        candidate = CANDIDATES[model_id]
        model_dir = output_dir / candidate["slug"]
        model_dir.mkdir(parents=True, exist_ok=True)
        require_free_port()
        environment = os.environ.copy()
        environment["MODEL_PATH"] = str(candidate["path"])
        environment["PYTHONPATH"] = str(RUNTIME / "py")
        process = subprocess.Popen(
            [PYTHON, str(PROBE / "serve_openai_compat.py")],
            cwd=REPO,
            env=environment,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            wait_for_target(process)
            warmup = run_suite(model_id=model_id, run_ref=f"triage-prereg-2026-12-04-{candidate['slug']}-warmup", evaluator_revision=evaluator_revision)
            (model_dir / "warmup.json").write_text(json.dumps(warmup, indent=2, sort_keys=True) + "\n")
            cpu_start = proc_metrics(process.pid)[1]
            trial_results = []
            latencies = []
            for trial in range(1, 6):
                run_ref = f"triage-prereg-2026-12-04-{candidate['slug']}-trial-{trial:02d}"
                report = run_suite(model_id=model_id, run_ref=run_ref, evaluator_revision=evaluator_revision)
                report_path = model_dir / f"trial-{trial:02d}.json"
                report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
                trial_latencies = [case.get("duration_ms", 0) for case in report["results"]]
                latencies.extend(trial_latencies)
                trial_results.append({
                    "run_ref": run_ref,
                    "report_path": str(report_path.relative_to(output_dir)),
                    "report_sha256": sha256(report_path),
                    "score": report["score"],
                    "passed_cases": sum(bool(case["passed"]) for case in report["results"]),
                    "case_count": len(report["results"]),
                    "wall_time_seconds": report["wall_time_seconds"],
                    "transcript_sha256": report["transcript_sha256"],
                    "request_latency_ms": trial_latencies,
                    "complete": len(report["results"]) == len(SUITE["cases"]),
                })
            vm_hwm_kib, cpu_end = proc_metrics(process.pid)
            ordered = sorted(latencies)
            p95 = ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)] if ordered else None
            gate = all(item["complete"] and item["score"] >= 0.8 for item in trial_results) and p95 is not None and p95 <= 1500
            manifest["results"][model_id] = {
                "warmup_run_ref": f"triage-prereg-2026-12-04-{candidate['slug']}-warmup",
                "warmup_excluded_from_scored_results": True,
                "trials": trial_results,
                "pooled_request_count": len(latencies),
                "pooled_p95_latency_ms": p95,
                "pooled_latency_ms_min": min(latencies) if latencies else None,
                "pooled_latency_ms_max": max(latencies) if latencies else None,
                "server_process_vm_hwm_kib": vm_hwm_kib,
                "server_process_cpu_seconds_scored": round(cpu_end - cpu_start, 3) if cpu_start is not None and cpu_end is not None else None,
                "candidate_gate_passed": gate,
                "claims_allowed": False,
                "target_identity_verified": False,
                "model_identity_verified": False,
            }
        finally:
            process.terminate()
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

    manifest["status"] = "completed"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps({name: {"candidate_gate_passed": result["candidate_gate_passed"], "pooled_p95_latency_ms": result["pooled_p95_latency_ms"], "scores": [trial["score"] for trial in result["trials"]]} for name, result in manifest["results"].items()}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
