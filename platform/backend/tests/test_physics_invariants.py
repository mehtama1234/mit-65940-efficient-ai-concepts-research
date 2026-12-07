"""Non-negotiable MIT 6.5940 physics invariants (all 6 core bounds)."""
from app.physics.cluster import plan_cluster
from app.physics.compression import compare_sparsity, evaluate_quant_recipes
from app.physics.edge import solve_edge_deployment
from app.physics.roofline import compute_roofline, flash_attention_traffic


def test_invariant_1_roofline_and_flashattention():
    b1 = compute_roofline("h100_sxm_80gb", batch_tokens=1, hidden_dim=4096)
    b512 = compute_roofline("h100_sxm_80gb", batch_tokens=512, hidden_dim=4096)
    flash = flash_attention_traffic(seq_len=4096, head_dim=128)
    assert b1["utilization_pct"] < 1.0
    assert b1["regime"] == "memory_bound"
    assert b512["utilization_pct"] >= 90.0
    assert b512["regime"] == "compute_bound"
    assert flash["reduction_x"] >= 15.0


def test_invariant_2_sparsity_csr_vs_2_4():
    sp = compare_sparsity(matrix_dim=4096, sparsity=0.5)
    assert sp["csr_mb"] > sp["dense_mb"]
    assert sp["nm24_mb"] < sp["dense_mb"]
    assert sp["nm24_speedup_x"] > 1.5
    assert sp["csr_speedup_x"] < 1.0


def test_invariant_3_outlier_quantization():
    res = evaluate_quant_recipes(outlier_magnitude_x=50.0, target_bits=4, alpha=0.5)
    by_name = {r["method"]: r for r in res["recipes"]}
    tensor_mse = by_name["Per-Tensor INT4"]["synthetic_output_mse"]
    g16_mse = by_name["Per-Group (G=16) INT4"]["synthetic_output_mse"]
    smooth_row = next(r for r in res["recipes"] if r["method"].startswith("SmoothQuant"))
    assert smooth_row["synthetic_mse_reduction_x"] >= 10.0
    assert res["evidence_class"] == "simulated"
    assert res["task_quality_evaluated"] is False
    assert res["claims_allowed"] is False
    assert not any("accuracy_drop" in key or key == "eval_gate" for row in res["recipes"] for key in row)
    assert g16_mse < tensor_mse


def test_invariant_5_tinyml_sram_wall():
    no_patch = solve_edge_deployment(sram_budget_kb=256.0, enable_patch_inference=False)
    with_patch = solve_edge_deployment(sram_budget_kb=256.0, enable_patch_inference=True)
    assert no_patch["fits_sram"] is False
    assert no_patch["optimized_peak_sram_kb"] > 256.0
    assert with_patch["fits_sram"] is True
    assert with_patch["optimized_peak_sram_kb"] <= 256.0


def test_invariant_6_qlora_and_distributed_bounds():
    qlora = plan_cluster(mode="posttrain", model_params_b=32.0, gpu_hbm_gb=48.0)
    assert qlora["qlora_4bit_gb"] < 25.0
    assert qlora["fits_single_gpu_qlora"] is True

    pre = plan_cluster(mode="pretrain", model_params_b=70.0, num_gpus=64, gpus_per_node=8, microbatches=48)
    assert pre["zero3_state_per_gpu_gb"] < 20.0
    assert pre["pipeline_bubble_pct"] < 15.0
    assert pre["tp"] <= 8
