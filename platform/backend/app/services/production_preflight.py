"""Reusable Production Acceptance Preflight Engine for RooflineOS.

Evaluates the shared and family-specific external readiness gates documented in
`vision/acceptance/2026-12-07-family-execution-blockers.md` and
`vision/acceptance/platform-family-acceptance-matrix.md`.

Honesty invariant:
- Never leaks raw secret values or tokens into receipts or ledger rows.
- Always keeps `claims_allowed: False` and `execution_authorized: False`.
- Never marks a local sandbox or unconfigured environment as ready for
  production acceptance.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SUPPORTED_FAMILIES: dict[str, dict[str, Any]] = {
    "serving": {
        "id": "serving",
        "label": "Regime-Aware Serving (LLM / Agentic)",
        "contract_profile": "rooflineos.serving.v1",
        "required_evidence": [
            "Representative workload trace hash",
            "Independently enrolled model, runtime, and target endpoint identity",
            "Named accelerator target matching the compiled plan",
            "Preregistered quality/SLO gates and fixed vs. adaptive concurrency comparison",
        ],
    },
    "precision": {
        "id": "precision",
        "label": "Precision & Outlier Compilation (BitSmith)",
        "contract_profile": "rooflineos.precision.v1",
        "required_evidence": [
            "Full-precision source checkpoint hash and pinned calibration corpus hash",
            "Pinned quantization recipe and compiler revision",
            "Executable baseline/default/selected runs on a named accelerator",
            "Matched task-retention, latency/throughput, and peak-memory results",
        ],
    },
    "edge": {
        "id": "edge",
        "label": "Edge & Robotics (TinyForge / MCU)",
        "contract_profile": "rooflineos.edge.v1",
        "required_evidence": [
            "Named edge board or explicitly identified emulator",
            "Pinned model, compiler, and sensor/control workload",
            "Baseline and candidate runs with deadline/jitter, peak SRAM/flash, and energy data",
            "Safety-review sign-off",
        ],
    },
    "visual": {
        "id": "visual",
        "label": "Realtime Visual & Video (FastGen)",
        "contract_profile": "rooflineos.visual.v1",
        "required_evidence": [
            "Pinned prompt/clip set and perceptual rubric",
            "Named visual model, runtime, and GPU target",
            "Matched baseline/candidate latency and peak VRAM measurements",
            "Blind human perceptual review with disagreement recorded",
        ],
    },
    "training": {
        "id": "training",
        "label": "Cluster Training & Post-Training (ClusterCoPilot)",
        "contract_profile": "rooflineos.training.v1",
        "required_evidence": [
            "Named multi-node cluster topology and framework revision",
            "Pinned model, dataset split, and training/PEFT recipe",
            "Bounded baseline and candidate runs with convergence, step time, memory, and cost/energy",
            "Held-out task quality and checkpoint/restart recovery evidence",
        ],
    },
}


def inspect_host_environment(env: dict[str, str] | None = None) -> dict[str, Any]:
    """Read-only inventory of local host hardware and storage (no secret values)."""
    src = env if env is not None else os.environ
    disk = shutil.disk_usage("/")
    nvidia_present = Path("/dev/nvidia0").exists() or shutil.which("nvidia-smi") is not None
    serial_devices = sorted(str(p) for p in Path("/dev").glob("ttyUSB*")) + sorted(
        str(p) for p in Path("/dev").glob("ttyACM*")
    )
    video_devices = sorted(str(p) for p in Path("/dev").glob("video*"))
    return {
        "platform_environment": src.get("PLATFORM_ENVIRONMENT", "unset"),
        "local_fixture_enabled": src.get("PLATFORM_AUTH_LOCAL_FIXTURE", "").lower() in {"1", "true", "yes"},
        "nvidia_gpu_detected": nvidia_present,
        "edge_serial_devices_count": len(serial_devices),
        "video_devices_count": len(video_devices),
        "disk_free_gb": round(disk.free / (1024**3), 2),
        "cpu_count": os.cpu_count() or 1,
    }


def _is_non_placeholder_url(val: str) -> bool:
    parsed = urlsplit(val.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return False
    host = (parsed.hostname or "").lower()
    if host.endswith(".invalid") or host.endswith(".example") or host in {"example.com", "localhost", "127.0.0.1"}:
        return False
    return True


def _check(
    check_id: str,
    category: str,
    title: str,
    passed: bool,
    detail: str,
    remediation: str,
) -> dict[str, Any]:
    return {
        "id": check_id,
        "category": category,
        "title": title,
        "status": "PASS" if passed else "BLOCKED",
        "passed": passed,
        "detail": detail,
        "remediation": "" if passed else remediation,
    }


def evaluate_production_preflight(
    *,
    family: str = "serving",
    target_ref: str = "",
    workload_ref: str = "",
    artifact_ref: str = "",
    device_ref: str = "",
    rubric_ref: str = "",
    operator_principal: str = "",
    reviewer_principal: str = "",
    rollback_ref: str = "",
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Evaluate all shared + family-specific production acceptance prerequisites."""
    if family not in SUPPORTED_FAMILIES:
        raise ValueError(f"Unsupported workload family '{family}'. Choose from: {', '.join(SUPPORTED_FAMILIES)}")

    src = env if env is not None else os.environ
    inv = inspect_host_environment(src)
    checks: list[dict[str, Any]] = []

    # 1. Shared Control: Real Production IdP / JWKS Auth (fail-closed)
    env_mode = src.get("PLATFORM_ENVIRONMENT", "").strip().lower()
    local_fixture = src.get("PLATFORM_AUTH_LOCAL_FIXTURE", "").strip().lower() in {"1", "true", "yes"}
    issuer = src.get("PLATFORM_AUTH_ISSUER", "").strip()
    audience = src.get("PLATFORM_AUTH_AUDIENCE", "").strip()
    has_key_source = any(
        bool(src.get(k, "").strip())
        for k in ("PLATFORM_AUTH_JWKS_URL", "PLATFORM_AUTH_PUBLIC_KEYS_JSON", "PLATFORM_AUTH_PUBLIC_KEY_PEM")
    )
    idp_ok = env_mode == "production" and not local_fixture and _is_non_placeholder_url(issuer) and bool(audience) and has_key_source
    checks.append(
        _check(
            "shared_identity_provider",
            "shared_governance",
            "External Identity Provider & JWKS/Key Verification",
            idp_ok,
            (
                f"Production auth configured (issuer host={urlsplit(issuer).hostname}, audience={audience})."
                if idp_ok
                else f"Environment is '{env_mode or 'unset'}', local_fixture={local_fixture}, issuer_valid={_is_non_placeholder_url(issuer)}, key_source={has_key_source}."
            ),
            "Set PLATFORM_ENVIRONMENT=production, disable PLATFORM_AUTH_LOCAL_FIXTURE, and configure PLATFORM_AUTH_ISSUER, PLATFORM_AUTH_AUDIENCE, and PLATFORM_AUTH_JWKS_URL (or rotated public keys).",
        )
    )

    # 2. Shared Control: Governed Report Signing Keys
    report_issuer = src.get("ROOFLINEOS_REPORT_ISSUER", "").strip()
    has_report_key = bool(src.get("ROOFLINEOS_REPORT_SIGNING_KEY_PEM", "").strip()) or bool(
        src.get("ROOFLINEOS_REPORT_SIGNING_KEYS_JSON", "").strip()
    )
    signing_ok = _is_non_placeholder_url(report_issuer) and has_report_key
    checks.append(
        _check(
            "shared_report_signing",
            "shared_governance",
            "Governed Report & Target Signing Keys",
            signing_ok,
            (
                f"Governed report signer configured (issuer host={urlsplit(report_issuer).hostname})."
                if signing_ok
                else f"Report issuer valid={_is_non_placeholder_url(report_issuer)}, signing_key_present={has_report_key}."
            ),
            "Provision governed asymmetric signing keys via ROOFLINEOS_REPORT_SIGNING_KEY_PEM (or keyring) and a non-placeholder ROOFLINEOS_REPORT_ISSUER.",
        )
    )

    # 3. Shared Control: Browser Session Origin & CSRF Secret
    session_origin = src.get("ROOFLINEOS_SESSION_ORIGIN", "").strip()
    csrf_secret = src.get("ROOFLINEOS_COMPILE_CSRF_SECRET", "").strip()
    origin_ok = session_origin.startswith("https://") and _is_non_placeholder_url(session_origin) and len(csrf_secret) >= 32
    checks.append(
        _check(
            "shared_csrf_and_origin",
            "shared_governance",
            "HTTPS Origin-Bound Session & CSRF Secret",
            origin_ok,
            (
                f"HTTPS session origin configured ({urlsplit(session_origin).hostname}) with >=32-char CSRF secret."
                if origin_ok
                else f"session_origin_https={session_origin.startswith('https://')}, csrf_secret_len={len(csrf_secret)}."
            ),
            "Configure an HTTPS ROOFLINEOS_SESSION_ORIGIN and a random >=32-char ROOFLINEOS_COMPILE_CSRF_SECRET.",
        )
    )

    # 4. Shared Control: Independent Human Meaning Reviewer
    op = operator_principal.strip()
    rev = reviewer_principal.strip()
    reviewer_ok = bool(rev) and rev.lower() != op.lower() and not rev.lower().startswith(("fixture", "test", "mock"))
    checks.append(
        _check(
            "shared_independent_reviewer",
            "shared_governance",
            "Independent Human Meaning Reviewer Assigned",
            reviewer_ok,
            (
                f"Independent reviewer '{rev}' assigned (distinct from operator '{op or 'unspecified'}')."
                if reviewer_ok
                else "No independent human reviewer principal assigned distinct from the operator."
            ),
            "Assign a real, independent human reviewer principal (distinct from operator) before promoting any receipt or claim.",
        )
    )

    # 5. Shared Control: Auditable Rollback & Kill-Criterion Ref
    rb = rollback_ref.strip()
    rollback_ok = len(rb) >= 8
    checks.append(
        _check(
            "shared_rollback_path",
            "shared_governance",
            "Auditable Rollback & Kill-Criterion Procedure",
            rollback_ok,
            f"Rollback reference pinned: {rb}" if rollback_ok else "No rollback procedure or kill-criterion runbook reference declared.",
            "Declare an explicit rollback reference (e.g., git tag, runbook URI, or router policy snapshot ID) before external execution.",
        )
    )

    # 6. Family-Specific Hardware, Workload & Evidence Controls
    if family == "serving":
        allowed_origins = src.get("ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS", "").strip()
        target_ok = _is_non_placeholder_url(target_ref) and bool(allowed_origins)
        checks.append(
            _check(
                "serving_named_target",
                "family_gate",
                "Allowlisted Named Serving Target Endpoint",
                target_ok,
                (
                    f"Target endpoint declared ({urlsplit(target_ref).hostname}) with allowlist configured."
                    if target_ok
                    else f"target_url_valid={_is_non_placeholder_url(target_ref)}, allowlist_configured={bool(allowed_origins)}."
                ),
                "Provide a real non-localhost target_ref URL and configure ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS.",
            )
        )
        trace_ok = len(workload_ref.strip()) >= 8
        checks.append(
            _check(
                "serving_representative_trace",
                "family_gate",
                "Pinned Representative Workload Trace",
                trace_ok,
                f"Workload trace pinned: {workload_ref.strip()}" if trace_ok else "No representative production workload trace hash/ref supplied.",
                "Pin a representative chat/agent trace URI or SHA-256 digest in workload_ref (synthetic 10-case suites cannot clear serving acceptance).",
            )
        )
    elif family == "precision":
        ckpt_ok = len(artifact_ref.strip()) >= 8 and not artifact_ref.strip().lower().endswith(".gguf")
        checks.append(
            _check(
                "precision_source_checkpoint",
                "family_gate",
                "Full-Precision Source Checkpoint (Non-GGUF)",
                ckpt_ok,
                (
                    f"Source checkpoint pinned: {artifact_ref.strip()}"
                    if ckpt_ok
                    else "Missing full-precision source checkpoint hash/ref (pre-quantized GGUF cannot serve as original-precision baseline)."
                ),
                "Supply a full-precision (FP16/BF16) source checkpoint URI + SHA-256 in artifact_ref.",
            )
        )
        cal_ok = len(workload_ref.strip()) >= 8 and (bool(device_ref.strip()) or inv["nvidia_gpu_detected"])
        checks.append(
            _check(
                "precision_calibration_and_target",
                "family_gate",
                "Calibration Corpus & Target Accelerator/Compiler",
                cal_ok,
                (
                    f"Calibration={workload_ref.strip()}, device={device_ref.strip() or 'local-gpu'}."
                    if cal_ok
                    else f"calibration_pinned={len(workload_ref.strip()) >= 8}, device_declared={bool(device_ref.strip())}, local_gpu={inv['nvidia_gpu_detected']}."
                ),
                "Pin calibration corpus hash in workload_ref and declare a named target accelerator/compiler in device_ref.",
            )
        )
    elif family == "edge":
        board_ok = bool(device_ref.strip()) or inv["edge_serial_devices_count"] > 0
        checks.append(
            _check(
                "edge_named_board",
                "family_gate",
                "Named Edge Board or Explicit Emulator",
                board_ok,
                (
                    f"Edge target declared: {device_ref.strip() or 'attached-serial-device'}."
                    if board_ok
                    else "No named edge board, explicit emulator, or attached /dev/ttyUSB*/ttyACM* hardware detected."
                ),
                "Attach a named MCU/edge board or declare an explicit hardware/emulator target in device_ref.",
            )
        )
        sensor_ok = len(workload_ref.strip()) >= 8
        checks.append(
            _check(
                "edge_sensor_workload",
                "family_gate",
                "Pinned Sensor/Control-Loop Workload",
                sensor_ok,
                f"Sensor/control workload pinned: {workload_ref.strip()}" if sensor_ok else "No pinned sensor or control-loop benchmark workload supplied.",
                "Pin a representative sensor/control-loop trace and deadline budget in workload_ref.",
            )
        )
    elif family == "visual":
        clip_ok = len(workload_ref.strip()) >= 8 and len(rubric_ref.strip()) >= 8
        checks.append(
            _check(
                "visual_clips_and_blind_rubric",
                "family_gate",
                "Pinned Clip Set & Blind Perceptual Review Rubric",
                clip_ok,
                (
                    f"Clips={workload_ref.strip()}, rubric={rubric_ref.strip()}."
                    if clip_ok
                    else f"clips_pinned={len(workload_ref.strip()) >= 8}, blind_rubric_pinned={len(rubric_ref.strip()) >= 8}."
                ),
                "Pin both a representative prompt/clip set (workload_ref) and a blind perceptual rubric (rubric_ref).",
            )
        )
        vis_dev_ok = bool(device_ref.strip()) or inv["nvidia_gpu_detected"]
        checks.append(
            _check(
                "visual_runtime_device",
                "family_gate",
                "Named Visual Runtime & GPU Device",
                vis_dev_ok,
                f"Visual target device: {device_ref.strip() or 'local-gpu'}." if vis_dev_ok else "No target GPU or visual runtime device declared.",
                "Declare the named visual runtime and GPU device in device_ref.",
            )
        )
    elif family == "training":
        cluster_ok = bool(device_ref.strip())
        checks.append(
            _check(
                "training_cluster_topology",
                "family_gate",
                "Named Multi-Node Cluster Topology",
                cluster_ok,
                f"Cluster topology declared: {device_ref.strip()}" if cluster_ok else "No multi-node accelerator cluster topology declared.",
                "Declare the named cluster, interconnect topology, and job identity in device_ref.",
            )
        )
        split_ok = len(workload_ref.strip()) >= 8 and len(artifact_ref.strip()) >= 8
        checks.append(
            _check(
                "training_model_and_split",
                "family_gate",
                "Pinned Model Checkpoint & Held-Out Dataset Split",
                split_ok,
                (
                    f"Model={artifact_ref.strip()}, dataset_split={workload_ref.strip()}."
                    if split_ok
                    else f"model_pinned={len(artifact_ref.strip()) >= 8}, dataset_split_pinned={len(workload_ref.strip()) >= 8}."
                ),
                "Pin both the base model hash (artifact_ref) and held-out dataset split hash (workload_ref).",
            )
        )

    passed_count = sum(1 for c in checks if c["passed"])
    failed_count = len(checks) - passed_count
    overall_status = "READY_FOR_EXTERNAL_ACCEPTANCE_RUN" if failed_count == 0 else "BLOCKED_FOR_PRODUCTION_ACCEPTANCE"
    remediation_steps = [c["remediation"] for c in checks if not c["passed"] and c["remediation"]]

    receipt_core = {
        "family": family,
        "overall_status": overall_status,
        "passed_count": passed_count,
        "failed_count": failed_count,
        "checks": checks,
        "environment_inventory": inv,
    }
    receipt_sha256 = hashlib.sha256(
        json.dumps(receipt_core, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()

    return {
        "telemetry_mode": "environment_preflight_audit",
        "claims_allowed": False,
        "execution_authorized": False,
        "evaluated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "family": family,
        "family_label": SUPPORTED_FAMILIES[family]["label"],
        "contract_profile": SUPPORTED_FAMILIES[family]["contract_profile"],
        "overall_status": overall_status,
        "passed_count": passed_count,
        "failed_count": failed_count,
        "total_checks": len(checks),
        "checks": checks,
        "remediation_steps": remediation_steps,
        "environment_inventory": inv,
        "receipt_sha256": receipt_sha256,
    }
