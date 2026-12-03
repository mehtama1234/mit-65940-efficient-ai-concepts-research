export interface RooflinePoint {
  hardware_id: string;
  hardware_name: string;
  peak_tflops: number;
  hbm_bw_tb_s: number;
  ridge_point_flops_per_byte: number;
  batch_tokens: number;
  arithmetic_intensity: number;
  achieved_tflops: number;
  utilization_pct: number;
  regime: "memory_bound" | "compute_bound";
}

export interface RooflineResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  hardware_id: string;
  ridge_point_flops_per_byte: number;
  peak_tflops: number;
  hbm_bw_tb_s: number;
  points: RooflinePoint[];
  flash_attention: {
    seq_len: number;
    head_dim: number;
    naive_hbm_mb: number;
    flash_hbm_mb: number;
    reduction_x: number;
  };
}

export interface ServingTick {
  ts_offset_s: number;
  hour: number;
  concurrency: number;
  prompt_len: number;
  prefix_hit_rate: number;
  phase_label: string;
  arithmetic_intensity: number;
  compute_utilization_pct: number;
  regime: string;
  hbm_util_pct: number;
  speculation_on: boolean;
  pd_disaggregated: boolean;
  circuit_breaker_tripped: boolean;
  static_coloc: { ttft_ms: number; tpot_ms: number; goodput_tok_s: number };
  static_pd_spec: { ttft_ms: number; tpot_ms: number; goodput_tok_s: number };
  regime_aware: { ttft_ms: number; tpot_ms: number; goodput_tok_s: number };
}

export interface RegimeEvent {
  ts_offset_s: number;
  from_policy: string;
  to_policy: string;
  trigger_metric: string;
  reason: string;
}

export interface ServingSimResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  run_id?: number;
  summary: {
    hardware_name: string;
    goodput_gain_vs_coloc_pct: number;
    goodput_gain_vs_best_static_pct: number;
    cost_per_million_tokens_usd: number;
    speculation_active_pct: number;
    kv_waste_contiguous_pct: number;
    kv_waste_paged_pct: number;
    duo_kv_reduction_x: number;
    total_policy_switches: number;
    kill_criterion_passed: boolean;
  };
  kv_paging: {
    contiguous_waste_pct: number;
    paged_waste_pct: number;
    batch_capacity_gain_x: number;
    sample_requests: { id: number; used_tokens: number; contig_reserved: number; paged_reserved: number }[];
  };
  ticks: ServingTick[];
  events: RegimeEvent[];
}

export interface QuantRecipe {
  method: string;
  mse: number;
  mse_reduction_x: number;
  memory_gb: number;
  decode_speedup_x: number;
  est_task_accuracy_drop_pct: number;
  eval_gate: "PASS" | "WARN" | "BLOCK";
  kernel_config: Record<string, unknown>;
}

export interface QuantCompileResponse {
  telemetry_mode: string;
  model_family: string;
  outlier_magnitude_x: number;
  alpha: number;
  channels_before: number[];
  channels_after_smoothquant: number[];
  winner: QuantRecipe;
  recipes: QuantRecipe[];
  sparsity_comparison: {
    dense_mb: number;
    csr_mb: number;
    nm24_mb: number;
    csr_speedup_x: number;
    nm24_speedup_x: number;
  };
}

export interface EdgeSynthResponse {
  telemetry_mode: string;
  flash_budget_kb: number;
  sram_budget_kb: number;
  latency_budget_ms: number;
  weights_flash_kb: number;
  full_frame_peak_sram_kb: number;
  optimized_peak_sram_kb: number;
  peak_sram_reduction_x: number;
  fits_sram: boolean;
  fits_latency: boolean;
  estimated_latency_ms: number;
  patch_grid: string;
  tinyengine_codegen: string;
  ofa_training_savings_x: number;
  waterfall: { stage: string; full_frame_kb: number; optimized_kb: number; exceeds_sram: boolean }[];
}

export interface ClusterPlanResponse {
  telemetry_mode: string;
  mode: "pretrain" | "posttrain";
  model_params_b: number;
  num_gpus?: number;
  dp?: number;
  tp?: number;
  pp?: number;
  zero_stage?: number;
  collective?: string;
  unsharded_state_gb?: number;
  zero3_state_per_gpu_gb?: number;
  estimated_hbm_per_gpu_gb?: number;
  fits_hbm?: boolean;
  pipeline_bubble_pct?: number;
  ring_vs_param_server_bw_advantage_x?: number;
  gpu_hbm_gb?: number;
  full_finetune_gb?: number;
  lora_fp16_gb?: number;
  qlora_4bit_gb?: number;
  qlora_reduction_x?: number;
  fits_single_gpu_qlora?: boolean;
  recommended_recipe?: string;
}

export interface KnowledgeGraphResponse {
  counts: { papers: number; mml_packets: number; labs: number; products: number };
  papers: {
    id: string;
    title: string;
    year: string;
    venue_or_source: string;
    fundamental_limit: string;
    core_mechanism: string;
    measured_or_structural_gain: string;
    failure_mode: string;
    north_star_products: string[];
  }[];
  mml_packets: {
    slug: string;
    title: string;
    question_and_purpose: string;
    layer_1_plain_answer: string;
    fundamental_limit: string;
    disproof_test: string;
    transfer: { scenario?: string; question?: string };
    rubric: { strong?: string; partial?: string; misconception?: string };
  }[];
  labs: { lab_id: string; topic: string; fundamental_limit: string; takeaway: string }[];
  products: { slug: string; title: string; path: string }[];
}
