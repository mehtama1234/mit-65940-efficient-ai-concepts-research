"""Closed-loop Regime-Aware Serving Controller with hysteresis deadband, PD dwell time, and KV-transfer circuit breaker."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.config import get_hardware
from app.physics.roofline import compute_roofline
from app.physics.serving import duo_attention_kv, evaluate_step_latency, simulate_kv_paging


@dataclass
class ControllerState:
    speculation_on: bool = True
    pd_disaggregated: bool = False
    last_pd_switch_s: int = -999
    circuit_breaker_tripped: bool = False


def generate_diurnal_trace(profile: str = "mixed_chat_and_coding_agents") -> list[dict[str, Any]]:
    """Deterministic 24-tick (hourly) diurnal trace spanning low-batch coding -> high-batch chat -> long-context agents."""
    # (hour, concurrency, prompt_len, prefix_hit_rate, label)
    if profile == "coding_agents_heavy":
        pts = [
            (0, 2, 4096, 0.55, "Night solo agent"),
            (2, 4, 6144, 0.60, "Early CI bots"),
            (4, 6, 8192, 0.65, "Pre-dawn agent sweep"),
            (6, 12, 6144, 0.55, "Morning standup"),
            (8, 22, 8192, 0.50, "Dev ramp-up (deadband)"),
            (10, 38, 12288, 0.60, "Peak agent loop"),
            (12, 48, 16384, 0.65, "Midday saturation"),
            (14, 56, 12288, 0.58, "Afternoon peak"),
            (16, 30, 8192, 0.52, "Late afternoon"),
            (18, 20, 6144, 0.48, "Evening cooldown (deadband)"),
            (20, 10, 4096, 0.45, "Evening solo"),
            (22, 4, 4096, 0.50, "Late night"),
        ]
    else:
        pts = [
            (0, 2, 1024, 0.25, "Quiet midnight solo"),
            (2, 4, 1536, 0.30, "Early low-batch"),
            (4, 8, 2048, 0.35, "Pre-morning ramp"),
            (6, 14, 2048, 0.38, "Morning chat"),
            (8, 21, 3072, 0.42, "Ramp into deadband"),
            (10, 34, 4096, 0.45, "Mid-morning peak"),
            (12, 52, 6144, 0.50, "Midday high concurrency"),
            (14, 60, 4096, 0.48, "Peak saturation"),
            (16, 28, 6144, 0.52, "Afternoon agent burst"),
            (18, 20, 8192, 0.55, "Evening deadband"),
            (20, 12, 4096, 0.45, "Evening low-batch"),
            (22, 4, 2048, 0.35, "Night solo"),
        ]
    return [
        {
            "ts_offset_s": h * 3600,
            "hour": h,
            "concurrency": c,
            "prompt_len": p,
            "prefix_hit_rate": hit,
            "phase_label": lbl,
        }
        for h, c, p, hit, lbl in pts
    ]


def step_controller(
    state: ControllerState,
    ts_s: int,
    concurrency: int,
    prompt_len: int,
    hardware_id: str,
    slo_ttft_ms: float,
    num_gpus: int = 8,
    min_dwell_s: int = 30,
) -> tuple[ControllerState, list[dict[str, Any]]]:
    """Apply strict hysteresis rules + circuit breaker and return updated state + audit events."""
    hw = get_hardware(hardware_id)
    b_off = int(hw["b_spec_off"])  # 24 on H100
    b_on = int(b_off * 0.75)       # 18 on H100 -> deadband [19..23]
    events: list[dict[str, Any]] = []

    new_spec = state.speculation_on
    if state.speculation_on and concurrency >= b_off:
        new_spec = False
        events.append({
            "ts_offset_s": ts_s,
            "from_policy": "speculation=ON",
            "to_policy": "speculation=OFF",
            "trigger_metric": f"concurrency={concurrency} >= {b_off}",
            "reason": "Compute-saturation guard: disabling speculation before high-batch 0.5x regression.",
        })
    elif (not state.speculation_on) and concurrency <= b_on:
        new_spec = True
        events.append({
            "ts_offset_s": ts_s,
            "from_policy": "speculation=OFF",
            "to_policy": "speculation=ON",
            "trigger_metric": f"concurrency={concurrency} <= {b_on}",
            "reason": "Memory-bound low-batch regime: enabling lossless MTP/EAGLE-3 speculation.",
        })

    # PD Disaggregation guard + KV-transfer circuit breaker (>15ms or >10% of TTFT SLO)
    est_kv_xfer_ms = prompt_len * 0.0022
    cb_tripped = est_kv_xfer_ms > 15.0 or est_kv_xfer_ms > (0.10 * slo_ttft_ms)
    want_pd = (num_gpus >= 4) and (concurrency >= 16 or prompt_len >= 4096) and (not cb_tripped)
    new_pd = state.pd_disaggregated
    new_last_pd = state.last_pd_switch_s

    if cb_tripped and state.pd_disaggregated:
        new_pd = False
        new_last_pd = ts_s
        events.append({
            "ts_offset_s": ts_s,
            "from_policy": "pd=DISAGGREGATED",
            "to_policy": "pd=COLOCATED",
            "trigger_metric": f"kv_xfer={est_kv_xfer_ms:.1f}ms > 15ms",
            "reason": "circuit_breaker_tripped: KV transfer overhead exceeded safe threshold.",
        })
    elif want_pd != state.pd_disaggregated and (ts_s - state.last_pd_switch_s) >= min_dwell_s:
        new_pd = want_pd
        new_last_pd = ts_s
        events.append({
            "ts_offset_s": ts_s,
            "from_policy": "pd=DISAGGREGATED" if state.pd_disaggregated else "pd=COLOCATED",
            "to_policy": "pd=DISAGGREGATED" if new_pd else "pd=COLOCATED",
            "trigger_metric": f"concurrency={concurrency}, prompt={prompt_len}",
            "reason": "Dwell-guarded PD pool transition for TTFT/TPOT tail isolation.",
        })

    next_state = ControllerState(
        speculation_on=new_spec,
        pd_disaggregated=new_pd,
        last_pd_switch_s=new_last_pd,
        circuit_breaker_tripped=cb_tripped,
    )
    return next_state, events


def run_serving_simulation(
    hardware_id: str = "h100_sxm_80gb",
    num_gpus: int = 8,
    model_params_b: float = 70.0,
    slo_ttft_ms: float = 500.0,
    slo_tpot_ms: float = 40.0,
    workload_profile: str = "mixed_chat_and_coding_agents",
    kv_block_size: int = 16,
    enable_duo_attention: bool = True,
    retrieval_head_ratio: float = 0.25,
) -> dict[str, Any]:
    hw = get_hardware(hardware_id)
    trace = generate_diurnal_trace(workload_profile)
    kv_sim = simulate_kv_paging(num_requests=64, max_seq=2048, block_size=kv_block_size)
    duo_sim = duo_attention_kv(context_tokens=131072, retrieval_ratio=retrieval_head_ratio)

    state = ControllerState(speculation_on=True, pd_disaggregated=False, last_pd_switch_s=-999)
    ticks = []
    all_events: list[dict[str, Any]] = []

    goodput_static_coloc = 0.0
    goodput_static_pd_spec = 0.0
    goodput_regime = 0.0
    spec_on_ticks = 0

    for pt in trace:
        state, evs = step_controller(
            state,
            ts_s=pt["ts_offset_s"],
            concurrency=pt["concurrency"],
            prompt_len=pt["prompt_len"],
            hardware_id=hardware_id,
            slo_ttft_ms=slo_ttft_ms,
            num_gpus=num_gpus,
        )
        all_events.extend(evs)
        if state.speculation_on:
            spec_on_ticks += 1

        rf = compute_roofline(hardware_id=hardware_id, batch_tokens=pt["concurrency"])
        a_lat = evaluate_step_latency(hardware_id, pt["concurrency"], pt["prompt_len"], speculation_on=False, pd_disaggregated=False, prefix_hit_rate=pt["prefix_hit_rate"])
        b_lat = evaluate_step_latency(hardware_id, pt["concurrency"], pt["prompt_len"], speculation_on=True, pd_disaggregated=True, prefix_hit_rate=pt["prefix_hit_rate"])
        c_lat = evaluate_step_latency(hardware_id, pt["concurrency"], pt["prompt_len"], speculation_on=state.speculation_on, pd_disaggregated=state.pd_disaggregated, prefix_hit_rate=pt["prefix_hit_rate"])

        def slo_goodput(lat: dict, conc: int) -> float:
            ok = (lat["ttft_ms"] <= slo_ttft_ms) and (lat["tpot_ms"] <= slo_tpot_ms)
            tok_s = (1000.0 / max(lat["tpot_ms"], 1.0)) * conc
            return tok_s if ok else tok_s * 0.25  # heavy penalty for SLO violation

        ga = slo_goodput(a_lat, pt["concurrency"])
        gb = slo_goodput(b_lat, pt["concurrency"])
        gc = slo_goodput(c_lat, pt["concurrency"])
        goodput_static_coloc += ga
        goodput_static_pd_spec += gb
        goodput_regime += gc

        hbm_util = min(96.0, round(32.0 + pt["concurrency"] * 0.95 * (0.45 if enable_duo_attention else 1.0), 1))
        ticks.append({
            **pt,
            "arithmetic_intensity": rf["arithmetic_intensity"],
            "compute_utilization_pct": rf["utilization_pct"],
            "regime": rf["regime"],
            "hbm_util_pct": hbm_util,
            "speculation_on": state.speculation_on,
            "pd_disaggregated": state.pd_disaggregated,
            "circuit_breaker_tripped": state.circuit_breaker_tripped,
            "static_coloc": {**a_lat, "goodput_tok_s": round(ga, 1)},
            "static_pd_spec": {**b_lat, "goodput_tok_s": round(gb, 1)},
            "regime_aware": {**c_lat, "goodput_tok_s": round(gc, 1)},
        })

    best_static = max(goodput_static_coloc, goodput_static_pd_spec, 1.0)
    gain_vs_best_static_pct = round(100.0 * (goodput_regime - best_static) / best_static, 1)
    gain_vs_coloc_pct = round(100.0 * (goodput_regime - goodput_static_coloc) / max(goodput_static_coloc, 1.0), 1)
    avg_regime_tok_s = goodput_regime / len(trace)
    hourly_fleet_usd = hw["hourly_usd"] * num_gpus
    cost_per_m_tokens = round((hourly_fleet_usd / max(avg_regime_tok_s * 3600.0, 1.0)) * 1e6, 3)

    summary = {
        "hardware_name": hw["name"],
        "goodput_gain_vs_coloc_pct": gain_vs_coloc_pct,
        "goodput_gain_vs_best_static_pct": gain_vs_best_static_pct,
        "cost_per_million_tokens_usd": cost_per_m_tokens,
        "speculation_active_pct": round(100.0 * spec_on_ticks / len(trace), 1),
        "kv_waste_contiguous_pct": kv_sim["contiguous_waste_pct"],
        "kv_waste_paged_pct": kv_sim["paged_waste_pct"],
        "duo_kv_reduction_x": duo_sim["reduction_x"] if enable_duo_attention else 1.0,
        "total_policy_switches": len(all_events),
        "kill_criterion_passed": gain_vs_best_static_pct >= 15.0,
    }
    return {
        "telemetry_mode": "simulated_physics_kernel",
        "claims_allowed": False,
        "summary": summary,
        "kv_paging": kv_sim,
        "duo_attention": duo_sim,
        "ticks": ticks,
        "events": all_events,
    }
