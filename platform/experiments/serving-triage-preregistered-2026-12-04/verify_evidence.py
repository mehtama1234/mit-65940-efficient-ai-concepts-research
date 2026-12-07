"""Check the frozen serving diagnostic inputs, report hashes, and gate calculations."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


HERE = Path(__file__).resolve().parent


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=HERE / "results")
    parser.add_argument("--model-root", type=Path)
    args = parser.parse_args()
    result_dir = args.results.resolve()
    manifest_path = result_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    assert manifest["status"] == "completed"
    assert sha256(result_dir / "preregistration-copy.md") == manifest["preregistration_sha256"]
    suite = json.loads((result_dir / "task-suite.json").read_text())
    canonical = json.dumps(suite, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    assert hashlib.sha256(canonical).hexdigest() == manifest["task_suite_sha256"]
    gates = manifest["gates"]
    assert len(manifest["results"]) == 2
    for model_id, candidate in manifest["results"].items():
        assert len(candidate["trials"]) == gates["trials"]
        latencies = []
        per_trial_pass = []
        for trial in candidate["trials"]:
            report_path = result_dir / trial["report_path"]
            assert sha256(report_path) == trial["report_sha256"]
            report = json.loads(report_path.read_text())
            assert report["transcript_sha256"] == trial["transcript_sha256"]
            assert report["target_identity_verified"] is False and report["claims_allowed"] is False
            assert len(report["results"]) == len(suite["cases"]) == trial["case_count"]
            passed = sum(bool(case["passed"]) for case in report["results"])
            score = passed / len(report["results"])
            assert passed == trial["passed_cases"] and score == trial["score"]
            actual_latencies = [case.get("duration_ms", 0) for case in report["results"]]
            assert actual_latencies == trial["request_latency_ms"]
            latencies.extend(actual_latencies)
            per_trial_pass.append(score >= gates["quality_floor_per_trial"])
        ordered = sorted(latencies)
        p95 = ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]
        assert p95 == candidate["pooled_p95_latency_ms"]
        gate = all(per_trial_pass) and p95 <= gates["pooled_p95_latency_ms_max"]
        assert gate is candidate["candidate_gate_passed"]
        print(f"{model_id}: trials={len(per_trial_pass)} p95_ms={p95} gate={'PASS' if gate else 'FAIL'}")
    if args.model_root:
        model_root = args.model_root.resolve()
        expected = {
            "Qwen2.5-0.5B-Instruct-Q4_0": ("qwen2.5-0.5b-instruct-q4_0.gguf", "7671c0c304e6ce5a7fc577bcb12aba01e2c155cc2efd29b2213c95b18edaf6ed"),
            "Qwen2.5-1.5B-Instruct-Q4_0": ("qwen2.5-1.5b-instruct-q4_0.gguf", "dcd819ff094852c38faba6873d8ff0c9d51eadb2844539e52042ae5d647bbfdb"),
        }
        for model_id, (filename, expected_sha) in expected.items():
            assert sha256(model_root / filename) == expected_sha, f"artifact hash mismatch: {model_id}"
        wheel = next(model_root.glob("llama_cpp_python-0.3.38-*.whl"))
        assert sha256(wheel) == manifest["runtime"]["wheel_sha256"]
        print("cached models and CPU runtime wheel: SHA-256 matched")
    print("Evidence hashes, suite scores, p95 calculations, and gates verified.")


if __name__ == "__main__":
    main()
