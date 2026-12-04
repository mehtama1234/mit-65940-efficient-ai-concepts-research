"""Unit and API tests for RooflineOS v2 upgrades: tensor_profiler, FastGen visual/plan, and live_adapter."""
from __future__ import annotations

import http.server
import threading
from fastapi.testclient import TestClient

from app.main import app
from app.physics.tensor_profiler import profile_real_tensors
from app.physics.visual import plan_visual_generation
from app.services.live_adapter import LiveMetricsAdapter, parse_prometheus_text


def test_tensor_profiler_transformer_and_mobilenet():
    tf = profile_real_tensors(architecture="transformer_block", outlier_magnitude_x=50.0, target_bits=4, alpha=0.5)
    assert tf["telemetry_mode"] == "measured_synthetic_tensors"
    assert tf["claims_allowed"] is False
    assert tf["tensor_shapes"]["activations"] == [24, 128]
    assert tf["tensor_shapes"]["weights"] == [128, 64]
    # Heavy channel outliers must produce high measured kurtosis >> 3 (Gaussian baseline)
    assert tf["activation_stats"]["kurtosis"] > 15.0
    assert tf["activation_stats"]["outlier_ratio_x"] > 20.0

    by_prefix = {m["method"].split(" ")[0]: m for m in tf["methods"]}
    assert by_prefix["SVDQuant"]["output_mse"] < by_prefix["Per-Tensor"]["output_mse"]
    assert by_prefix["AWQ"]["output_mse"] < by_prefix["Per-Tensor"]["output_mse"]
    assert by_prefix["SmoothQuant"]["output_mse"] < by_prefix["Per-Tensor"]["output_mse"]
    assert by_prefix["Per-Group"]["output_mse"] < by_prefix["Per-Tensor"]["output_mse"]

    mn = profile_real_tensors(architecture="mobilenetv2_stage", outlier_magnitude_x=40.0, target_bits=4)
    assert mn["architecture"] == "mobilenetv2_stage"
    assert mn["tensor_shapes"]["activations"] == [24, 64]
    assert len(mn["methods"]) == 5


def test_visual_fastgen_physics_invariants():
    base_8x = plan_visual_generation(resolution=1024, dcae_factor=8, attention_mode="softmax", enable_svdquant_w4a4=False)
    dcae_32x_sana = plan_visual_generation(resolution=1024, dcae_factor=32, attention_mode="sana_linear", enable_svdquant_w4a4=True)
    dcae_64x = plan_visual_generation(resolution=2048, dcae_factor=64, attention_mode="sana_linear", enable_svdquant_w4a4=True)
    radial_vid = plan_visual_generation(resolution=1024, dcae_factor=32, attention_mode="radial_video", video_frames=64, enable_svdquant_w4a4=True)
    var_hart = plan_visual_generation(resolution=1024, dcae_factor=32, attention_mode="sana_linear", generation_paradigm="var_hart", denoise_steps=30)

    # DC-AE 32x vs 8x gives 16x token reduction and 256x quadratic attention reduction
    assert base_8x["token_reduction_x"] == 1.0
    assert dcae_32x_sana["token_reduction_x"] == 16.0
    assert dcae_32x_sana["quadratic_attn_reduction_x"] == 256.0
    assert dcae_32x_sana["sana_linear_gflops"] < dcae_32x_sana["softmax_gflops_dcae"]
    assert dcae_32x_sana["optimized_vram_gb"] < base_8x["fp16_vram_gb"]

    # DC-AE 64x gives 64x token reduction and 4096x quadratic reduction
    assert dcae_64x["token_reduction_x"] == 64.0
    assert dcae_64x["quadratic_attn_reduction_x"] == 4096.0

    # Radial Attention on long video is strictly sparser than dense softmax
    assert radial_vid["video_frames"] == 64
    assert radial_vid["radial_sparsity_pct"] > 50.0
    assert radial_vid["radial_video_gflops"] < radial_vid["softmax_gflops_dcae"]

    # VAR/HART uses 10 next-scale steps
    assert var_hart["effective_steps"] == 10


def test_prometheus_text_parser_and_live_adapter(monkeypatch):
    sample_prom = """
# HELP vllm:num_requests_running Number of requests currently running on GPU.
# TYPE vllm:num_requests_running gauge
vllm:num_requests_running{model_name="llama-3-70b"} 36.0
# HELP vllm:num_requests_waiting Number of requests waiting in queue.
# TYPE vllm:num_requests_waiting gauge
vllm:num_requests_waiting{model_name="llama-3-70b"} 7
# HELP vllm:gpu_cache_usage_perc GPU KV-cache usage. 1 means 100 percent usage.
# TYPE vllm:gpu_cache_usage_perc gauge
vllm:gpu_cache_usage_perc{model_name="llama-3-70b"} 0.74
vllm:time_to_first_token_seconds{model_name="llama-3-70b"} 0.145
vllm:time_per_output_token_seconds{model_name="llama-3-70b"} 0.022
roofline_avg_prompt_len 2048
roofline_concurrency 36
"""
    parsed = parse_prometheus_text(sample_prom)
    assert parsed["vllm:num_requests_running"] == 36.0
    assert parsed["vllm:num_requests_waiting"] == 7.0
    assert abs(parsed["vllm:gpu_cache_usage_perc"] - 0.74) < 1e-6
    assert parsed["roofline_concurrency"] == 36.0

    # Spin up a tiny ephemeral local HTTP server returning sample_prom
    class _PromHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            payload = sample_prom.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format, *args):
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), _PromHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        monkeypatch.setenv("ROOFLINE_PROMETHEUS_ALLOWED_ORIGINS", f"http://127.0.0.1:{port}")
        live = LiveMetricsAdapter.fetch(prometheus_url=f"http://127.0.0.1:{port}/metrics", hardware_id="h100_sxm_80gb")
        assert live["telemetry_mode"] == "live_prometheus"
        assert live["fallback_used"] is False
        assert live["metrics"]["concurrency"] == 36
        assert live["metrics"]["queue_depth"] == 7
        assert live["metrics"]["kv_cache_usage_pct"] == 74.0
        # Concurrency 36 >= H100 b_spec_off (24) => speculation MUST be OFF
        assert live["recommended_policy"]["speculation_on"] is False
    finally:
        server.shutdown()
        server.server_close()

    # Fallback when URL is absent or unreachable
    fb_none = LiveMetricsAdapter.fetch(prometheus_url=None)
    assert fb_none["telemetry_mode"] == "simulated_fallback"
    assert fb_none["fallback_used"] is True

    fb_bad = LiveMetricsAdapter.fetch(prometheus_url="http://127.0.0.1:1/unreachable", timeout_s=0.3)
    assert fb_bad["telemetry_mode"] == "simulated_fallback"
    assert fb_bad["fallback_used"] is True


def test_live_metrics_adapter_allowlists_origins_rejects_redirects_and_caps_response(monkeypatch):
    target_hits = []

    class _TargetHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            target_hits.append(self.path)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"vllm:num_requests_running 1\n")

        def log_message(self, format, *args):
            return

    target_server = http.server.HTTPServer(("127.0.0.1", 0), _TargetHandler)
    target_thread = threading.Thread(target=target_server.serve_forever, daemon=True)
    target_thread.start()

    class _RedirectHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{target_server.server_port}/metrics")
            self.end_headers()

        def log_message(self, format, *args):
            return

    redirect_server = http.server.HTTPServer(("127.0.0.1", 0), _RedirectHandler)
    redirect_thread = threading.Thread(target=redirect_server.serve_forever, daemon=True)
    redirect_thread.start()
    try:
        monkeypatch.setenv("ROOFLINE_PROMETHEUS_ALLOWED_ORIGINS", f"http://127.0.0.1:{redirect_server.server_port}")
        redirected = LiveMetricsAdapter.fetch(
            prometheus_url=f"http://127.0.0.1:{redirect_server.server_port}/metrics"
        )
        assert redirected["telemetry_mode"] == "simulated_fallback"
        assert redirected["fallback_reason"] == "prometheus_redirect_rejected"
        assert target_hits == []

        class _LargeHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                payload = b"x" * 1_000_001
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, format, *args):
                return

        large_server = http.server.HTTPServer(("127.0.0.1", 0), _LargeHandler)
        large_thread = threading.Thread(target=large_server.serve_forever, daemon=True)
        large_thread.start()
        try:
            monkeypatch.setenv("ROOFLINE_PROMETHEUS_ALLOWED_ORIGINS", f"http://127.0.0.1:{large_server.server_port}")
            oversized = LiveMetricsAdapter.fetch(
                prometheus_url=f"http://127.0.0.1:{large_server.server_port}/metrics"
            )
            assert oversized["telemetry_mode"] == "simulated_fallback"
            assert oversized["fallback_reason"] == "prometheus_response_exceeds_1mb"
        finally:
            large_server.shutdown()
            large_server.server_close()
    finally:
        redirect_server.shutdown()
        redirect_server.server_close()
        target_server.shutdown()
        target_server.server_close()


def test_live_metrics_adapter_rejects_non_allowlisted_targets_without_requesting_them(monkeypatch):
    monkeypatch.delenv("ROOFLINE_PROMETHEUS_ALLOWED_ORIGINS", raising=False)
    blocked = LiveMetricsAdapter.fetch(prometheus_url="http://169.254.169.254/latest/meta-data/")
    assert blocked["telemetry_mode"] == "simulated_fallback"
    assert blocked["fallback_reason"] == "prometheus_path_must_be_metrics"

    unapproved_origin = LiveMetricsAdapter.fetch(prometheus_url="http://169.254.169.254/metrics")
    assert unapproved_origin["telemetry_mode"] == "simulated_fallback"
    assert unapproved_origin["fallback_reason"] == "prometheus_origin_not_allowlisted"


def test_live_metrics_adapter_preserves_missing_metrics_as_unavailable():
    snapshot = LiveMetricsAdapter._extract_snapshot(
        parsed={"vllm:num_requests_running": 12.0},
        source_url="http://example.invalid/metrics",
        hardware_id="h100_sxm_80gb",
    )

    assert snapshot["telemetry_mode"] == "live_prometheus"
    assert snapshot["metrics"]["queue_depth"] is None
    assert snapshot["metrics"]["ttft_ms"] is None
    assert snapshot["metrics"]["tpot_ms"] is None
    assert snapshot["metrics"]["kv_cache_usage_pct"] is None
    assert snapshot["metrics"]["avg_prompt_len"] is None
    assert snapshot["metric_availability"] == {
        "concurrency": True,
        "queue_depth": False,
        "kv_cache_usage_pct": False,
        "avg_prompt_len": False,
        "ttft_ms": False,
        "tpot_ms": False,
    }
    assert snapshot["recommendation_available"] is False
    assert snapshot["recommended_policy"] is None


def test_v2_api_endpoints():
    with TestClient(app) as client:
        r = client.post(
            "/api/v1/quant/profile-tensors",
            json={"architecture": "transformer_block", "outlier_magnitude_x": 50.0, "target_bits": 4, "alpha": 0.5},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["activation_stats"]["kurtosis"] > 15.0
        assert len(body["methods"]) == 5

        r = client.post(
            "/api/v1/visual/plan",
            json={"resolution": 2048, "dcae_factor": 32, "attention_mode": "sana_linear", "enable_svdquant_w4a4": True},
        )
        assert r.status_code == 200
        vbody = r.json()
        assert vbody["token_reduction_x"] == 16.0
        assert len(vbody["comparisons"]) == 3

        r = client.get("/api/v1/serving/live-metrics")
        assert r.status_code == 200
        lbody = r.json()
        assert lbody["fallback_used"] is True
        assert "concurrency" in lbody["metrics"]
