"""Verify the saved Qwen adapter smoke report and its pinned inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results/adapter-capability-smoke-2026-12-04"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-root", type=Path)
    args = parser.parse_args()
    manifest = json.loads((RESULTS / "manifest.json").read_text())
    report_path = RESULTS / manifest["report_file"]
    report = json.loads(report_path.read_text())
    assert manifest["evidence_class"] == "operator_supplied"
    assert manifest["acceptance"] is False
    assert sha256(report_path) == manifest["report_sha256"]
    assert report["suite_sha256"] == manifest["suite_sha256"]
    assert report["transcript_sha256"] == manifest["transcript_sha256"]
    assert report["score"] == manifest["score"]
    assert report["target_identity_verified"] is False
    assert report["claims_allowed"] is False
    suite_path = HERE / "task-suite.json"
    suite = json.loads(suite_path.read_text())
    canonical = json.dumps(suite, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    assert hashlib.sha256(canonical).hexdigest() == manifest["suite_sha256"]
    assert len(report["results"]) == len(suite["cases"])
    score = sum(bool(item["passed"]) for item in report["results"]) / len(report["results"])
    assert score == report["score"]
    assert manifest["policy_check"]["http_status"] == 422
    assert manifest["policy_check"]["error_code"] == "extra_body_controls_not_supported"

    root = HERE.parents[2]
    assert sha256(root / "platform/experiments/local-qwen-cpu-probe-2026-12-04/serve_openai_compat.py") == manifest["adapter_sha256"]
    assert sha256(root / "platform/experiments/local-qwen-cpu-probe-2026-12-04/adapter_capabilities.py") == manifest["capability_contract_sha256"]
    if args.model_root:
        assert sha256(args.model_root / "qwen2.5-0.5b-instruct-q4_0.gguf") == manifest["model_artifact_sha256"]
        wheel = next(args.model_root.glob("llama_cpp_python-0.3.38-*.whl"))
        assert sha256(wheel) == manifest["runtime_wheel_sha256"]
        print("Qwen artifact and llama-cpp-python wheel hashes match.")
    print(f"Adapter smoke verified: score={report['score']}; claims disabled; deployment acceptance=false.")


if __name__ == "__main__":
    main()
