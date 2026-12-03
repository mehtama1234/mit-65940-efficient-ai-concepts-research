"""Smoke-test the running local RooflineOS observability profile."""
from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request


STUDIO = os.environ.get("ROOFLINE_STUDIO_URL", "http://127.0.0.1:8000")
ROUTER = os.environ.get("ROOFLINE_ROUTER_URL", "http://127.0.0.1:8080")
PROMETHEUS = os.environ.get("PROMETHEUS_URL", "http://127.0.0.1:9090")
GRAFANA = os.environ.get("GRAFANA_URL", "http://127.0.0.1:3000")
GRAFANA_USER = os.environ.get("GRAFANA_ADMIN_USER", "admin")
GRAFANA_PASSWORD = os.environ.get("GRAFANA_ADMIN_PASSWORD")


def fetch(url: str, *, data: bytes | None = None, headers: dict[str, str] | None = None,
          timeout: float = 4) -> tuple[int, dict[str, str], bytes]:
    request = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, dict(response.headers.items()), response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read(2048).decode("utf-8", errors="replace")
        raise RuntimeError(f"{url} returned HTTP {exc.code}: {detail}") from exc


def wait_for(url: str, attempts: int = 60) -> None:
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            fetch(url)
            return
        except Exception as error:
            last_error = error
            time.sleep(2)
    raise RuntimeError(f"timed out waiting for {url}: {last_error}")


def main() -> int:
    if not GRAFANA_PASSWORD:
        raise RuntimeError("GRAFANA_ADMIN_PASSWORD is required for the observability profile")

    for url in (
        f"{STUDIO}/api/v1/health",
        f"{ROUTER}/health",
        f"{PROMETHEUS}/-/healthy",
        f"{GRAFANA}/api/health",
    ):
        wait_for(url)

    rows = [{
        "sample_id": f"ci-{index}", "timestamp": "2026-12-03T00:00:00+00:00",
        "arithmetic_intensity_flops_per_byte": index + 1,
        "achieved_tflops": (index + 1) * 100,
        "regime": "memory_bound", "kv_migration_latency_ms": index + 2,
    } for index in range(3)]
    payload = json.dumps({
        "format": "jsonl", "hardware_id": "h100_sxm_80gb",
        "source_name": "ci-fixture.jsonl", "source_ref": "https://ci.invalid/fixture.jsonl",
        "source_text": "\n".join(json.dumps(row) for row in rows),
    }).encode()
    status, _, body = fetch(f"{STUDIO}/api/v1/ledger/calibrate", data=payload,
                            headers={"Content-Type": "application/json"})
    if status != 200:
        raise RuntimeError(f"calibration import failed: {body.decode()}")
    receipt = json.loads(body)
    assert receipt["claims_allowed"] is False
    assert receipt["source_verification"] == "submitted_bytes_hash_pinned_origin_unverified"

    _, _, ledger_body = fetch(f"{STUDIO}/api/v1/ledger/runs?module=telemetry_calibration")
    ledger_runs = json.loads(ledger_body)["runs"]
    assert any(run["summary"].get("source_sha256") == receipt["source_sha256"] for run in ledger_runs)

    def targets_up() -> set[str]:
        _, _, body = fetch(f"{PROMETHEUS}/api/v1/targets")
        targets = json.loads(body)["data"]["activeTargets"]
        return {target["labels"]["job"] for target in targets if target["health"] == "up"}

    expected_jobs = {"roofline-router", "rooflineos-calibration"}
    for _ in range(30):
        if expected_jobs <= targets_up():
            break
        time.sleep(2)
    else:
        raise RuntimeError(f"Prometheus targets not healthy: {targets_up()}")

    query = urllib.parse.urlencode({
        "query": "roofline_calibration_measured_b_eff_tb_s{claims_allowed=\"false\","
                 "source_verification=\"submitted_bytes_hash_pinned_origin_unverified\"}",
    })
    result: list[dict] = []
    for _ in range(20):
        _, _, body = fetch(f"{PROMETHEUS}/api/v1/query?{query}")
        result = json.loads(body)["data"]["result"]
        if result:
            break
        time.sleep(2)
    if not result:
        raise RuntimeError("Prometheus did not scrape the imported, provenance-labeled calibration series")
    labels = result[0]["metric"]
    assert labels["claims_allowed"] == "false"
    assert labels["telemetry_mode"] == "operator_supplied_telemetry"
    assert "source_sha256" not in labels

    auth = urllib.request.Request(
        f"{GRAFANA}/api/search?query=RooflineOS%20Observability",
        headers={"Authorization": "Basic " + base64.b64encode(
            f"{GRAFANA_USER}:{GRAFANA_PASSWORD}".encode()).decode()},
    )
    for _ in range(20):
        try:
            with urllib.request.urlopen(auth, timeout=4) as response:
                dashboards = json.loads(response.read())
            if any(item.get("uid") == "rooflineos-observability" for item in dashboards):
                break
        except Exception:
            pass
        time.sleep(2)
    else:
        raise RuntimeError("Grafana dashboard was not provisioned")

    print("PASS: Studio, router, Prometheus, Grafana, calibration scrape, and provisioned dashboard")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
