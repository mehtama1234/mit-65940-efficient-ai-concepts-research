from __future__ import annotations

import hashlib

import numpy as np
import pytest
from fastapi.testclient import TestClient
from safetensors.numpy import save

from app.main import app
from app.services.uploaded_tensor_profiler import MAX_FILE_BYTES, profile_uploaded_safetensors


def _file(activation: np.ndarray | None = None, weights: np.ndarray | None = None) -> bytes:
    return save({
        "activations": activation if activation is not None else np.array([[1, 2, 3], [3, 2, 1], [1, 5, -2]], dtype=np.float32),
        "weights": weights if weights is not None else np.array([[1, 0], [0.5, 1], [-1, 2]], dtype=np.float32),
    })


def test_uploaded_safetensors_profile_calculates_per_channel_stats_and_scales() -> None:
    data = _file()
    result = profile_uploaded_safetensors(data, activation_tensor_name="activations", weight_tensor_name="weights", svd_rank=2)
    assert result["telemetry_mode"] == "uploaded_safetensors_tensors"
    assert result["claims_allowed"] is False
    assert result["source_sha256"] == hashlib.sha256(data).hexdigest()
    assert result["tensor_metadata"]["activation_samples"] == 3
    assert result["tensor_metadata"]["input_channels"] == 3
    assert len(result["channels"]) == 3
    assert all("kurtosis" in row["activation"] and "outlier_ratio_x" in row["weight"] for row in result["channels"])
    assert all(row["smoothquant_scale"] > 0 and row["awq_salience_scale"] > 0 for row in result["channels"])
    assert result["calibration_candidates"]["svdquant"]["rank"] == 2
    assert result["calibration_candidates"]["svdquant"]["seed"] == int(result["source_sha256"][:8], 16)


def test_safetensors_rejects_bad_keys_shapes_nonfinite_and_pickle_files() -> None:
    data = _file()
    with pytest.raises(ValueError, match="key not found"):
        profile_uploaded_safetensors(data, activation_tensor_name="missing", weight_tensor_name="weights")
    with pytest.raises(ValueError, match="does not match"):
        profile_uploaded_safetensors(_file(weights=np.ones((4, 2), dtype=np.float32)),
                                     activation_tensor_name="activations", weight_tensor_name="weights")
    bad = np.array([[1.0, np.nan, 3.0], [3, 2, 1]], dtype=np.float32)
    with pytest.raises(ValueError, match="non-finite"):
        profile_uploaded_safetensors(_file(activation=bad), activation_tensor_name="activations", weight_tensor_name="weights")
    with pytest.raises(ValueError, match="empty dimension"):
        profile_uploaded_safetensors(_file(activation=np.empty((0, 3), dtype=np.float32)), activation_tensor_name="activations", weight_tensor_name="weights")
    with pytest.raises(ValueError, match="absolute value limit"):
        profile_uploaded_safetensors(_file(activation=np.array([[1e30, 2, 3]], dtype=np.float64)), activation_tensor_name="activations", weight_tensor_name="weights")
    with pytest.raises(ValueError, match="between 1 byte"):
        profile_uploaded_safetensors(b"x" * (MAX_FILE_BYTES + 1), activation_tensor_name="activations", weight_tensor_name="weights")
    with pytest.raises(ValueError, match="invalid Safetensors"):
        profile_uploaded_safetensors(b"not a pickle or safetensors file", activation_tensor_name="a", weight_tensor_name="w")


def test_uploaded_tensor_api_audits_hash_metadata_and_rejects_pt_extension() -> None:
    data = _file()
    client = TestClient(app)
    response = client.post("/api/v1/quant/profile-safetensors", params={
        "filename": "C:\\tmp\\layer.safetensors", "activation_tensor_name": "activations",
        "weight_tensor_name": "weights", "svd_rank": 2,
    }, content=data, headers={"content-type": "application/octet-stream"})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["source_name"] == "layer.safetensors"
    assert result["source_sha256"] == hashlib.sha256(data).hexdigest()
    assert result["run_id"] > 0
    ledger = client.get("/api/v1/ledger/runs?module=uploaded_tensor_profile").json()
    assert any(row["summary"]["source_sha256"] == result["source_sha256"] for row in ledger["runs"])

    rejected = client.post("/api/v1/quant/profile-safetensors", params={
        "filename": "model.pt", "activation_tensor_name": "activations", "weight_tensor_name": "weights",
    }, content=data, headers={"content-type": "application/octet-stream"})
    assert rejected.status_code == 415


def test_cross_domain_mission_synthesis_requires_multiple_themes_and_records_receipt() -> None:
    client = TestClient(app)
    signals = client.get("/api/v1/knowledge/frontier-signals").json()["signals"]
    by_slug = {signal["slug"]: signal for signal in signals}
    assert "test-time-search-coverage" in by_slug and "mpc-learned-dynamics-safety" in by_slug
    response = client.post("/api/v1/knowledge/cross-domain-missions", json={
        "signal_slugs": ["test-time-search-coverage", "mpc-learned-dynamics-safety"],
    })
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["claims_allowed"] is False
    assert result["telemetry_mode"] == "simulated_physics_kernel"
    assert result["research_source_mode"] == "frontier_signal_atlas_live"
    assert {row["theme_id"] for row in result["source_signals"]} == {
        "test_time_compute_and_self_improvement", "physical_ai_control_and_world_models",
    }
    assert result["run_id"] > 0
    assert all(candidate["hourly_fleet_cost_usd"] > 0 for candidate in result["candidates"])
    ledger = client.get("/api/v1/ledger/runs?module=cross_domain_mission_compile").json()
    assert any(row["id"] == result["run_id"] for row in ledger["runs"])
    same_theme = client.post("/api/v1/knowledge/cross-domain-missions", json={
        "signal_slugs": ["test-time-search-coverage", "verifier-proxy-hacking"],
    })
    assert same_theme.status_code == 422
    unknown = client.post("/api/v1/knowledge/cross-domain-missions", json={
        "signal_slugs": ["test-time-search-coverage", "unknown-signal"],
    })
    assert unknown.status_code == 422
