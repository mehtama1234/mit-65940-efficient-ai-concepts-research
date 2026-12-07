"""Exercise Atlas evidence -> RooflineOS plan -> Atlas AgentOS verifiers over HTTP."""
from __future__ import annotations

import argparse
import hashlib
import filecmp
import io
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

REPO_ROOT = Path(__file__).resolve().parents[2]
ATLAS_ROOT = Path(os.environ.get("FRONTIER_SIGNAL_ATLAS_ROOT", REPO_ROOT.parent / "frontier-signal-atlas")).resolve()
PAIR_ROOT = Path(os.path.commonpath([str(REPO_ROOT), str(ATLAS_ROOT)])).resolve()
ATLAS_BACKEND = ATLAS_ROOT / "platform/backend"
ROOFLINE_BACKEND = REPO_ROOT / "platform/backend"
MAX_WAIT_SECONDS = 20


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def http_json(url: str, payload: dict | None = None, *, method: str | None = None, headers: dict[str, str] | None = None, timeout: float = 5.0) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(url, data=data, method=method or ("POST" if data else "GET"))
    for name, value in (headers or {}).items():
        request.add_header(name, value)
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            value = json.loads(body)
        except json.JSONDecodeError:
            value = {"detail": body}
        return exc.code, value


def http_bytes(url: str, *, headers: dict[str, str] | None = None) -> tuple[int, bytes, dict[str, str]]:
    request = urllib.request.Request(url, method="GET")
    for name, value in (headers or {}).items():
        request.add_header(name, value)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, response.read(), dict(response.headers.items())
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers.items())


def wait_healthy(process: subprocess.Popen, logfile, url: str) -> None:
    deadline = time.monotonic() + MAX_WAIT_SECONDS
    last_error = "not yet responding"
    while time.monotonic() < deadline:
        if process.poll() is not None:
            logfile.flush()
            logfile.seek(0)
            raise RuntimeError(f"Service exited before becoming healthy:\n{logfile.read().decode(errors='replace')[-3000:]}")
        try:
            status, body = http_json(url)
            if status == 200 and body.get("status") == "ok":
                return
            last_error = f"HTTP {status}: {body}"
        except (OSError, TimeoutError) as exc:
            last_error = str(exc)
        time.sleep(0.2)
    logfile.flush()
    logfile.seek(0)
    raise RuntimeError(f"Service health timeout ({last_error}):\n{logfile.read().decode(errors='replace')[-3000:]}")


def start_service(backend: Path, port: int, python_executable: str, env: dict[str, str], logfile):
    service_env = dict(os.environ)
    service_env.update(env)
    service_env["PYTHONPATH"] = str(backend) + os.pathsep + service_env.get("PYTHONPATH", "")
    return subprocess.Popen(
        [python_executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=backend,
        env=service_env,
        stdout=logfile,
        stderr=subprocess.STDOUT,
    )


def start_mock_target(port: int, python_executable: str, logfile):
    target_identity = signed_target_fixture()
    env = dict(os.environ)
    env.update({
        "SYNTHETIC_TARGET_ID": target_identity["target_id"],
        "SYNTHETIC_TARGET_PRIVATE_KEY_PEM": target_identity["private_key"],
        "SYNTHETIC_TARGET_KEY_ID": target_identity["key_id"],
        "SYNTHETIC_MODEL_ARTIFACT_SHA256": "1" * 64,
        "SYNTHETIC_RUNTIME_BUILD_SHA256": "2" * 64,
        "SYNTHETIC_MODEL_MANIFEST_SHA256": "3" * 64,
    })
    return subprocess.Popen(
        [python_executable, str(REPO_ROOT / "platform/e2e/mock_openai_target.py"), str(port)],
        cwd=REPO_ROOT,
        env=env,
        stdout=logfile,
        stderr=subprocess.STDOUT,
    ), target_identity


def start_attested_qwen_target(port: int, python_executable: str, logfile, model_path: Path) -> tuple[subprocess.Popen, dict[str, str]]:
    """Start a local Qwen runtime that signs challenge-bound v2 model-manifest claims."""
    if not model_path.is_file():
        raise FileNotFoundError(f"Pinned Qwen model artifact is unavailable: {model_path}")
    model_id = "Qwen2.5-1.5B-Instruct-Q4_0"
    artifact_digest = hashlib.sha256()
    with model_path.open("rb") as model_stream:
        for chunk in iter(lambda: model_stream.read(1024 * 1024), b""):
            artifact_digest.update(chunk)
    model_sha256 = artifact_digest.hexdigest()
    if model_sha256 != "dcd819ff094852c38faba6873d8ff0c9d51eadb2844539e52042ae5d647bbfdb":
        raise RuntimeError("--attested-qwen-model does not match the pinned Qwen2.5-1.5B Q4_0 artifact")
    runtime_root = Path("/workspace/scratch/llama-runtime")
    wheel = runtime_root / "llama_cpp_python-0.3.38-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl"
    adapter = REPO_ROOT / "platform/e2e/local_attested_qwen_target.py"
    wheel_sha256 = hashlib.sha256(wheel.read_bytes()).hexdigest()
    if wheel_sha256 != "9a27213ff2b65614f3a25d87cf1721829588ed475650e84ded16a8dedb033426":
        raise RuntimeError("Cached llama-cpp-python wheel does not match the pinned runtime build")
    runtime_build_sha256 = hashlib.sha256(json.dumps({
        "adapter_sha256": hashlib.sha256(adapter.read_bytes()).hexdigest(),
        "wheel_sha256": wheel_sha256,
    }, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    manifest = {
        "model_id": model_id,
        "model_artifact_sha256": model_sha256,
        "quantization": "Q4_0",
        "runtime": "llama-cpp-python==0.3.38",
        "runtime_build_sha256": runtime_build_sha256,
        "load_parameters": {"context_tokens": 2048, "threads": 4, "batch": 128, "temperature": 0.0, "max_output_tokens": 96},
    }
    manifest_sha256 = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    signer = signed_target_fixture()
    signer.update({
        "target_id": "local-qwen-cpu-operator-key",
        "model_id": model_id,
        "model_artifact_sha256": model_sha256,
        "runtime_build_sha256": runtime_build_sha256,
        "model_manifest_sha256": manifest_sha256,
        "wheel_sha256": wheel_sha256,
    })
    env = dict(os.environ)
    env.update({
        "MODEL_PATH": str(model_path),
        "RUNTIME_WHEEL_PATH": str(wheel),
        "MODEL_ID": model_id,
        "TARGET_ID": signer["target_id"],
        "TARGET_KEY_ID": signer["key_id"],
        "TARGET_PRIVATE_KEY_PEM": signer["private_key"],
        "MODEL_ARTIFACT_SHA256": model_sha256,
        "RUNTIME_BUILD_SHA256": runtime_build_sha256,
        "MODEL_MANIFEST_SHA256": manifest_sha256,
        "MODEL_MANIFEST_JSON": json.dumps(manifest, sort_keys=True, separators=(",", ":")),
        "PYTHONPATH": str(runtime_root / "py") + os.pathsep + env.get("PYTHONPATH", ""),
    })
    process = subprocess.Popen(
        [python_executable, str(adapter), str(port)], cwd=REPO_ROOT, env=env,
        stdout=logfile, stderr=subprocess.STDOUT,
    )
    return process, signer


def signed_identity_fixture() -> dict[str, str]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
    ).decode()
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    issuer = "https://identity.e2e.invalid"

    def issue(audience: str, subject: str, tenant: str, roles: list[str], scopes: list[str]) -> str:
        return jwt.encode({
            "iss": issuer, "aud": audience, "sub": subject, "tenant_id": tenant,
            "roles": roles, "scopes": scopes,
            "iat": datetime.now(timezone.utc), "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        }, private_pem, algorithm="RS256")

    atlas_agent_run_token = secrets.token_urlsafe(32)
    atlas_agent_read_token = secrets.token_urlsafe(32)
    atlas_other_tenant_token = secrets.token_urlsafe(32)
    atlas_access_policy = {
        "version": 2,
        "principals": {
            "service-agent-runner": {
                "token": atlas_agent_run_token,
                "capabilities": ["agent.run", "agent.read"],
                "tenant_id": "tenant-e2e",
            },
            "service-agent-reader": {
                "token": atlas_agent_read_token,
                "capabilities": ["agent.read"],
                "tenant_id": "tenant-e2e",
            },
            "service-other-tenant": {
                "token": atlas_other_tenant_token,
                "capabilities": ["agent.read"],
                "tenant_id": "tenant-other",
            },
        },
    }

    return {
        "public_key": public_pem,
        "issuer": issuer,
        "roofline_audience": "rooflineos-e2e",
        "operator_token": issue("rooflineos-e2e", "user:e2e-operator", "tenant-e2e", ["operator"],
                                 ["mission:compile", "mission:read", "mission:verify", "task-eval:run"]),
        "other_roofline_tenant_token": issue("rooflineos-e2e", "user:other-operator", "tenant-other", ["operator"],
                                             ["mission:compile", "mission:read", "mission:verify", "task-eval:run"]),
        "agent_audience": "agentos-e2e",
        "agent_run_token": issue("agentos-e2e", "service:rooflineos-e2e", "tenant-e2e", ["agent_service"], ["agent:run", "agent:read", "atlas:evidence:read", "atlas:feedback:propose"]),
        "agent_read_token": issue("agentos-e2e", "service:rooflineos-e2e", "tenant-e2e", ["agent_service"], ["agent:read", "atlas:feedback:read"]),
        "other_tenant_token": issue("agentos-e2e", "service:other-tenant", "tenant-other", ["agent_service"], ["agent:run", "agent:read", "atlas:feedback:read"]),
        "curator_token": issue("agentos-e2e", "user:e2e-curator", "tenant-e2e", ["atlas_curator"], ["atlas:feedback:review:read", "atlas:feedback:review:record"]),
        "other_curator_token": issue("agentos-e2e", "user:other-curator", "tenant-other", ["atlas_curator"], ["atlas:feedback:review:read"]),
        "atlas_agent_run_token": atlas_agent_run_token,
        "atlas_agent_read_token": atlas_agent_read_token,
        "atlas_other_tenant_token": atlas_other_tenant_token,
        "atlas_access_policy_json": json.dumps(atlas_access_policy, separators=(",", ":")),
    }


def signed_report_fixture() -> dict[str, str]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
    ).decode()
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    return {"private_key": private_pem, "public_key": public_pem, "key_id": "rooflineos-e2e-report-1",
            "issuer": "https://rooflineos-reports.e2e.invalid", "audience": "atlas-agentos-report-e2e"}


def signed_target_fixture() -> dict[str, str]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
    ).decode()
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    return {"private_key": private_pem, "public_key": public_pem,
            "key_id": "synthetic-target-e2e-1", "target_id": "synthetic-cross-repo-target"}


def stop_service(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def host_cpu_observation() -> dict[str, str | int | None]:
    """Read a small operator-supplied CPU summary without claiming host attestation."""
    fields: dict[str, str] = {}
    try:
        result = subprocess.run(["lscpu", "-J"], check=True, capture_output=True, text=True, timeout=3)
        for item in json.loads(result.stdout).get("lscpu", []):
            key = str(item.get("field", "")).strip().rstrip(":")
            if key in {"Architecture", "CPU(s)", "On-line CPU(s) list", "Model name", "Hypervisor vendor", "Virtualization type"}:
                fields[key] = str(item.get("data", ""))
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return {
        "evidence_class": "operator_supplied",
        "architecture": fields.get("Architecture"),
        "processor_label": fields.get("Model name"),
        "exposed_cpu_count": os.cpu_count(),
        "hypervisor_vendor": fields.get("Hypervisor vendor"),
        "virtualization_type": fields.get("Virtualization type"),
        "cpu_identity_verified": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--operator-report", type=Path, help="Import a previously measured task report as operator-supplied evidence")
    parser.add_argument("--operator-suite", type=Path, help="Mission-pinned suite corresponding to --operator-report")
    parser.add_argument("--attested-qwen-model", type=Path, help="Run a pinned local Qwen GGUF behind a challenge-bound v2 target manifest signer")
    parser.add_argument("--evidence-dir", type=Path, help="Persist a reviewable evidence bundle (requires --attested-qwen-model)")
    args = parser.parse_args(argv)
    if not REPO_ROOT.is_relative_to(PAIR_ROOT) or not ATLAS_ROOT.is_relative_to(PAIR_ROOT) or REPO_ROOT == ATLAS_ROOT:
        raise RuntimeError("RooflineOS and Frontier Signal Atlas must share a paired checkout root")
    if bool(args.operator_report) != bool(args.operator_suite):
        parser.error("--operator-report and --operator-suite must be supplied together")
    if args.attested_qwen_model and args.operator_report:
        parser.error("--attested-qwen-model runs a fresh target evaluation and cannot be combined with --operator-report")
    if args.evidence_dir and not args.attested_qwen_model:
        parser.error("--evidence-dir requires --attested-qwen-model")
    if args.evidence_dir and args.evidence_dir.exists() and any(args.evidence_dir.iterdir()):
        parser.error("--evidence-dir must be new or empty")
    imported_report = json.loads(args.operator_report.read_text()) if args.operator_report else None
    imported_suite = json.loads(args.operator_suite.read_text()) if args.operator_suite else None
    if imported_report is not None:
        suite_digest = hashlib.sha256(
            json.dumps(imported_suite, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest()
        if (imported_report.get("suite_sha256") != suite_digest
                or imported_report.get("task_evaluation_ref") != imported_suite.get("suite_id")
                or len(imported_report.get("results", [])) != len(imported_suite.get("cases", []))
                or imported_report.get("target_identity_verified") is not False
                or imported_report.get("claims_allowed") is not False):
            raise RuntimeError("Imported task report does not match its pinned suite or conservative evidence boundary")
    if not (ATLAS_BACKEND / "app/main.py").is_file():
        raise SystemExit(f"Frontier Signal Atlas checkout is missing: {ATLAS_BACKEND}")
    for version in ("v1", "v2", "v3"):
        contract_rel = Path("contracts/target-response-attestation") / version
        for relative in ("README.md", "schema.json", "fixtures/valid-claims.json", "fixtures/invalid-unsupported-version.json"):
            roofline_file = REPO_ROOT / contract_rel / relative
            atlas_file = ATLAS_ROOT / contract_rel / relative
            if not roofline_file.is_file() or not atlas_file.is_file() or not filecmp.cmp(roofline_file, atlas_file, shallow=False):
                raise RuntimeError(f"Paired target-response-attestation {version} contract differs or is missing: {relative}")

    roofline_revision = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()
    atlas_revision = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ATLAS_ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()

    atlas_port, roofline_port, target_port = free_port(), free_port(), free_port()
    while roofline_port in {atlas_port, target_port}:
        roofline_port = free_port()
    while target_port in {atlas_port, roofline_port}:
        target_port = free_port()
    atlas_process = roofline_process = target_process = None
    identity = signed_identity_fixture()
    report_signer = signed_report_fixture()
    with tempfile.TemporaryDirectory(prefix="platform-cross-repo-") as tmp:
        tmp_path = Path(tmp)
        atlas_log = (tmp_path / "atlas.log").open("w+b")
        roofline_log = (tmp_path / "roofline.log").open("w+b")
        target_log = (tmp_path / "target.log").open("w+b")
        try:
            if args.attested_qwen_model:
                target_process, target_signer = start_attested_qwen_target(
                    target_port, os.environ.get("ROOFLINE_PYTHON", sys.executable), target_log,
                    args.attested_qwen_model.resolve(),
                )
            else:
                target_process, target_signer = start_mock_target(
                    target_port, os.environ.get("ROOFLINE_PYTHON", sys.executable), target_log,
                )
            wait_healthy(target_process, target_log, f"http://127.0.0.1:{target_port}/health")
            target_trust_entry = {
                "public_key_pem": target_signer["public_key"],
                "target_id": target_signer["target_id"],
                "allowed_tenant_ids": ["tenant-e2e"],
                "allowed_origins": [f"http://127.0.0.1:{target_port}"],
                "allowed_model_ids": ([target_signer["model_id"]] if args.attested_qwen_model else [
                    "synthetic-openai-compatible-model", "synthetic-primary-model", "synthetic-fallback-model",
                ]),
                "model_manifest_allowlist": ([{
                    "model_id": target_signer["model_id"],
                    "model_artifact_sha256": target_signer["model_artifact_sha256"],
                    "runtime_build_sha256": target_signer["runtime_build_sha256"],
                    "model_manifest_sha256": target_signer["model_manifest_sha256"],
                }] if args.attested_qwen_model else [{
                    "selected_candidate_id": "candidate-primary",
                    "route_plan_sha256": "4" * 64,
                    "model_id": "synthetic-primary-model",
                    "model_artifact_sha256": "1" * 64,
                    "runtime_build_sha256": "2" * 64,
                    "model_manifest_sha256": "3" * 64,
                }, {
                    "selected_candidate_id": "candidate-fallback",
                    "route_plan_sha256": "4" * 64,
                    "model_id": "synthetic-fallback-model",
                    "model_artifact_sha256": "5" * 64,
                    "runtime_build_sha256": "2" * 64,
                    "model_manifest_sha256": "3" * 64,
                }]),
                "not_before": int(time.time()) - 3600,
                "not_after": int(time.time()) + 3600,
            }
            target_trust_policy = {target_signer["key_id"]: target_trust_entry}
            atlas_process = start_service(
                ATLAS_BACKEND, atlas_port, os.environ.get("ATLAS_PYTHON", sys.executable),
                {
                    "DATABASE_URL": f"sqlite:///{tmp_path / 'atlas.db' }",
                    "REPOS_ROOT": str(PAIR_ROOT),
                    "PLATFORM_ENVIRONMENT": "test",
                    "PLATFORM_AUTH_ISSUER": identity["issuer"],
                    "PLATFORM_AUTH_AUDIENCE": identity["agent_audience"],
                    "PLATFORM_AUTH_PUBLIC_KEY_PEM": identity["public_key"],
                    "ATLAS_ACCESS_POLICY_JSON": identity["atlas_access_policy_json"],
                    "PLATFORM_AUTH_SERVICE_POLICIES_JSON": json.dumps({
                        "service:rooflineos-e2e": {
                            "roles": ["agent_service"],
                            "scopes": ["agent:run", "agent:read", "atlas:evidence:read", "atlas:feedback:propose", "atlas:feedback:read"],
                        },
                        "service:other-tenant": {
                            "roles": ["agent_service"],
                            "scopes": ["agent:run", "agent:read", "atlas:feedback:read"],
                        },
                    }, separators=(",", ":")),
                    "ROOFLINEOS_REPORT_ISSUER": report_signer["issuer"],
                    "ROOFLINEOS_REPORT_AUDIENCE": report_signer["audience"],
                    "ROOFLINEOS_REPORT_PUBLIC_KEYS_JSON": json.dumps(
                        {report_signer["key_id"]: report_signer["public_key"]}, separators=(",", ":"),
                    ),
                    "ATLAS_TARGET_ATTESTATION_TRUST_JSON": json.dumps(target_trust_policy, separators=(",", ":")),
                },
                atlas_log,
            )
            wait_healthy(atlas_process, atlas_log, f"http://127.0.0.1:{atlas_port}/api/v1/health")
            roofline_process = start_service(
                ROOFLINE_BACKEND, roofline_port, os.environ.get("ROOFLINE_PYTHON", sys.executable),
                {
                    "ROOFLINE_DB_PATH": str(tmp_path / "roofline.db"),
                    "FRONTIER_SIGNAL_ATLAS_ROOT": str(ATLAS_ROOT),
                    "ROOFLINEOS_REVISION": roofline_revision,
                    "ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS": f"http://127.0.0.1:{target_port}",
                    "ROOFLINE_TASK_EVALUATION_API_KEY": "synthetic-cross-repo-test-key",
                    "ROOFLINEOS_REPORT_SIGNING_PRIVATE_KEY_PEM": report_signer["private_key"],
                    "ROOFLINEOS_REPORT_SIGNING_KEY_ID": report_signer["key_id"],
                    "ROOFLINEOS_REPORT_ISSUER": report_signer["issuer"],
                    "ROOFLINEOS_REPORT_AUDIENCE": report_signer["audience"],
                    "ROOFLINEOS_TARGET_ATTESTATION_VERSION": "2" if args.attested_qwen_model else "3",
                    "PLATFORM_ENVIRONMENT": "test",
                    "PLATFORM_AUTH_ISSUER": identity["issuer"],
                    "PLATFORM_AUTH_AUDIENCE": identity["roofline_audience"],
                    "PLATFORM_AUTH_PUBLIC_KEY_PEM": identity["public_key"],
                },
                roofline_log,
            )
            wait_healthy(roofline_process, roofline_log, f"http://127.0.0.1:{roofline_port}/api/v1/health")

            status, themes = http_json(f"http://127.0.0.1:{atlas_port}/api/v1/atlas/themes")
            if status != 200 or not themes:
                raise RuntimeError(f"Atlas theme listing failed: HTTP {status} {themes}")
            evidence = None
            for theme in themes:
                status, candidate = http_json(
                    f"http://127.0.0.1:{atlas_port}/api/v1/atlas/contracts/evidence-bundles/{theme['id']}",
                    headers={"Authorization": f"Bearer {identity['agent_run_token']}"},
                )
                if status == 200:
                    evidence = candidate
                    break
            if evidence is None:
                raise RuntimeError("Atlas has no source-pinned MML packet accepted by the EvidenceBundle adapter")
            source_ref = evidence.get("sources", [{}])[0].get("source_ref", "")
            if not source_ref.startswith(f"{ATLAS_ROOT.name}/mml/"):
                raise RuntimeError(
                    f"Atlas evidence source {source_ref!r} did not come from the selected sibling checkout"
                )

            task_suite = imported_suite or (
                json.loads((REPO_ROOT / "platform/experiments/serving-triage-preregistered-2026-12-04/task-suite.json").read_text())
                if args.attested_qwen_model else {
                    "suite_id": "eval-suite:cross-repo-smoke-v1",
                    "version": "1.0.0",
                    "cases": [
                        {"case_id": f"case-{index}", "prompt": f"case-{index}", "expected_substrings": ["synthetic-eval-ok"]}
                        for index in range(10)
                    ],
                }
            )
            task_suite_sha256 = hashlib.sha256(
                json.dumps(task_suite, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            ).hexdigest()

            mission = {
                "contract_type": "MissionSpec", "contract_version": "1.0.0", "id": "mission:cross-repo-smoke",
                "created_at": "2026-12-03T00:00:00Z",
                "producer": {
                    "system": "signal_desk", "version": "cross-repo-smoke-1",
                    "repository": "https://github.com/mehtama1234/frontier-signal-atlas", "revision": "unknown",
                },
                "title": ("Operator-imported local Qwen diagnostic and held serving-plan review" if imported_report
                          else "Locally attested Qwen runtime and held serving-plan review" if args.attested_qwen_model
                          else "Cross-repository serving plan verification"),
                "outcome": ("Record an operator-imported local CPU task report beside a non-executing simulated serving plan. The report target is not identity- or hardware-matched to the simulated plan; preserve that gap and require human review."
                            if imported_report else "Run a local Qwen CPU endpoint that signs each response and its operator-pinned model/runtime manifest. Preserve the fact that key possession and manifest binding do not attest hardware or independently prove active weights, and that the measured CPU target does not match the simulated H100 PlanBundle; require human review."
                            if args.attested_qwen_model else "Create a traceable, simulated serving plan and independently verify its contract provenance."),
                "decision_owner": "cross-repo-smoke-runner",
                "workload": {
                    "family": "serving",
                    "profile": {
                        "profile_version": "rooflineos.serving.v1", "modality": "llm",
                        "hardware_id": "h100_sxm_80gb", "model_params_b": 1.5 if args.attested_qwen_model else 70,
                        "num_devices": 8, "target_bits": 4, "context_tokens": 32768,
                        "task_evaluation_sha256": task_suite_sha256,
                        "task_evaluation_case_count": 10,
                    },
                    "task_evaluation_ref": task_suite["suite_id"],
                },
                "constraints": [
                    {"name": "task_quality", "operator": "gte", "value": 0.8, "unit": "ratio"},
                    {"name": "ttft_ms", "operator": "lte", "value": 500, "unit": "ms"},
                    {"name": "tpot_ms", "operator": "lte", "value": 35, "unit": "ms"},
                ],
                "evidence_bundle_refs": [evidence["id"]], "risk_class": "analysis",
            }
            if any(claim["claims_allowed"] for claim in evidence["claims"]):
                raise RuntimeError("Smoke path unexpectedly promoted Atlas evidence")

            status, plan = http_json(
                f"http://127.0.0.1:{roofline_port}/api/v1/mission/compile-contract",
                {"mission_spec": mission, "evidence_bundles": [evidence]},
                headers={"Authorization": f"Bearer {identity['operator_token']}"},
            )
            if status != 200:
                raise RuntimeError(f"RooflineOS contract compilation failed: HTTP {status} {plan}")
            if plan["selected_candidate_id"] is not None or not plan["approval_required"]:
                raise RuntimeError("RooflineOS selected a plan or removed its approval requirement")
            other_tenant_status, _ = http_json(
                f"http://127.0.0.1:{roofline_port}/api/v1/mission/contracts/{plan['id']}",
                headers={"Authorization": f"Bearer {identity['other_roofline_tenant_token']}"},
            )
            if other_tenant_status != 404:
                raise RuntimeError(f"RooflineOS contract history leaked across tenants: HTTP {other_tenant_status}")

            review_bundle_url = f"http://127.0.0.1:{roofline_port}/api/v1/mission/contracts/{plan['id']}/export-review-bundle"
            unauth_bundle_status, _, _ = http_bytes(review_bundle_url)
            if unauth_bundle_status != 401:
                raise RuntimeError(f"Review-bundle export should reject anonymous callers: HTTP {unauth_bundle_status}")
            other_bundle_status, _, _ = http_bytes(
                review_bundle_url,
                headers={"Authorization": f"Bearer {identity['other_roofline_tenant_token']}"},
            )
            if other_bundle_status != 404:
                raise RuntimeError(f"Review-bundle export leaked across tenants: HTTP {other_bundle_status}")
            operator_headers = {"Authorization": f"Bearer {identity['operator_token']}"}
            bundle_status, review_bundle, bundle_headers = http_bytes(review_bundle_url, headers=operator_headers)
            repeat_status, repeated_bundle, repeated_headers = http_bytes(review_bundle_url, headers=operator_headers)
            bundle_sha256 = hashlib.sha256(review_bundle).hexdigest()
            bundle_headers = {key.casefold(): value for key, value in bundle_headers.items()}
            repeated_headers = {key.casefold(): value for key, value in repeated_headers.items()}
            if (bundle_status != 200 or repeat_status != 200 or review_bundle != repeated_bundle
                    or bundle_headers.get("x-content-sha256") != bundle_sha256
                    or repeated_headers.get("x-content-sha256") != bundle_sha256):
                raise RuntimeError("Contract review bundle was not a byte-for-byte reproducible tenant-scoped export")
            with zipfile.ZipFile(io.BytesIO(review_bundle)) as archive:
                names = archive.namelist()
                if names != sorted(names) or "launch.sh" in names or "package-manifest.json" not in names:
                    raise RuntimeError("Review bundle contains unexpected ordering or executable deployment material")
                manifest = json.loads(archive.read("package-manifest.json"))
                if set(names).difference({"package-manifest.json"}) != set(manifest.get("contents_sha256", {})):
                    raise RuntimeError("Review bundle manifest does not cover every packaged content file")
                for path, digest in manifest.get("contents_sha256", {}).items():
                    if path not in names or hashlib.sha256(archive.read(path)).hexdigest() != digest:
                        raise RuntimeError(f"Review bundle manifest digest mismatch for {path}")
                if (archive.read("mission-spec.json") != json.dumps(mission, sort_keys=True, separators=(",", ":")).encode()
                        or archive.read("plan-bundle.json") != json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()):
                    raise RuntimeError("Review bundle did not preserve the exact MissionSpec and PlanBundle")
                packed_evidence = [path for path in names if path.startswith("evidence/") and path.endswith(".json")]
                if (len(packed_evidence) != len(mission["evidence_bundle_refs"])
                        or manifest.get("lineage", {}).get("mission_id") != mission["id"]
                        or manifest.get("lineage", {}).get("plan_id") != plan["id"]
                        or manifest.get("authority") != {
                            "claims_allowed": False, "execution_authorized": False,
                            "deployment_authorized": False, "production_writes_authorized": False,
                        }
                        or manifest.get("provenance", {}).get("evidence_class") != "simulated"):
                    raise RuntimeError("Review package lost its evidence lineage or conservative authority boundary")

            candidate = next((item for item in plan["candidates"]
                              if item["components"][0]["hardware_id"] == mission["workload"]["profile"]["hardware_id"]
                              and item["components"][0]["simulated_feasible"]), None)
            if candidate is None:
                candidate = next(item for item in plan["candidates"] if item["components"][0]["simulated_feasible"])
            if imported_report is None:
                task_run_request = {
                    "candidate_id": candidate["candidate_id"],
                    "idempotency_key": "cross-repo-bounded-task-run-v1",
                    "suite": task_suite,
                    "target_url": f"http://127.0.0.1:{target_port}",
                    "target_id": target_signer["target_id"],
                    "model_id": target_signer.get("model_id", "synthetic-openai-compatible-model"),
                }
                task_run_path = "run-task-evaluation"
            else:
                task_run_request = {
                    "candidate_id": candidate["candidate_id"],
                    "idempotency_key": "cross-repo-preregistered-qwen-import-v1",
                    "task_evaluation_ref": imported_report["task_evaluation_ref"],
                    "suite_sha256": imported_report["suite_sha256"],
                    "target_id": imported_report["target_id"],
                    "evaluator_revision": imported_report["evaluator_revision"],
                    "results": imported_report["results"],
                    "model_id": imported_report["model_id"],
                    "target_origin": imported_report["target_origin"],
                    "target_challenge": imported_report["target_challenge"],
                    "transcript_sha256": imported_report["transcript_sha256"],
                    "telemetry_mode": imported_report["telemetry_mode"],
                    "evaluation_wall_time_seconds": imported_report["wall_time_seconds"],
                }
                task_run_path = "import-task-evaluation"
            task_run_url = f"http://127.0.0.1:{roofline_port}/api/v1/mission/contracts/{plan['id']}/{task_run_path}"
            unauthenticated_status, _ = http_json(task_run_url, task_run_request)
            if unauthenticated_status != 401:
                raise RuntimeError(f"Task-evaluation request should reject an anonymous caller: HTTP {unauthenticated_status}")
            status, task_evaluation_run = http_json(
                task_run_url,
                task_run_request,
                headers={"Authorization": f"Bearer {identity['operator_token']}"},
                timeout=120 if args.attested_qwen_model else 60,
            )
            score = (task_evaluation_run.get("execution", {}).get("score") if imported_report is None
                     else task_evaluation_run.get("experiment_run", {}).get("extensions", {}).get("rooflineos", {}).get("task_score"))
            expected_score = (imported_report["score"] if imported_report is not None else
                              0.8 if args.attested_qwen_model else 0.9)
            if status != 200 or score != expected_score:
                raise RuntimeError(f"RooflineOS task evaluation/import failed: HTTP {status} {task_evaluation_run}")
            task_extension = task_evaluation_run["experiment_run"]["extensions"]["rooflineos"]
            expected_origin = "operator_import" if imported_report is not None else "rooflineos_task_evaluator"
            expected_import_flag = imported_report is not None
            if (task_extension.get("report_origin") != expected_origin
                    or task_extension.get("report_origin_verified") is not False
                    or task_extension.get("operator_supplied_report") is not expected_import_flag
                    or not task_extension.get("report_attestation")):
                raise RuntimeError("RooflineOS report origin is not accurately distinguished from verification status")
            operator_auth = task_extension["operator_authentication"]
            if (operator_auth.get("subject") != "user:e2e-operator"
                    or operator_auth.get("tenant_id") != "tenant-e2e"
                    or operator_auth.get("signed_subject_claim_verified") is not True
                    or operator_auth.get("individual_identity_verified") is not False
                    or operator_auth.get("tenant_isolation_enforced") is not False):
                raise RuntimeError("Task evaluation did not record signed identity and the unimplemented tenant-isolation boundary")
            report = task_evaluation_run["experiment_run"]["extensions"]["rooflineos"]["operator_report"]
            if imported_report is None:
                if (not report.get("target_challenge")
                        or any("output_sha256" not in item or "request_sha256" not in item or "target_attestation" not in item for item in report["results"])):
                    raise RuntimeError("Task-evaluation results did not retain challenge-bound request, response, and target signatures")
            elif (task_extension.get("target_identity_verified") is not False
                    or any("output_sha256" not in item or "request_sha256" not in item or "target_attestation" in item for item in report["results"])):
                raise RuntimeError("Imported report incorrectly promoted target identity or added missing endpoint signatures")
            roofline_latency = task_evaluation_run["experiment_run"]["extensions"]["rooflineos"]["latency_summary"]
            roofline_latency_observation = next(item for item in task_evaluation_run["experiment_run"]["observations"] if item.get("metric") == "evaluator_client_round_trip_p95")
            expected_latency_class = "operator_supplied" if imported_report is not None else "measured"
            if roofline_latency["evidence_class"] != expected_latency_class or roofline_latency["sample_count"] != len(task_suite["cases"]) or roofline_latency_observation.get("value") != roofline_latency.get("p95_ms"):
                raise RuntimeError("RooflineOS did not preserve client request-latency provenance and measurement scope")

            agent_runs_url = f"http://127.0.0.1:{atlas_port}/api/v1/departments/runs"
            anon_launch_status, _ = http_json(agent_runs_url, {"blueprint_id": "roofline-plan-review"})
            if anon_launch_status != 401:
                raise RuntimeError(f"AgentOS launch should reject an anonymous caller: HTTP {anon_launch_status}")
            read_only_status, _ = http_json(
                agent_runs_url, {"blueprint_id": "roofline-plan-review"},
                headers={"Authorization": f"Bearer {identity['atlas_agent_read_token']}"},
            )
            if read_only_status != 403:
                raise RuntimeError(f"AgentOS launch should reject a read-only principal: HTTP {read_only_status}")
            status, launch = http_json(
                agent_runs_url,
                {
                    "blueprint_id": "roofline-plan-review",
                    "input_contract": {"mission_spec": mission, "evidence_bundles": [evidence], "plan_bundle": plan, "task_evaluation_run": task_evaluation_run["experiment_run"]},
                    "max_verifier_steps": 7,
                },
                headers={"Authorization": f"Bearer {identity['atlas_agent_run_token']}"},
            )
            if status != 201:
                raise RuntimeError(f"Atlas AgentOS launch failed: HTTP {status} {launch}")
            run_url = f"http://127.0.0.1:{atlas_port}/api/v1/departments/runs/{launch['id']}"
            deadline = time.monotonic() + 15
            agent_headers = {"Authorization": f"Bearer {identity['atlas_agent_run_token']}"}
            feedback_write_headers = {"Authorization": f"Bearer {identity['agent_run_token']}"}
            status, run = http_json(run_url, headers=agent_headers)
            while status == 200 and run.get("status") == "running" and time.monotonic() < deadline:
                time.sleep(0.1)
                status, run = http_json(run_url, headers=agent_headers)
            if status != 200 or run["status"] != "completed":
                raise RuntimeError(f"Atlas AgentOS verifier workflow failed: HTTP {status} {run}")
            other_tenant_headers = {"Authorization": f"Bearer {identity['atlas_other_tenant_token']}"}
            other_status, _ = http_json(run_url, headers=other_tenant_headers)
            if other_status != 404:
                raise RuntimeError(f"AgentOS exposed another tenant's run: HTTP {other_status}")
            summary = run["nodes"][-1]["output_json"]
            if summary.get("execution_authorized") is not False or summary.get("claims_allowed") is not False:
                raise RuntimeError("AgentOS plan review crossed a no-execution/no-claim boundary")
            if summary.get("plan_ref") != plan["id"] or run["total_tokens_used"] != 0:
                raise RuntimeError("AgentOS output lost plan identity or charged non-existent provider tokens")
            contracts = run.get("platform_contracts", [])
            if len(contracts) != 3:
                raise RuntimeError("AgentOS did not persist its execution, experiment, and decision contracts")
            by_type = {item.get("contract_type"): item for item in contracts}
            execution_record = by_type.get("ExecutionPlan", {})
            execution = execution_record.get("contract", {})
            experiment = by_type.get("ExperimentRun", {}).get("contract", {})
            receipt = by_type.get("DecisionReceipt", {}).get("contract", {})
            execution_digest = hashlib.sha256(
                json.dumps(execution, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            ).hexdigest()
            execution_budgets = {item["resource"]: item for item in execution.get("budgets", [])}
            wall_time_budgets = [item for item in execution.get("budgets", []) if item.get("resource") == "wall_time"]
            mission_digest = hashlib.sha256(
                json.dumps(mission, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            ).hexdigest()
            plan_digest = hashlib.sha256(
                json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            ).hexdigest()
            if execution_record.get("sha256") != execution_digest:
                raise RuntimeError("ExecutionPlan content hash does not match its persisted contract")
            if execution.get("mission_ref") != mission["id"] or execution.get("plan_ref") != plan["id"]:
                raise RuntimeError("ExecutionPlan lost its MissionSpec or PlanBundle identity")
            if execution.get("mission_sha256") != mission_digest or execution.get("plan_sha256") != plan_digest:
                raise RuntimeError("ExecutionPlan mission or plan digest does not match its immutable inputs")
            if execution.get("scope") != "contract_verification_only" or execution.get("execution_authorized") is not False:
                raise RuntimeError("ExecutionPlan widened the read-only review scope")
            if execution_budgets.get("provider_calls", {}).get("value") != 0 or execution_budgets.get("external_writes", {}).get("value") != 0:
                raise RuntimeError("ExecutionPlan permits provider calls or external writes")
            if (execution_budgets.get("input_size", {}).get("value") != 1024 * 1024
                    or execution_budgets.get("verifier_steps", {}).get("value") != 7
                    or not any(item.get("value") == 10 and item.get("scope") == "per_advance" for item in wall_time_budgets)
                    or not any(item.get("value") == 120 and item.get("scope") == "cumulative_active_per_run" for item in wall_time_budgets)):
                raise RuntimeError("ExecutionPlan does not carry the configured input, step, and time ceilings")
            if experiment.get("extensions", {}).get("agentos", {}).get("execution_plan_sha256") != execution_digest:
                raise RuntimeError("ExperimentRun does not link to its exact ExecutionPlan")
            if experiment.get("status") != "passed" or experiment.get("extensions", {}).get("agentos", {}).get("execution_scope") != "contract_verification_only":
                raise RuntimeError("AgentOS ExperimentRun does not accurately scope the completed verification")
            agentos_evidence = experiment.get("extensions", {}).get("agentos", {})
            expected_origin = "operator_import" if imported_report is not None else "rooflineos_task_evaluator"
            expected_target_attested = imported_report is None
            source_task_evaluation = agentos_evidence.get("source_task_evaluation", {})
            target_attestation = source_task_evaluation.get("target_attestation", {})
            if (source_task_evaluation.get("report_origin") != expected_origin
                    or source_task_evaluation.get("report_signature_verified") is not True
                    or target_attestation.get("verified") is not expected_target_attested
                    or agentos_evidence.get("model_identity_verified") is not False
                    or agentos_evidence.get("hardware_attested") is not False
                    or agentos_evidence.get("target_identity_verified") is not False):
                raise RuntimeError("AgentOS report and target provenance state differs from the imported evidence boundary")
            if source_task_evaluation.get("claims_allowed") is not False or source_task_evaluation.get("execution_authorized") is not False:
                raise RuntimeError("AgentOS imported task evaluation gained claims or execution authority")
            if imported_report is None and (target_attestation.get("protocol_version") != (2 if args.attested_qwen_model else 3)
                    or target_attestation.get("model_manifest_attestation", {}).get("verified") is not True):
                raise RuntimeError("Synthetic target manifest attestation did not verify")
            if imported_report is None and not args.attested_qwen_model and (
                    len(target_attestation.get("candidate_manifests", [])) != 2
                    or target_attestation.get("route_plan_sha256") != "4" * 64):
                raise RuntimeError("Adaptive target route did not verify both candidate manifests under one route plan")
            if imported_report is not None and (target_attestation.get("model_manifest_attestation", {}).get("verified") is True
                    or source_task_evaluation.get("report_origin") != "operator_import"):
                raise RuntimeError("Imported local report acquired an unsupported target or model claim")
            if receipt.get("decision") != "hold" or receipt.get("claims_allowed") is not False or receipt.get("approvals") != []:
                raise RuntimeError("AgentOS DecisionReceipt promoted claims or authorized a decision")
            if receipt.get("gate_status") not in {"human_review_required", "incomplete"}:
                raise RuntimeError("AgentOS receipt did not preserve the imported report's human review requirement")

            feedback_url = f"http://127.0.0.1:{atlas_port}/api/v1/platform/feedback/runs/{launch['id']}/proposals"
            read_only_proposal_status, read_only_proposal_body = http_json(
                feedback_url, method="POST", headers={"Authorization": f"Bearer {identity['agent_read_token']}"},
            )
            if read_only_proposal_status != 403:
                raise RuntimeError(f"Read-only AgentOS service should not submit feedback: HTTP {read_only_proposal_status} {read_only_proposal_body}")
            proposal_status, feedback_proposal = http_json(
                feedback_url, method="POST", headers=feedback_write_headers,
            )
            if proposal_status != 201:
                raise RuntimeError(f"Atlas did not accept the held AgentOS receipt for review: HTTP {proposal_status} {feedback_proposal}")
            proposal = feedback_proposal.get("proposal", {})
            if (proposal.get("status") != "draft_awaiting_meaning_review"
                    or proposal.get("review_required") is not True
                    or proposal.get("reviewed_by") is not None
                    or proposal.get("claims_allowed") is not False
                    or proposal.get("atlas_promotion_authorized") is not False):
                raise RuntimeError("Atlas feedback proposal bypassed human review or claims controls")
            if proposal.get("source", {}).get("agentos_run_id") != launch["id"]:
                raise RuntimeError("Atlas feedback proposal lost its AgentOS run provenance")
            source_refs = proposal.get("source", {}).get("source_refs", [])
            if not any(
                source.get("source_ref", "").startswith(f"{ATLAS_ROOT.name}/mml/")
                and source.get("source_sha256") == evidence["sources"][0]["sha256"]
                and source.get("revision_kind") == evidence["sources"][0].get("revision_kind")
                for source in source_refs
            ):
                raise RuntimeError("Atlas feedback proposal did not preserve an inspectable, source-pinned Atlas document")
            repeated_status, repeated_proposal = http_json(
                feedback_url, method="POST", headers=feedback_write_headers,
            )
            if repeated_status != 201 or repeated_proposal.get("id") != feedback_proposal.get("id"):
                raise RuntimeError("Atlas feedback proposal retry was not idempotent")
            read_proposal_status, read_proposal = http_json(
                f"http://127.0.0.1:{atlas_port}/api/v1/platform/feedback/proposals/{feedback_proposal['id']}",
                headers={"Authorization": f"Bearer {identity['agent_read_token']}"},
            )
            if read_proposal_status != 200 or read_proposal != feedback_proposal:
                raise RuntimeError("Atlas feedback proposal could not be read back under its tenant scope")
            other_proposal_status, _ = http_json(
                f"http://127.0.0.1:{atlas_port}/api/v1/platform/feedback/proposals/{feedback_proposal['id']}",
                headers={"Authorization": f"Bearer {identity['other_tenant_token']}"},
            )
            if other_proposal_status != 404:
                raise RuntimeError(f"Atlas exposed a feedback proposal to another tenant: HTTP {other_proposal_status}")
            feedback_queue_url = f"http://127.0.0.1:{atlas_port}/api/v1/platform/feedback/proposals"
            curator_headers = {"Authorization": f"Bearer {identity['curator_token']}"}
            curator_queue_status, curator_queue = http_json(feedback_queue_url, headers=curator_headers)
            if (curator_queue_status != 200 or len(curator_queue) != 1
                    or curator_queue[0].get("proposal", {}).get("id") != feedback_proposal["id"]
                    or curator_queue[0].get("review") is not None):
                raise RuntimeError(f"Atlas curator queue did not return the unreviewed tenant proposal: HTTP {curator_queue_status} {curator_queue}")
            review_url = f"{feedback_queue_url}/{feedback_proposal['id']}/reviews"
            review_status, feedback_review = http_json(review_url, {
                "decision": "accept",
                "rationale": "Reviewed the pinned source hash, contract digests, and held decision. Accept for research follow-up only.",
                "proposal_sha256": feedback_proposal["proposal_sha256"],
            }, method="POST", headers=curator_headers)
            review = feedback_review.get("review", {})
            if (review_status != 201 or review.get("decision") != "accept"
                    or review.get("reviewed_by") != "user:e2e-curator"
                    or review.get("claims_allowed") is not False
                    or review.get("atlas_promotion_authorized") is not False):
                raise RuntimeError(f"Atlas curator review changed authority or failed to record: HTTP {review_status} {feedback_review}")
            stale_review_status, _ = http_json(review_url, {
                "decision": "reject", "rationale": "A second decision must not overwrite the first.",
                "proposal_sha256": feedback_proposal["proposal_sha256"],
            }, method="POST", headers=curator_headers)
            if stale_review_status != 409:
                raise RuntimeError(f"Atlas allowed a second decision to replace an immutable review: HTTP {stale_review_status}")
            final_queue_status, final_queue = http_json(feedback_queue_url, headers=curator_headers)
            if (final_queue_status != 200 or len(final_queue) != 1
                    or final_queue[0].get("review", {}).get("id") != review.get("id")):
                raise RuntimeError(f"Atlas curator decision did not persist in its review queue: HTTP {final_queue_status} {final_queue}")
            other_queue_status, other_queue = http_json(
                feedback_queue_url, headers={"Authorization": f"Bearer {identity['other_curator_token']}"},
            )
            if other_queue_status != 200 or other_queue != []:
                raise RuntimeError(f"Atlas curator queue exposed another tenant's proposals: HTTP {other_queue_status} {other_queue}")
            task_quality = next(item for item in experiment.get("observations", []) if item.get("metric") == "task_quality")
            if task_quality.get("value") != score or task_quality.get("evidence_class") != "operator_supplied":
                raise RuntimeError("AgentOS did not preserve the operator-supplied task score and evidence class")
            client_latency = next(item for item in experiment.get("observations", []) if item.get("metric") == "evaluator_client_round_trip_p95")
            if client_latency.get("value") != roofline_latency.get("p95_ms") or client_latency.get("evidence_class") != roofline_latency.get("evidence_class"):
                raise RuntimeError("AgentOS changed the request timing value or evidence class")
            preserved_latency = experiment.get("extensions", {}).get("agentos", {}).get("client_latency_summary", {})
            expected_source_class = "operator_supplied" if imported_report is not None else "measured"
            if preserved_latency.get("source_evidence_class") != expected_source_class or preserved_latency.get("evidence_class") != expected_source_class:
                raise RuntimeError("AgentOS changed the source latency evidence class")
            target_metrics = [item for item in experiment.get("observations", []) if item.get("metric") in {"ttft", "tpot", "goodput", "target_hardware_telemetry"}]
            if any(item.get("evidence_class") != "unavailable" for item in target_metrics):
                raise RuntimeError("Evaluator-side round-trip time was promoted to target SLO or hardware telemetry")

            original_events = json.loads(json.dumps(run.get("events", [])))
            status, replay = http_json(run_url + "/replay", method="POST", headers=agent_headers)
            if status != 201:
                raise RuntimeError(f"AgentOS could not replay its validated plan snapshot: HTTP {status} {replay}")
            replay_url = f"http://127.0.0.1:{atlas_port}/api/v1/departments/runs/{replay['id']}"
            status, replay_run = http_json(replay_url, headers=agent_headers)
            replay_deadline = time.monotonic() + 15
            while status == 200 and replay_run.get("status") == "running" and time.monotonic() < replay_deadline:
                time.sleep(0.1)
                status, replay_run = http_json(replay_url, headers=agent_headers)
            replay_link = next((e for e in replay_run.get("events", []) if e.get("event_type") == "replay_of"), {})
            if status != 200 or replay_run.get("status") != "completed":
                raise RuntimeError(f"AgentOS replay did not complete: HTTP {status} {replay_run}")
            if replay_link.get("source_run_id") != launch["id"] or replay_link.get("input_sha256") != replay["input_sha256"]:
                raise RuntimeError("AgentOS replay lost its original-run or frozen-input provenance")
            if replay_run["nodes"][-1]["output_json"] != summary:
                raise RuntimeError("AgentOS deterministic replay changed the verifier result")
            status, original_after = http_json(run_url, headers=agent_headers)
            if original_after.get("events") != original_events:
                raise RuntimeError("AgentOS replay modified original run history")

            if args.evidence_dir:
                evidence_dir = args.evidence_dir.resolve()
                evidence_dir.mkdir(parents=True, exist_ok=True)
                report = task_evaluation_run["experiment_run"]["extensions"]["rooflineos"]["operator_report"]
                evidence_files = {
                    "mission-spec.json": mission,
                    "plan-bundle.json": plan,
                    "evidence-bundle.json": evidence,
                    "roofline-task-experiment-run.json": task_evaluation_run["experiment_run"],
                    "roofline-task-decision-receipt.json": task_evaluation_run["decision_receipt"],
                    "target-task-report.json": report,
                    "atlas-execution-plan.json": execution,
                    "atlas-experiment-run.json": experiment,
                    "atlas-decision-receipt.json": receipt,
                    "atlas-run-summary.json": summary,
                    "atlas-feedback-proposal.json": feedback_proposal,
                    "atlas-feedback-review.json": feedback_review,
                    "target-trust-policy.json": target_trust_policy,
                    "roofline-report-trust-policy.json": {
                        "issuer": report_signer["issuer"],
                        "audience": report_signer["audience"],
                        "public_keys": {report_signer["key_id"]: report_signer["public_key"]},
                    },
                    "identity-trust-policy.json": {
                        "issuer": identity["issuer"],
                        "roofline_audience": identity["roofline_audience"],
                        "agent_audience": identity["agent_audience"],
                        "public_key_pem": identity["public_key"],
                    },
                }
                for filename, value in evidence_files.items():
                    (evidence_dir / filename).write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
                (evidence_dir / "target-public-key.pem").write_text(target_signer["public_key"])
                file_hashes = {}
                for path in sorted(item for item in evidence_dir.iterdir() if item.is_file()):
                    file_hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
                report_artifact = task_evaluation_run["experiment_run"]["artifacts"][0]
                evidence_manifest = {
                    "evidence_kind": "local_qwen_signed_target_cross_repo_review",
                    "rooflineos_revision": roofline_revision,
                    "atlas_revision": atlas_revision,
                    "target_id": target_signer["target_id"],
                    "target_origin": f"http://127.0.0.1:{target_port}",
                    "model_id": target_signer["model_id"],
                    "model_artifact_sha256": target_signer["model_artifact_sha256"],
                    "runtime_build_sha256": target_signer["runtime_build_sha256"],
                    "model_manifest_sha256": target_signer["model_manifest_sha256"],
                    "runtime_wheel_sha256": target_signer["wheel_sha256"],
                    "target_attestation_protocol_version": 2,
                    "task_evaluation_ref": task_suite["suite_id"],
                    "task_suite_sha256": task_suite_sha256,
                    "host_observation": host_cpu_observation(),
                    "report_artifact_sha256": report_artifact["sha256"],
                    "report_origin": "rooflineos_task_evaluator",
                    "report_origin_verified": True,
                    "task_quality": score,
                    "task_quality_evidence_class": "operator_supplied",
                    "client_latency_summary": roofline_latency,
                    "client_latency_source_evidence_class": roofline_latency["evidence_class"],
                    "atlas_target_endpoint_attested": True,
                    "atlas_model_manifest_attested": True,
                    "active_model_weights_independently_verified": False,
                    "target_identity_verified": False,
                    "hardware_attested": False,
                    "plan_candidate_hardware_id": candidate["components"][0]["hardware_id"],
                    "plan_target_matches_runtime": False,
                    "decision": receipt["decision"],
                    "claims_allowed": receipt["claims_allowed"],
                    "execution_authorized": receipt["extensions"]["agentos"]["execution_authorized"],
                    "verifier_steps": len(run["nodes"]),
                    "replay_run_id": replay["id"],
                    "evidence_file_sha256": file_hashes,
                    "limitations": [
                        "The local target key and trust policy were generated together for this bounded E2E; this demonstrates protocol verification, not externally governed key enrollment.",
                        "The v2 manifest signature pins operator-asserted model/runtime digests; it is not independent proof of active device weights or hardware identity.",
                        "The measured AMD EPYC virtual CPU runtime does not match the simulated H100 PlanBundle candidate; plan-to-target compatibility remains unverified.",
                        "Task quality is operator-supplied, based on the pinned synthetic 10-case suite, and has not received independent human review.",
                    ],
                }
                (evidence_dir / "manifest.json").write_text(json.dumps(evidence_manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n")

            print(f"Atlas source: {evidence['sources'][0]['source_ref']} sha256={evidence['sources'][0]['sha256']}")
            print(f"RooflineOS PlanBundle: {plan['id']} candidates={len(plan['candidates'])}")
            label = ("operator-imported local triage" if imported_report is not None else
                     "locally attested Qwen target" if args.attested_qwen_model else "synthetic task evaluator")
            model_manifest_attested = target_attestation.get("model_manifest_attestation", {}).get("verified") is True
            print(f"RooflineOS {label}: {len(report['results'])} cases score={score} report_attestation_verified=true target_endpoint_attested={str(expected_target_attested).lower()} model_manifest_attested={str(model_manifest_attested).lower()} model_hardware_identity_verified=false report_origin={expected_origin}")
            print(f"Atlas AgentOS run: {run['id']} status={run['status']} verifiers={len(run['nodes'])}")
            print(f"Atlas feedback proposal: {feedback_proposal['id']} status=draft_awaiting_meaning_review; curator_decision={review['decision']}; claims_allowed=false; atlas_promotion_authorized=false")
            print(f"Final state: {summary['plan_review_state']}; replay={replay['id']}; ExperimentRun={experiment['status']}; DecisionReceipt={receipt['decision']}; claims_allowed=false; execution_authorized=false")
            if args.evidence_dir:
                print(f"Evidence bundle: {args.evidence_dir.resolve()}")
            return 0
        finally:
            stop_service(roofline_process)
            stop_service(atlas_process)
            stop_service(target_process)
            atlas_log.close()
            roofline_log.close()
            target_log.close()


if __name__ == "__main__":
    raise SystemExit(main())
