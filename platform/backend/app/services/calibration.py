"""Source-pinned measured roofline calibration with strict input requirements."""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime
from statistics import median
from typing import Any
from urllib.parse import urlsplit

from app.config import HARDWARE_CATALOG

MAX_SOURCE_BYTES = 256 * 1024
MAX_SAMPLES = 10_000
METRIC_FIELDS = {
    "roofline_calibration_arithmetic_intensity_flops_per_byte": "arithmetic_intensity_flops_per_byte",
    "roofline_calibration_achieved_tflops": "achieved_tflops",
    "roofline_calibration_kv_migration_latency_ms": "kv_migration_latency_ms",
    "roofline_calibration_observed_tpot_ms": "observed_tpot_ms",
    "roofline_calibration_compiled_slo_tpot_ms": "compiled_slo_tpot_ms",
    "roofline_calibration_speculation_acceptance": "speculation_acceptance",
    "roofline_calibration_compiled_min_speculation_acceptance": "compiled_min_speculation_acceptance",
}


def validate_source_ref(value: str) -> str:
    ref = value.strip()
    if not ref or any(char in ref for char in "\r\n?#"):
        raise ValueError("source_ref must be non-empty and must not contain query strings or fragments")
    parts = urlsplit(ref)
    if parts.scheme and (parts.username or parts.password):
        raise ValueError("source_ref URLs must not contain credentials")
    return ref


def _validate_timestamp(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("each sample requires an ISO-8601 timestamp with timezone")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("each sample requires an ISO-8601 timestamp with timezone") from exc
    if parsed.tzinfo is None:
        raise ValueError("each sample timestamp must include a timezone")
    return parsed.isoformat()


def _labels(raw: str) -> dict[str, str]:
    result = {}
    for match in re.finditer(r'([a-zA-Z_][a-zA-Z0-9_]*)="((?:\\.|[^"\\])*)"', raw):
        result[match.group(1)] = match.group(2).replace("\\n", "\n").replace('\\"', '"').replace("\\\\", "\\")
    return result


def _parse_prometheus(text: str) -> list[dict[str, Any]]:
    samples: dict[str, dict[str, Any]] = {}
    line_re = re.compile(r"^(?P<metric>[a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{(?P<labels>[^}]*)\})?\s+(?P<value>[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)\s*(?:\d+)?$")
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = line_re.match(line)
        if not match:
            continue
        metric = match.group("metric")
        labels = _labels(match.group("labels") or "")
        sample_id = labels.get("sample_id")
        timestamp = labels.get("timestamp")
        if not sample_id or not timestamp:
            continue
        row = samples.setdefault(sample_id, {"sample_id": sample_id, "timestamp": timestamp})
        if metric == "roofline_calibration_regime":
            if "regime" in row:
                raise ValueError(f"duplicate regime series for sample {sample_id}")
            row["regime"] = labels.get("regime")
        elif metric in METRIC_FIELDS:
            field = METRIC_FIELDS[metric]
            if field in row:
                raise ValueError(f"duplicate {field} series for sample {sample_id}")
            row[field] = float(match.group("value"))
    return list(samples.values())


def _parse_jsonl(text: str) -> list[dict[str, Any]]:
    rows = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSON on line {line_no}: {exc.msg}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"line {line_no} must contain one JSON object")
        rows.append(row)
    return rows


def _positive_number(row: dict[str, Any], field: str, *, optional: bool = False) -> float | None:
    value = row.get(field)
    if value is None and optional:
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError, OverflowError):
        numeric = math.nan
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(numeric) or numeric <= 0:
        if optional and value is None:
            return None
        raise ValueError(f"sample {row.get('sample_id', '?')} requires a finite positive {field}")
    return numeric


def calibrate_source(*, text: str, source_format: str, hardware_id: str) -> dict[str, Any]:
    raw = text.encode("utf-8")
    if len(raw) > MAX_SOURCE_BYTES:
        raise ValueError(f"source text exceeds {MAX_SOURCE_BYTES} bytes")
    if hardware_id not in HARDWARE_CATALOG:
        raise ValueError(f"unknown hardware_id '{hardware_id}'")
    if source_format == "jsonl":
        rows = _parse_jsonl(text)
    elif source_format == "prometheus":
        rows = _parse_prometheus(text)
    else:
        raise ValueError("format must be jsonl or prometheus")
    if not rows and source_format == "prometheus":
        raise ValueError("no calibration metric samples found; expected sample_id/timestamp labels and roofline_calibration_* metrics")
    if not rows or len(rows) > MAX_SAMPLES:
        raise ValueError(f"source must contain between 1 and {MAX_SAMPLES} samples")

    seen: set[str] = set()
    normalized = []
    for row in rows:
        sample_id = row.get("sample_id")
        if not isinstance(sample_id, str) or not sample_id.strip() or sample_id in seen:
            raise ValueError("each sample requires a unique non-empty sample_id")
        seen.add(sample_id)
        timestamp = _validate_timestamp(row.get("timestamp"))
        ai = _positive_number(row, "arithmetic_intensity_flops_per_byte")
        achieved = _positive_number(row, "achieved_tflops")
        regime = row.get("regime")
        if regime not in {"memory_bound", "compute_bound"}:
            raise ValueError(f"sample {sample_id} requires regime=memory_bound or compute_bound")
        sample = {"sample_id": sample_id, "timestamp": timestamp, "arithmetic_intensity_flops_per_byte": ai,
                  "achieved_tflops": achieved, "regime": regime}
        for field in ("kv_migration_latency_ms", "observed_tpot_ms", "compiled_slo_tpot_ms",
                      "speculation_acceptance", "compiled_min_speculation_acceptance"):
            value = row.get(field)
            if value is not None:
                try:
                    numeric = float(value)
                except (TypeError, ValueError, OverflowError):
                    numeric = math.nan
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(numeric) or numeric < 0:
                    raise ValueError(f"sample {sample_id} has invalid {field}")
                sample[field] = numeric
        if ("observed_tpot_ms" in sample and
                (sample["observed_tpot_ms"] <= 0 or sample["compiled_slo_tpot_ms"] <= 0)):
            raise ValueError(f"sample {sample_id} TPOT and compiled SLO must be positive")
        if ("speculation_acceptance" in sample and
                not (0.0 <= sample["speculation_acceptance"] <= 1.0 and
                     0.0 <= sample["compiled_min_speculation_acceptance"] <= 1.0)):
            raise ValueError(f"sample {sample_id} speculation acceptance values must be ratios from 0 to 1")
        for observed, limit in (("observed_tpot_ms", "compiled_slo_tpot_ms"),
                                ("speculation_acceptance", "compiled_min_speculation_acceptance")):
            if (observed in sample) != (limit in sample):
                raise ValueError(f"sample {sample_id} must provide {observed} and {limit} together")
        normalized.append(sample)

    memory_samples = [row for row in normalized if row["regime"] == "memory_bound"]
    if len(memory_samples) < 3:
        raise ValueError("at least three memory_bound samples are required to fit effective bandwidth")
    slopes = [row["achieved_tflops"] / row["arithmetic_intensity_flops_per_byte"] for row in memory_samples]
    if any(not math.isfinite(value) or value <= 0 for value in slopes):
        raise ValueError("memory-bound samples produce an invalid effective-bandwidth fit")
    b_eff = median(slopes)
    mad = median([abs(value - b_eff) for value in slopes])
    peak = float(HARDWARE_CATALOG[hardware_id]["peak_fp16_tflops"])
    ridge = peak / b_eff
    migration = [row["kv_migration_latency_ms"] for row in normalized if "kv_migration_latency_ms" in row]
    drift_flags = []
    for row in normalized:
        if row.get("observed_tpot_ms") is not None and row["observed_tpot_ms"] > row["compiled_slo_tpot_ms"]:
            drift_flags.append({"sample_id": row["sample_id"], "metric": "tpot_ms",
                                "observed": row["observed_tpot_ms"], "limit": row["compiled_slo_tpot_ms"]})
        if (row.get("speculation_acceptance") is not None and
                row["speculation_acceptance"] < row["compiled_min_speculation_acceptance"]):
            drift_flags.append({"sample_id": row["sample_id"], "metric": "speculation_acceptance",
                                "observed": row["speculation_acceptance"],
                                "limit": row["compiled_min_speculation_acceptance"]})
    drift_threshold_count = sum(1 for row in normalized for observed, limit in
                                (("observed_tpot_ms", "compiled_slo_tpot_ms"),
                                 ("speculation_acceptance", "compiled_min_speculation_acceptance"))
                                if observed in row and limit in row)
    return {
        "telemetry_mode": "operator_supplied_telemetry", "claims_allowed": False,
        "source_verification": "submitted_bytes_hash_pinned_origin_unverified",
        "hardware_id": hardware_id, "source_sha256": hashlib.sha256(raw).hexdigest(),
        "fit_method": "median_achieved_tflops_per_flops_byte_memory_bound_samples",
        "sample_count": len(normalized), "memory_bound_sample_count": len(memory_samples),
        "sample_ids": [row["sample_id"] for row in memory_samples],
        "theoretical_peak_tflops": peak,
        "measured": {"b_eff_tb_s": round(b_eff, 6), "b_eff_mad_tb_s": round(mad, 6),
                     "i_ridge_flops_per_byte": round(ridge, 6),
                     "kv_migration_latency_ms": {"available": len(migration) >= 3,
                         "sample_count": len(migration), "median": round(median(migration), 6) if len(migration) >= 3 else None,
                         "mad": round(median([abs(v - median(migration)) for v in migration]), 6) if len(migration) >= 3 else None}},
        "drift_threshold_count": drift_threshold_count,
        "drift_flags": drift_flags, "acceptance_passed": not drift_flags,
    }
