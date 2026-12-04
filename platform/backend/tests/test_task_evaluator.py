import hashlib
import json

import httpx
import pytest

from app.services.task_evaluator import TaskEvaluationError, execute_task_suite


def _suite():
    return {
        "suite_id": "eval-suite:test-v1",
        "version": "1.0.0",
        "cases": [
            {"case_id": "alpha", "prompt": "Return alpha", "expected_substrings": ["alpha"]},
            {"case_id": "beta", "prompt": "Return beta", "expected_substrings": ["beta"]},
        ],
    }


def _digest(suite):
    return hashlib.sha256(json.dumps(suite, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def _arguments(suite, **overrides):
    result = {
        "suite": suite,
        "expected_ref": suite["suite_id"],
        "expected_sha256": _digest(suite),
        "expected_case_count": len(suite["cases"]),
        "target_url": "http://127.0.0.1:8080",
        "target_id": "test-router",
        "model_id": "test-model",
        "evaluator_revision": "a" * 40,
        "run_ref": "task-eval-run:test",
    }
    result.update(overrides)
    return result


@pytest.mark.anyio
async def test_evaluator_runs_pinned_cases_and_hashes_outputs(monkeypatch):
    suite = _suite()
    monkeypatch.setenv("ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS", "http://127.0.0.1:8080")
    requests = []
    client_options = []

    def handler(request):
        requests.append(request)
        payload = json.loads(request.read())
        assert payload["stream"] is False and payload["max_tokens"] == 256
        prompt = payload["messages"][0]["content"]
        output = "alpha answer" if "Return alpha" in prompt else "beta answer"
        return httpx.Response(200, json={"choices": [{"message": {"content": output}}]})

    def client_factory(**kwargs):
        client_options.append(kwargs)
        return httpx.AsyncClient(transport=httpx.MockTransport(handler), **kwargs)

    report = await execute_task_suite(**_arguments(suite), api_key="test-secret", client_factory=client_factory)
    assert len(requests) == 2
    assert len(client_options) == 1
    assert client_options[0]["follow_redirects"] is False
    assert client_options[0]["trust_env"] is False
    assert all(request.headers["authorization"] == "Bearer test-secret" for request in requests)
    assert len(report["target_challenge"]) >= 32
    assert len({request.headers["X-RooflineOS-Target-Challenge"] for request in requests}) == 1
    for request, result in zip(requests, report["results"], strict=True):
        request_payload = json.loads(request.content)
        request_sha256 = hashlib.sha256(json.dumps(
            request_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        ).encode()).hexdigest()
        assert request.headers["X-RooflineOS-Request-SHA256"] == request_sha256 == result["request_sha256"]
        assert request.headers["X-RooflineOS-Case-ID"] == result["case_id"]
        assert request.headers["X-RooflineOS-Run-Ref"] == "task-eval-run:test"
        assert request.headers["X-RooflineOS-Target-Attestation-Version"] == "1"
    assert report["score"] == 1.0
    assert report["target_identity_verified"] is False
    assert all("target_attestation" not in result for result in report["results"])
    assert report["telemetry_mode"] == "allowlisted_openai_compatible_task_run"
    assert [result["case_id"] for result in report["results"]] == ["alpha", "beta"]
    assert all(len(result["output_sha256"]) == 64 and result["duration_ms"] >= 0 for result in report["results"])
    assert len(report["transcript_sha256"]) == 64


@pytest.mark.anyio
async def test_evaluator_records_runtime_errors_as_failed_cases(monkeypatch):
    suite = _suite()
    monkeypatch.setenv("ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS", "http://127.0.0.1:8080")

    def handler(request):
        return httpx.Response(503, json={"detail": "runtime unavailable"})

    def client_factory(**kwargs):
        return httpx.AsyncClient(transport=httpx.MockTransport(handler), **kwargs)

    report = await execute_task_suite(**_arguments(suite), client_factory=client_factory)
    assert report["score"] == 0.0
    assert len(report["results"]) == 2
    assert all(result["passed"] is False and "HTTPStatusError" in result["error"] for result in report["results"])


@pytest.mark.anyio
async def test_evaluator_rejects_suite_mismatch_and_unallowlisted_target(monkeypatch):
    suite = _suite()
    monkeypatch.setenv("ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS", "http://127.0.0.1:8080")
    with pytest.raises(TaskEvaluationError, match="SHA-256"):
        await execute_task_suite(**_arguments(suite, expected_sha256="0" * 64))
    with pytest.raises(TaskEvaluationError, match="not in ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS"):
        await execute_task_suite(**_arguments(suite, target_url="http://127.0.0.1:9999"))
