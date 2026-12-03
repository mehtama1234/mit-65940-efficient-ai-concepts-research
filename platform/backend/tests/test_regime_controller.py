"""Invariant 4: Regime controller hysteresis deadband, anti-thrashing, circuit breaker, and goodput/$."""
from app.services.regime_controller import ControllerState, run_serving_simulation, step_controller


def test_invariant_4_hysteresis_deadband_and_shutdown():
    st = ControllerState(speculation_on=True, pd_disaggregated=False)
    # Inside deadband [19..23] -> must NOT toggle OFF
    st1, ev1 = step_controller(st, ts_s=100, concurrency=21, prompt_len=2048, hardware_id="h100_sxm_80gb", slo_ttft_ms=500.0)
    assert st1.speculation_on is True
    assert not any("speculation" in e["to_policy"] for e in ev1)

    # Crosses b_off = 24 -> MUST toggle OFF
    st2, ev2 = step_controller(st1, ts_s=200, concurrency=24, prompt_len=2048, hardware_id="h100_sxm_80gb", slo_ttft_ms=500.0)
    assert st2.speculation_on is False
    assert any(e["to_policy"] == "speculation=OFF" for e in ev2)

    # Drops into deadband [19..23] -> MUST stay OFF (anti-thrashing)
    st3, ev3 = step_controller(st2, ts_s=300, concurrency=20, prompt_len=2048, hardware_id="h100_sxm_80gb", slo_ttft_ms=500.0)
    assert st3.speculation_on is False

    # Drops to <= 18 -> toggles back ON
    st4, ev4 = step_controller(st3, ts_s=400, concurrency=16, prompt_len=2048, hardware_id="h100_sxm_80gb", slo_ttft_ms=500.0)
    assert st4.speculation_on is True
    assert any(e["to_policy"] == "speculation=ON" for e in ev4)


def test_kv_migration_circuit_breaker():
    st = ControllerState(speculation_on=False, pd_disaggregated=True, last_pd_switch_s=0)
    # Huge prompt -> KV transfer > 15ms -> circuit breaker trips back to colocated
    st_next, evs = step_controller(st, ts_s=100, concurrency=20, prompt_len=16384, hardware_id="h100_sxm_80gb", slo_ttft_ms=500.0)
    assert st_next.circuit_breaker_tripped is True
    assert st_next.pd_disaggregated is False
    assert any("circuit_breaker_tripped" in e["reason"] for e in evs)


def test_diurnal_simulation_beats_static():
    sim = run_serving_simulation(hardware_id="h100_sxm_80gb", num_gpus=8)
    assert sim["telemetry_mode"] == "simulated_physics_kernel"
    assert sim["claims_allowed"] is False
    assert sim["summary"]["goodput_gain_vs_coloc_pct"] > 0.0
    assert sim["summary"]["kv_waste_paged_pct"] < 5.0
    assert len(sim["events"]) >= 2
