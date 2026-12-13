"""Experiment & Verification Audit Ledger router (/api/v1/ledger/*)."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.db import get_run_by_id, ledger_stats, log_simulation_run, query_runs
from app.services.calibration import MAX_SOURCE_BYTES, calibrate_source, validate_source_ref
from app.services.identity import Principal, require_principal

router = APIRouter(prefix="/api/v1/ledger", tags=["ledger"])


class CalibrationImportRequest(BaseModel):
    format: str = Field(pattern="^(jsonl|prometheus)$")
    hardware_id: str = Field(min_length=1, max_length=100)
    source_name: str = Field(min_length=1, max_length=160)
    source_ref: str = Field(min_length=1, max_length=512)
    source_text: str = Field(max_length=MAX_SOURCE_BYTES)


def _optional_ledger_reader(authorization: str | None) -> Principal | None:
    if authorization is None:
        if os.environ.get("PLATFORM_ENVIRONMENT", "production").casefold() == "local" and os.environ.get("PLATFORM_AUTH_LOCAL_FIXTURE") == "true":
            return require_principal(None, "ledger:read", required_role="operator")
        return None
    return require_principal(authorization, "ledger:read", required_role="operator")


@router.post("/calibrate")
def import_calibration(req: CalibrationImportRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    principal = require_principal(authorization, "telemetry:calibrate", required_role="operator")
    try:
        source_ref = validate_source_ref(req.source_ref)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    try:
        calibration = calibrate_source(text=req.source_text, source_format=req.format, hardware_id=req.hardware_id)
    except ValueError as exc:
        source_sha256 = hashlib.sha256(req.source_text.encode("utf-8")).hexdigest()
        run_id = log_simulation_run(
            module="telemetry_calibration_rejected", hardware_id=req.hardware_id,
            request_obj={"format": req.format, "source_name": req.source_name,
                         "source_ref": source_ref, "source_sha256": source_sha256},
            summary_obj={"telemetry_mode": "operator_supplied_telemetry", "claims_allowed": False,
                         "rejected": True, "reason": str(exc), "source_sha256": source_sha256},
            passed_kill=False,
            owner_tenant_id=principal.tenant_id, created_by_subject=principal.subject,
        )
        raise HTTPException(status_code=422, detail={"message": str(exc), "run_id": run_id,
                                                     "source_sha256": source_sha256}) from exc
    calibration.update({"source_format": req.format, "source_name": req.source_name, "source_ref": source_ref})
    run_id = log_simulation_run(
        module="telemetry_calibration", hardware_id=req.hardware_id,
        request_obj={"format": req.format, "source_name": req.source_name,
                     "source_ref": source_ref, "source_sha256": calibration["source_sha256"]},
        summary_obj=calibration,
        passed_kill=calibration["acceptance_passed"],
        owner_tenant_id=principal.tenant_id, created_by_subject=principal.subject,
    )
    return {**calibration, "run_id": run_id}


def _flatten_dict(obj: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in obj.items():
        key = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            out.update(_flatten_dict(v, key))
        else:
            out[key] = v
    return out


@router.get("/runs")
def list_ledger_runs(
    limit: int = Query(default=25, ge=1, le=200),
    module: str | None = None,
    hardware_id: str | None = None,
    passed_only: bool = False,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    principal = _optional_ledger_reader(authorization)
    tenant_id = principal.tenant_id if principal else None
    runs = query_runs(limit=limit, module=module, hardware_id=hardware_id, passed_only=passed_only, owner_tenant_id=tenant_id)
    return {
        "telemetry_mode": "sqlite_audit_ledger",
        "claims_allowed": False,
        "stats": ledger_stats(owner_tenant_id=tenant_id),
        "runs": runs,
    }


@router.get("/diff")
def diff_ledger_runs(run_a: int, run_b: int, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    principal = _optional_ledger_reader(authorization)
    tenant_id = principal.tenant_id if principal else None
    a = get_run_by_id(run_a, owner_tenant_id=tenant_id)
    b = get_run_by_id(run_b, owner_tenant_id=tenant_id)
    if a is None or b is None:
        raise HTTPException(status_code=404, detail=f"Run not found (run_a={run_a}, run_b={run_b})")

    flat_a = _flatten_dict(a["summary"])
    flat_b = _flatten_dict(b["summary"])
    all_keys = sorted(set(flat_a) | set(flat_b))
    deltas: list[dict[str, Any]] = []
    for k in all_keys:
        va = flat_a.get(k)
        vb = flat_b.get(k)
        if va == vb:
            continue
        delta: float | None = None
        if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool) and not isinstance(vb, bool):
            delta = round(float(vb) - float(va), 4)
        deltas.append({"metric": k, "run_a_val": va, "run_b_val": vb, "delta": delta})

    return {
        "telemetry_mode": "sqlite_audit_ledger",
        "claims_allowed": False,
        "run_a": {"id": a["id"], "module": a["module"], "hardware_id": a["hardware_id"], "passed": a["passed_kill_criteria"], "created_at": a["created_at"]},
        "run_b": {"id": b["id"], "module": b["module"], "hardware_id": b["hardware_id"], "passed": b["passed_kill_criteria"], "created_at": b["created_at"]},
        "changed_count": len(deltas),
        "deltas": deltas,
    }


_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _safe_csv_cell(value: Any) -> Any:
    """Neutralize spreadsheet formula injection without altering normal numeric or text cells."""
    if isinstance(value, str) and value and value[0] in _CSV_FORMULA_PREFIXES:
        return f"'{value}"
    return value


@router.get("/export.csv")
def export_ledger_csv(
    limit: int = Query(default=100, ge=1, le=200),
    module: str | None = None,
    authorization: str | None = Header(default=None),
) -> Response:
    principal = _optional_ledger_reader(authorization)
    tenant_id = principal.tenant_id if principal else None
    runs = query_runs(limit=limit, module=module, owner_tenant_id=tenant_id)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "created_at", "module", "hardware_id", "passed_kill_criteria", "summary_json"])
    for r in runs:
        writer.writerow([
            _safe_csv_cell(r["id"]),
            _safe_csv_cell(r["created_at"]),
            _safe_csv_cell(r["module"]),
            _safe_csv_cell(r["hardware_id"]),
            _safe_csv_cell(r["passed_kill_criteria"]),
            _safe_csv_cell(json.dumps(r["summary"], sort_keys=True)),
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="rooflineos-audit-ledger.csv"'},
    )


class DriftFeedbackProposalRequest(BaseModel):
    run_id: int = Field(ge=1)
    reason: str = Field(min_length=8, max_length=600)
    disproof_signal: str = Field(default="triggers_disproof", pattern=r"^(weakens|triggers_disproof|baseline|strengthens)$")
    target_atlas_slug: str = Field(default="speculative-decoding-and-disaggregated-serving", min_length=3, max_length=160)


@router.post("/propose-drift-feedback")
def propose_drift_feedback(
    req: DriftFeedbackProposalRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    """Package a logged rollback or drift run into an immutable draft Atlas review proposal."""
    import hashlib
    from datetime import datetime, timezone
    from app.db import log_simulation_run

    principal = _optional_ledger_reader(authorization)
    tenant_id = principal.tenant_id if principal else None
    source_run = get_run_by_id(req.run_id, owner_tenant_id=tenant_id)
    if source_run is None:
        raise HTTPException(status_code=404, detail=f"Source run #{req.run_id} not found")

    proposal_core = {
        "source_run_id": source_run["id"],
        "source_module": source_run["module"],
        "hardware_id": source_run["hardware_id"],
        "passed_kill_criteria": source_run["passed_kill_criteria"],
        "source_summary": source_run["summary"],
        "disproof_signal": req.disproof_signal,
        "target_atlas_slug": req.target_atlas_slug,
        "reason": req.reason.strip(),
    }
    proposal_sha256 = hashlib.sha256(
        json.dumps(proposal_core, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    proposal = {
        "proposal_id": f"drift-proposal:{proposal_sha256[:16]}",
        "created_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "draft_awaiting_meaning_review",
        "review_required": True,
        "claims_allowed": False,
        "atlas_promotion_authorized": False,
        "telemetry_mode": "sqlite_audit_ledger",
        "proposal_sha256": proposal_sha256,
        **proposal_core,
    }
    ledger_run_id = log_simulation_run(
        module="drift_feedback_proposal",
        hardware_id=source_run["hardware_id"],
        request_obj=req.model_dump(),
        summary_obj={
            "proposal_id": proposal["proposal_id"],
            "source_run_id": source_run["id"],
            "disproof_signal": req.disproof_signal,
            "target_atlas_slug": req.target_atlas_slug,
            "proposal_sha256": proposal_sha256,
        },
        passed_kill=False,
        owner_tenant_id=tenant_id,
        created_by_subject=principal.subject if principal else None,
    )
    proposal["ledger_run_id"] = ledger_run_id
    return proposal

