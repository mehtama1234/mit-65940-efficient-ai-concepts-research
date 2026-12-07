"""Bounded deterministic task-suite execution against an allowlisted chat runtime.

This evaluator records what the configured endpoint returned. It does not prove
the endpoint's model weights or hardware identity; downstream evidence therefore
remains operator supplied until a separately authenticated runtime is available.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import secrets
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit

import anyio
import httpx

from app.services.router_fleet import TIMEOUT, normalize_target

MAX_SUITE_BYTES = 1_000_000
MAX_SUITE_CASES = 100
MAX_PROMPT_CHARS = 16_384
MAX_EXPECTED_CHARS = 500
MAX_RESPONSE_BYTES = 64_000
MAX_RUN_SECONDS = 55.0
MAX_OUTPUT_TOKENS = 256
TARGET_ATTESTATION_VERSION = os.environ.get("ROOFLINEOS_TARGET_ATTESTATION_VERSION", "1")
DEFAULT_TASK_EVALUATION_ORIGINS = {
    "http://localhost:8080", "http://127.0.0.1:8080", "http://[::1]:8080",
}


class TaskEvaluationError(ValueError):
    """Invalid suite, unsupported runtime, or bounded execution failure."""


def _canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _canonical_origin(value: str) -> str:
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username or parts.password:
        raise ValueError("task evaluation target must be an HTTP(S) origin without credentials")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    if port == 0:
        raise ValueError("task evaluation target port must be non-zero")
    hostname = parts.hostname.lower().rstrip(".")
    if ":" in hostname:
        hostname = f"[{hostname}]"
    return f"{parts.scheme.lower()}://{hostname}:{port}"


def validate_task_evaluation_target(target: str) -> None:
    """Use a dedicated operator allowlist; router-inspection permissions do not grant evaluation egress."""
    configured = os.environ.get("ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS")
    if configured is None:
        allowed = {_canonical_origin(value) for value in DEFAULT_TASK_EVALUATION_ORIGINS}
    else:
        allowed = set()
        for raw in configured.split(","):
            raw = raw.strip()
            if not raw:
                continue
            normalized = normalize_target(raw)
            parts = urlsplit(raw)
            if parts.path not in {"", "/"}:
                raise ValueError("task evaluation allowlist entries must be origins without a path")
            allowed.add(_canonical_origin(normalized))
    if _canonical_origin(target) not in allowed:
        raise ValueError("target origin is not in ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS")


def validate_suite(suite: Any, *, expected_ref: str, expected_sha256: str, expected_case_count: int) -> list[dict[str, Any]]:
    if not isinstance(suite, dict) or set(suite) != {"suite_id", "version", "cases"}:
        raise TaskEvaluationError("suite must contain exactly suite_id, version, and cases")
    if suite.get("suite_id") != expected_ref:
        raise TaskEvaluationError("suite_id does not match the MissionSpec task_evaluation_ref")
    if not isinstance(suite.get("version"), str) or not suite["version"].strip():
        raise TaskEvaluationError("suite version is required")
    encoded = _canonical_json(suite)
    if len(encoded) > MAX_SUITE_BYTES:
        raise TaskEvaluationError("canonical task suite exceeds the 1 MB limit")
    digest = hashlib.sha256(encoded).hexdigest()
    if digest != expected_sha256:
        raise TaskEvaluationError("canonical task suite SHA-256 does not match the MissionSpec")
    cases = suite.get("cases")
    if not isinstance(cases, list) or len(cases) != expected_case_count or not 1 <= len(cases) <= MAX_SUITE_CASES:
        raise TaskEvaluationError("suite case count must match the MissionSpec and be between 1 and 100")
    case_ids: set[str] = set()
    for case in cases:
        if not isinstance(case, dict) or set(case) != {"case_id", "prompt", "expected_substrings"}:
            raise TaskEvaluationError("each case must contain exactly case_id, prompt, expected_substrings")
        case_id, prompt, expected = case["case_id"], case["prompt"], case["expected_substrings"]
        if not isinstance(case_id, str) or not case_id.strip() or len(case_id) > 160 or case_id in case_ids:
            raise TaskEvaluationError("case identifiers must be non-empty, unique strings up to 160 characters")
        case_ids.add(case_id)
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_PROMPT_CHARS:
            raise TaskEvaluationError("each prompt must contain 1 through 16384 characters")
        if (not isinstance(expected, list) or not 1 <= len(expected) <= 10
                or any(not isinstance(item, str) or not item.strip() or len(item) > MAX_EXPECTED_CHARS for item in expected)):
            raise TaskEvaluationError("expected_substrings must contain 1 through 10 bounded non-empty strings")
    return cases


async def execute_task_suite(
    *,
    suite: dict[str, Any],
    expected_ref: str,
    expected_sha256: str,
    expected_case_count: int,
    target_url: str,
    target_id: str,
    model_id: str,
    evaluator_revision: str,
    run_ref: str,
    api_key: str | None = None,
    client_factory: Callable[..., httpx.AsyncClient] | None = None,
) -> dict[str, Any]:
    """Run bounded, sequential requests and return a pin-compatible report."""
    if TARGET_ATTESTATION_VERSION not in {"1", "2", "3"}:
        raise TaskEvaluationError("ROOFLINEOS_TARGET_ATTESTATION_VERSION must be 1, 2, or 3")
    cases = validate_suite(
        suite, expected_ref=expected_ref, expected_sha256=expected_sha256,
        expected_case_count=expected_case_count,
    )
    try:
        target = normalize_target(target_url)
        validate_task_evaluation_target(target)
    except ValueError as exc:
        raise TaskEvaluationError(str(exc)) from exc
    if not isinstance(target_id, str) or not target_id.strip() or len(target_id) > 200:
        raise TaskEvaluationError("target_id must be a non-empty operator label up to 200 characters")
    if not isinstance(model_id, str) or not model_id.strip() or len(model_id) > 200:
        raise TaskEvaluationError("model_id must be a non-empty runtime model label up to 200 characters")
    if not isinstance(evaluator_revision, str) or not evaluator_revision.strip() or evaluator_revision == "unknown":
        raise TaskEvaluationError("evaluator revision must be known for a reproducible run")
    if not isinstance(run_ref, str) or not run_ref.strip() or len(run_ref) > 500:
        raise TaskEvaluationError("run_ref must be a bounded immutable experiment identifier")

    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    target_challenge = secrets.token_urlsafe(32)
    client_factory = client_factory or httpx.AsyncClient
    results: list[dict[str, Any]] = []
    started = time.monotonic()
    try:
        with anyio.fail_after(MAX_RUN_SECONDS):
            # Do not let ambient HTTP_PROXY/HTTPS_PROXY variables route an
            # allowlisted request through an unreviewed network intermediary.
            async with client_factory(timeout=TIMEOUT, follow_redirects=False, trust_env=False) as client:
                for case in cases:
                    case_started = time.monotonic()
                    request_payload = {
                        "model": model_id, "messages": [{"role": "user", "content": case["prompt"]}],
                        "stream": False, "max_tokens": MAX_OUTPUT_TOKENS,
                    }
                    request_sha256 = hashlib.sha256(_canonical_json(request_payload)).hexdigest()
                    request_headers = {
                        **headers,
                        "X-RooflineOS-Target-Challenge": target_challenge,
                        "X-RooflineOS-Target-Attestation-Version": TARGET_ATTESTATION_VERSION,
                        "X-RooflineOS-Case-ID": case["case_id"],
                        "X-RooflineOS-Request-SHA256": request_sha256,
                        "X-RooflineOS-Target-Origin": target,
                        "X-RooflineOS-Run-Ref": run_ref,
                    }
                    try:
                        async with client.stream(
                            "POST", f"{target}/v1/chat/completions", headers=request_headers,
                            json=request_payload,
                        ) as response:
                            response.raise_for_status()
                            body = bytearray()
                            async for chunk in response.aiter_bytes(chunk_size=8192):
                                body.extend(chunk)
                                if len(body) > MAX_RESPONSE_BYTES:
                                    raise TaskEvaluationError("runtime response exceeds the 64 KB per-case limit")
                        payload = json.loads(body)
                        output = payload["choices"][0]["message"]["content"]
                        if not isinstance(output, str):
                            raise TaskEvaluationError("runtime response content must be a string")
                        target_attestation = payload.get("rooflineos_target_attestation")
                        if target_attestation is not None and (not isinstance(target_attestation, str) or len(target_attestation) > 8192):
                            raise TaskEvaluationError("target attestation must be a string up to 8 KB")
                    except (httpx.HTTPError, json.JSONDecodeError, KeyError, IndexError, TypeError, TaskEvaluationError) as exc:
                        results.append({
                            "case_id": case["case_id"], "passed": False,
                            "duration_ms": round((time.monotonic() - case_started) * 1000, 3),
                            "error": f"{type(exc).__name__}: {str(exc)[:400]}",
                        })
                        continue
                    normalized_output = output.casefold()
                    passed = all(expected.casefold() in normalized_output for expected in case["expected_substrings"])
                    results.append({
                        "case_id": case["case_id"], "passed": passed,
                        "output_sha256": hashlib.sha256(output.encode("utf-8")).hexdigest(),
                        "request_sha256": request_sha256,
                        **({"target_attestation": target_attestation} if target_attestation is not None else {}),
                        "duration_ms": round((time.monotonic() - case_started) * 1000, 3),
                    })
    except TimeoutError:
        completed = {result["case_id"] for result in results}
        for case in cases:
            if case["case_id"] not in completed:
                results.append({"case_id": case["case_id"], "passed": False, "error": "task suite exceeded its 55 second wall-time budget"})

    # Carry a complete deterministic transcript digest without retaining potentially
    # sensitive prompt or completion text in the append-only platform ledger.
    transcript_sha256 = hashlib.sha256(_canonical_json({"suite_sha256": expected_sha256, "results": results})).hexdigest()
    return {
        "task_evaluation_ref": expected_ref,
        "suite_sha256": expected_sha256,
        "target_id": target_id,
        "evaluator_revision": evaluator_revision,
        "model_id": model_id,
        "target_origin": target,
        "target_challenge": target_challenge,
        "target_identity_verified": False,
        "transcript_sha256": transcript_sha256,
        "results": results,
        "score": sum(result["passed"] for result in results) / len(results),
        "wall_time_seconds": max(1e-6, round(time.monotonic() - started, 6)),
        "telemetry_mode": "allowlisted_openai_compatible_task_run",
        "claims_allowed": False,
    }
