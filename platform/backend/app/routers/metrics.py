"""Prometheus exposition for provenance-labeled RooflineOS calibration imports."""
from __future__ import annotations

import math

from fastapi import APIRouter, Header
from fastapi.responses import Response

from app.db import latest_runs_by_hardware
from app.middleware import render_http_metrics_prometheus
from app.services.identity import require_principal

router = APIRouter(tags=["metrics"])


def _escape_label(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


def render_calibration_metrics(owner_tenant_id: str) -> str:
    """Expose latest imports without presenting them as authenticated hardware telemetry.

    Source hashes stay in the ledger rather than labels so each import does not create a
    distinct Prometheus time series until retention expires.
    """
    latest_runs = latest_runs_by_hardware(module="telemetry_calibration", owner_tenant_id=owner_tenant_id)

    metric_help = {
        "roofline_calibration_measured_b_eff_tb_s": "Latest imported effective bandwidth estimate in TB/s.",
        "roofline_calibration_measured_i_ridge_flops_per_byte": "Latest imported ridge point estimate in FLOPs/byte.",
        "roofline_calibration_measured_kv_migration_latency_ms": "Latest imported median KV migration latency in milliseconds.",
        "roofline_calibration_sample_count": "Sample count in the latest imported calibration receipt.",
        "roofline_calibration_memory_bound_sample_count": "Memory-bound sample count in the latest imported calibration receipt.",
        "roofline_calibration_drift_flag_count": "Drift flags in the latest imported calibration receipt.",
        "roofline_calibration_acceptance_passed": "Whether the latest imported calibration met its supplied thresholds (1=pass, 0=fail).",
    }
    output: list[str] = []
    for name, help_text in metric_help.items():
        output.extend((f"# HELP {name} {help_text}", f"# TYPE {name} gauge"))

    for run in latest_runs:
        hardware_id = run["hardware_id"]
        summary = run.get("summary", {})
        measured = summary.get("measured", {})
        if summary.get("telemetry_mode") != "operator_supplied_telemetry" or summary.get("claims_allowed") is not False:
            continue
        source_hash = str(summary.get("source_sha256", ""))
        if len(source_hash) != 64 or any(char not in "0123456789abcdef" for char in source_hash):
            continue
        labels = ",".join((
            f'hardware_id="{_escape_label(str(hardware_id))}"',
            'source_verification="submitted_bytes_hash_pinned_origin_unverified"',
            'telemetry_mode="operator_supplied_telemetry"',
            'claims_allowed="false"',
        ))

        def sample(metric: str, value: object) -> None:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                return
            output.append(f"{metric}{{{labels}}} {float(value):.12g}")

        sample("roofline_calibration_measured_b_eff_tb_s", measured.get("b_eff_tb_s"))
        sample("roofline_calibration_measured_i_ridge_flops_per_byte", measured.get("i_ridge_flops_per_byte"))
        migration = measured.get("kv_migration_latency_ms", {})
        if migration.get("available") is True:
            sample("roofline_calibration_measured_kv_migration_latency_ms", migration.get("median"))
        sample("roofline_calibration_sample_count", summary.get("sample_count"))
        sample("roofline_calibration_memory_bound_sample_count", summary.get("memory_bound_sample_count"))
        sample("roofline_calibration_drift_flag_count", len(summary.get("drift_flags", [])))
        sample("roofline_calibration_acceptance_passed", 1 if summary.get("acceptance_passed") is True else 0)

    return "\n".join(output) + "\n"


@router.get("/metrics")
def metrics(authorization: str | None = Header(default=None)) -> Response:
    principal = require_principal(authorization, "ledger:read", required_role="operator")
    payload = render_calibration_metrics(principal.tenant_id) + render_http_metrics_prometheus()
    return Response(payload, media_type="text/plain; version=0.0.4; charset=utf-8")
