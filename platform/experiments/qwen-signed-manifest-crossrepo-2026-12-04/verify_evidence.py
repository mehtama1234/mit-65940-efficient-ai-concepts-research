"""Verify the committed local-Qwen RooflineOS/Atlas evidence bundle offline."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import jwt

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
DEFAULT_EVIDENCE = HERE / "results/clean-pair-main9994-8dbffb"
DEFAULT_ROOFLINEOS_REVISION = "9994b47214a538b799e06754043aa8fcfdae3027"
DEFAULT_ATLAS_REVISION = "8dbffb83fb66a8f36d7dfe55c83d2502cb69af7a"


def canonical_digest(value: object) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def read_json(directory: Path, filename: str) -> dict:
    value = json.loads((directory / filename).read_text())
    if not isinstance(value, dict):
        raise ValueError(f"{filename} must contain a JSON object")
    return value


def verify(evidence_dir: Path, expected_rooflineos_revision: str, expected_atlas_revision: str) -> int:
    manifest = read_json(evidence_dir, "manifest.json")
    for filename, expected_sha256 in manifest["evidence_file_sha256"].items():
        actual = hashlib.sha256((evidence_dir / filename).read_bytes()).hexdigest()
        if actual != expected_sha256:
            raise ValueError(f"Evidence file hash mismatch: {filename}")

    suite_path = REPO_ROOT / "platform/experiments/serving-triage-preregistered-2026-12-04/task-suite.json"
    if canonical_digest(json.loads(suite_path.read_text())) != manifest["task_suite_sha256"]:
        raise ValueError("Task suite does not match the pinned mission digest")
    if manifest["rooflineos_revision"] != expected_rooflineos_revision:
        raise ValueError("Evidence bundle Root revision differs from its reviewed implementation commit")
    if manifest["atlas_revision"] != expected_atlas_revision:
        raise ValueError("Evidence bundle Atlas revision differs from its reviewed implementation commit")

    report = read_json(evidence_dir, "target-task-report.json")
    roofline_run = read_json(evidence_dir, "roofline-task-experiment-run.json")
    if canonical_digest(report) != manifest["report_artifact_sha256"]:
        raise ValueError("Task report does not match the RooflineOS artifact digest")
    if len(report.get("results", [])) != 10 or roofline_run.get("id") == "":
        raise ValueError("Task report or RooflineOS run reference is incomplete")

    target_policy = read_json(evidence_dir, "target-trust-policy.json")
    if len(target_policy) != 1:
        raise ValueError("Expected exactly one explicitly pinned target key")
    target_kid, target = next(iter(target_policy.items()))
    allowed_manifest = target.get("model_manifest_allowlist", [])
    expected_manifest = {
        "model_id": manifest["model_id"],
        "model_artifact_sha256": manifest["model_artifact_sha256"],
        "runtime_build_sha256": manifest["runtime_build_sha256"],
        "model_manifest_sha256": manifest["model_manifest_sha256"],
    }
    if allowed_manifest != [expected_manifest]:
        raise ValueError("Target trust policy does not pin the model/runtime manifest in the evidence manifest")

    for result in report["results"]:
        token = result.get("target_attestation")
        header = jwt.get_unverified_header(token)
        if header.get("kid") != target_kid or header.get("alg") != "RS256":
            raise ValueError("Target response signature header is not trusted")
        claims = jwt.decode(
            token, target["public_key_pem"], algorithms=["RS256"], issuer=target["target_id"],
            audience="signal-desk-target-response-v2", options={"verify_exp": False, "verify_iat": False},
        )
        expected = {
            "attestation_type": "signal-desk.target-response", "attestation_version": 2,
            "sub": manifest["target_id"], "challenge": report["target_challenge"],
            "case_id": result["case_id"], "request_sha256": result["request_sha256"],
            "completion_sha256": result["output_sha256"], "run_ref": roofline_run["id"],
            "target_origin": manifest["target_origin"], "model_id": manifest["model_id"],
            "model_artifact_sha256": manifest["model_artifact_sha256"],
            "runtime_build_sha256": manifest["runtime_build_sha256"],
            "model_manifest_sha256": manifest["model_manifest_sha256"],
        }
        if any(claims.get(key) != value for key, value in expected.items()):
            raise ValueError(f"Target attestation does not bind the report case {result['case_id']}")

    report_policy = read_json(evidence_dir, "roofline-report-trust-policy.json")
    report_extension = roofline_run.get("extensions", {}).get("rooflineos", {})
    report_token = report_extension.get("report_attestation")
    report_header = jwt.get_unverified_header(report_token)
    report_claims = jwt.decode(
        report_token,
        report_policy["public_keys"][report_header["kid"]],
        algorithms=["RS256"], issuer=report_policy["issuer"], audience=report_policy["audience"],
        options={"verify_exp": False, "verify_iat": False},
    )
    expected_report_claims = {
        "report_sha256": manifest["report_artifact_sha256"],
        "mission_ref": roofline_run["mission_ref"], "plan_ref": roofline_run["plan_ref"],
        "run_ref": roofline_run["id"], "candidate_id": report_extension["candidate_id"],
        "report_origin": "rooflineos_task_evaluator",
    }
    if any(report_claims.get(key) != value for key, value in expected_report_claims.items()):
        raise ValueError("RooflineOS report signature does not bind the exact stored report and mission")

    atlas_summary = read_json(evidence_dir, "atlas-run-summary.json")
    atlas_experiment = read_json(evidence_dir, "atlas-experiment-run.json")
    task_verification = atlas_summary.get("task_evaluation_verifier")
    if task_verification is not None:
        target_result = task_verification["target_endpoint_attestation"]
        report_origin_verified = task_verification["report_origin_verified"]
        target_verified = target_result["verified"]
        target_identity_verified = task_verification["target_identity_verified"]
        model_identity_verified = task_verification["model_identity_verified"]
        hardware_attested = task_verification["hardware_attested"]
    else:
        atlas_extensions = atlas_experiment.get("extensions", {}).get("agentos", {})
        task_verification = atlas_extensions["source_task_evaluation"]
        target_result = task_verification["target_attestation"]
        report_origin_verified = atlas_extensions.get("task_report_origin_verified") is True and task_verification.get("report_signature_verified") is True
        target_verified = task_verification.get("target_endpoint_attested") is True and target_result.get("verified") is True
        target_identity_verified = task_verification.get("target_identity_verified")
        model_identity_verified = task_verification.get("model_identity_verified")
        hardware_attested = task_verification.get("hardware_attested")
    model_result = target_result["model_manifest_attestation"]
    if not (report_origin_verified is True
            and target_verified is True and model_result["verified"] is True
            and target_identity_verified is False
            and model_identity_verified is False
            and hardware_attested is False):
        raise ValueError("Atlas did not preserve the intended verified/unverified evidence boundary")

    atlas_receipt = read_json(evidence_dir, "atlas-decision-receipt.json")
    if (atlas_experiment["status"] != "passed" or atlas_receipt["decision"] != "hold"
            or atlas_receipt["claims_allowed"] is not False
            or atlas_receipt["extensions"]["agentos"]["execution_authorized"] is not False):
        raise ValueError("Atlas result must pass verifiers while retaining a no-claim hold receipt")
    if manifest["plan_target_matches_runtime"] is not False or manifest["plan_candidate_hardware_id"] != "h100_sxm_80gb":
        raise ValueError("Known H100-plan versus CPU-runtime mismatch was not preserved")

    print("PASS: evidence-file hashes, pinned suite, 10 target signatures, RooflineOS report signature, Atlas manifest verification, and held no-execution receipt")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence_dir", nargs="?", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--rooflineos-revision", default=DEFAULT_ROOFLINEOS_REVISION)
    parser.add_argument("--atlas-revision", default=DEFAULT_ATLAS_REVISION)
    args = parser.parse_args()
    return verify(args.evidence_dir.resolve(), args.rooflineos_revision, args.atlas_revision)


if __name__ == "__main__":
    raise SystemExit(main())
