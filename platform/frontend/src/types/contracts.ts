export interface LiveRouterBenchResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  run_id: number;
  summary: {
    total_requests: number;
    p50_ms: number;
    p95_ms: number;
    p99_ms: number;
    prefix_hits: number;
    prefix_hit_rate_pct: number;
    speculation_on_requests: number;
    speculation_off_requests: number;
    speculation_toggles: number;
    worker_distribution: Record<string, number>;
  };
  parsed_prometheus: Record<string, number>;
  prometheus_metrics: string;
}

export interface RouterFleetResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  ok: boolean;
  targets: Array<{ target: string; ok: boolean; status?: Record<string, unknown>; metrics?: string; status_error?: string; metrics_error?: string }>;
}

export interface RouterFleetPolicyResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  ok: boolean;
  policy: { b_on: number; b_off: number; prefix_chars: number };
  targets: Array<{ target: string; ok: boolean; http_status?: number; error?: string; result?: Record<string, unknown> }>;
}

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

export interface CalibrationResponse {
  telemetry_mode: "operator_supplied_telemetry";
  claims_allowed: false;
  run_id: number;
  hardware_id: string;
  source_sha256: string;
  source_format: "jsonl" | "prometheus";
  source_name: string;
  source_ref: string;
  source_verification: string;
  fit_method: string;
  sample_count: number;
  memory_bound_sample_count: number;
  drift_threshold_count: number;
  theoretical_peak_tflops: number;
  measured: {
    b_eff_tb_s: number;
    b_eff_mad_tb_s: number;
    i_ridge_flops_per_byte: number;
    kv_migration_latency_ms: { available: boolean; sample_count: number; median: number | null; mad: number | null };
  };
  drift_flags: Array<{ sample_id: string; metric: string; observed: number; limit: number }>;
  acceptance_passed: boolean;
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
  synthetic_output_mse: number;
  synthetic_mse_reduction_x: number;
  estimated_weight_memory_gb: number;
  estimated_decode_speedup_x: number;
  kernel_config: Record<string, unknown>;
}

export interface QuantCompileResponse {
  telemetry_mode: string;
  evidence_class: "simulated";
  task_quality_evaluated: false;
  claims_allowed: false;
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

export interface TensorProfileMethod {
  method: string;
  output_mse: number;
  relative_l2_err_pct: number;
  mse_reduction_x: number;
  snr_db: number;
}

export interface TensorProfileResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  architecture: string;
  layer_label: string;
  tensor_shapes: { activations: number[]; weights: number[]; output: number[] };
  target_bits: number;
  outlier_magnitude_x: number;
  alpha: number;
  group_size: number;
  outlier_channels: number[];
  activation_stats: {
    mean: number;
    std: number;
    kurtosis: number;
    excess_kurtosis: number;
    max_abs: number;
    median_abs: number;
    outlier_ratio_x: number;
  };
  weight_stats: {
    mean: number;
    std: number;
    kurtosis: number;
    excess_kurtosis: number;
    max_abs: number;
  };
  methods: TensorProfileMethod[];
  best_method: string;
}

export interface UploadedTensorProfileResponse {
  telemetry_mode: "uploaded_safetensors_tensors";
  claims_allowed: false;
  run_id: number;
  source_sha256: string;
  source_verification: string;
  source_name: string;
  tensor_metadata: {
    activations: { name: string; shape: number[]; dtype: string; element_count: number };
    weights: { name: string; shape: number[]; dtype: string; element_count: number };
    activation_samples: number;
    input_channels: number;
    output_channels: number;
  };
  calibration_candidates: {
    smoothquant: { formula: string; alpha: number };
    awq: { formula: string; salience_exponent: number };
    svdquant: { algorithm: string; rank: number; seed: number; residual_energy_fraction: number | null; quant_max: number; scale_formula: string };
  };
  channel_count: number;
  channels: Array<{
    channel: number;
    activation: { kurtosis: number | null; outlier_ratio_x: number | null; outlier_ratio_defined: boolean; max_abs: number; median_abs: number };
    weight: { kurtosis: number | null; outlier_ratio_x: number | null; outlier_ratio_defined: boolean; max_abs: number; median_abs: number };
    smoothquant_scale: number;
    awq_salience_scale: number;
    svdquant_residual_scale: number;
  }>;
}

export interface VisualComparisonBar {
  metric: string;
  baseline_label: string;
  baseline_val: number;
  optimized_label: string;
  optimized_val: number;
  unit: string;
  reduction_x: number;
}

export interface VisualPlanResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  resolution: number;
  dcae_factor: number;
  attention_mode: string;
  attention_label: string;
  video_frames: number;
  generation_paradigm: string;
  paradigm_label: string;
  effective_steps: number;
  enable_svdquant_w4a4: boolean;
  baseline_tokens_per_frame: number;
  tokens_per_frame: number;
  total_tokens: number;
  token_reduction_x: number;
  quadratic_attn_reduction_x: number;
  softmax_gflops_baseline: number;
  softmax_gflops_dcae: number;
  sana_linear_gflops: number;
  radial_video_gflops: number;
  radial_sparsity_pct: number;
  selected_attn_gflops: number;
  attn_compute_reduction_x: number;
  fp16_vram_gb: number;
  optimized_vram_gb: number;
  vram_reduction_x: number;
  target_vram_gb: number;
  fits_target_vram: boolean;
  baseline_latency_ms: number;
  optimized_latency_ms: number;
  total_speedup_x: number;
  comparisons: VisualComparisonBar[];
}

export interface MissionPreset {
  preset_id: string;
  name: string;
  modality: string;
  model_params_b: number;
  hardware_id: string;
  num_devices: number;
  slo_ttft_ms: number;
  slo_tpot_ms: number;
  outlier_magnitude_x: number;
  target_bits: number;
  context_tokens: number;
}

export interface MissionStage {
  stage: string;
  decision: string;
  metric: string;
  paper: string;
}

export interface MissionCompileResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  deployment_authorized: boolean;
  run_id?: number;
  mission_name: string;
  modality: string;
  hardware_id: string;
  hardware_name: string;
  hourly_usd_per_device: number;
  hysteresis: { b_on: number; b_off: number };
  verdict: string;
  kill_criterion: string;
  roofline_b1_util_pct: number;
  free_kv_or_act_gb: number;
  stages: MissionStage[];
  artifacts: {
    router_yaml: string;
    launch_sh: string;
    quant_recipe_json: string;
    adr_markdown: string;
  };
}

export interface MissionCompareCandidate {
  hardware_id: string;
  hardware_name: string;
  hbm_gb: number;
  hourly_fleet_usd: number;
  verdict: string;
  roofline_b1_util_pct: number;
  free_kv_or_act_gb: number;
  hysteresis: { b_on: number; b_off: number };
  kill_criterion: string;
}

export interface MissionCompareResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  deployment_authorized: boolean;
  mission_name: string;
  modality: string;
  recommended_hardware_id: string;
  candidates: MissionCompareCandidate[];
}

export interface MissionLiveVerifyResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  deployment_authorized: boolean;
  run_id: number;
  mission_name: string;
  hardware_name: string;
  compiled_verdict: string;
  compiled_hysteresis: { b_on: number; b_off: number };
  verified: boolean;
  summary: {
    total_requests: number;
    p50_ms: number;
    p95_ms: number;
    p99_ms: number;
    prefix_hits: number;
    prefix_hit_rate_pct: number;
    speculation_on_requests: number;
    speculation_off_requests: number;
    speculation_toggles: number;
    worker_distribution: Record<string, number>;
  };
  parsed_prometheus: Record<string, number>;
}

export interface LedgerRun {
  id: number;
  created_at: string;
  module: string;
  hardware_id: string;
  summary: Record<string, unknown>;
  passed_kill_criteria: boolean;
}

export interface LedgerRunsResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  stats: {
    total_runs: number;
    passed_runs: number;
    pass_rate_pct: number;
    by_module: Record<string, number>;
    by_hardware: Record<string, number>;
  };
  runs: LedgerRun[];
}

export interface LedgerDiffResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  run_a: { id: number; module: string; hardware_id: string; passed: boolean; created_at: string };
  run_b: { id: number; module: string; hardware_id: string; passed: boolean; created_at: string };
  changed_count: number;
  deltas: { metric: string; run_a_val: unknown; run_b_val: unknown; delta: number | null }[];
}

export interface FrontierSignalItem {
  slug: string;
  theme_id: string;
  title: string;
  maturity: string;
  fundamental_limit: string;
  source_repo: string;
  source_path: string;
  source_sha256: string;
  review_status: string;
  claims_allowed: boolean;
  inspection_scope: string;
  academia_signal?: string;
  industrial_lab_signal?: string;
  industry_signal?: string;
  gap_diagnosis: string;
  disproof_test: string;
  recommended_preset_id: string | null;
}

export interface FrontierSignalsResponse {
  telemetry_mode: string;
  claims_allowed: boolean;
  theme_id: string;
  theme_ids: string[];
  themes: Array<{ theme_id: string; title: string; primary_limits: string[]; count: number }>;
  count: number;
  unresolved_slugs: string[];
  signals: FrontierSignalItem[];
}

export interface CrossDomainMissionCandidate {
  preset_id: string;
  mission_name: string;
  modality: string;
  hardware_id: string;
  hardware_name: string;
  device_count: number;
  hbm_gb_per_device: number;
  hourly_cost_per_device_usd: number;
  hourly_fleet_cost_usd: number;
  free_kv_or_activation_gb: number;
  roofline_b1_util_pct: number;
  hysteresis: { b_on: number; b_off: number };
  verdict: string;
  kill_criterion: string;
}

export interface CrossDomainMissionResponse {
  telemetry_mode: string;
  research_source_mode: string;
  claims_allowed: false;
  run_id: number;
  synthesis_method: string;
  source_signals: Array<{ slug: string; theme_id: string; title: string; fundamental_limit: string; source_repo: string; source_path: string; source_sha256: string; review_status: string; claims_allowed: boolean; disproof_test: string; recommended_preset_id: string | null }>;
  candidates: CrossDomainMissionCandidate[];
  unresolved_slugs: string[];
}

export interface PreflightCheck {
  id: string;
  category: string;
  title: string;
  status: "PASS" | "BLOCKED";
  passed: boolean;
  detail: string;
  remediation: string;
}

export interface PreflightResponse {
  telemetry_mode: string;
  claims_allowed: false;
  execution_authorized: false;
  run_id?: number;
  evaluated_at: string;
  family: string;
  family_label: string;
  contract_profile: string;
  overall_status: "READY_FOR_EXTERNAL_ACCEPTANCE_RUN" | "BLOCKED_FOR_PRODUCTION_ACCEPTANCE";
  passed_count: number;
  failed_count: number;
  total_checks: number;
  checks: PreflightCheck[];
  remediation_steps: string[];
  environment_inventory: {
    platform_environment: string;
    local_fixture_enabled: boolean;
    nvidia_gpu_detected: boolean;
    edge_serial_devices_count: number;
    video_devices_count: number;
    disk_free_gb: number;
    cpu_count: number;
  };
  receipt_sha256: string;
}

export interface GovernedRolloutTargetResult {
  target: string;
  ok: boolean;
  outcome: string;
  approval_ref?: string;
  rollback_ref: string;
  rollback_snapshot?: { low_threshold: number; high_threshold: number; prefix_chars: number } | null;
  canary?: {
    healthy: boolean;
    observed_avg_latency_ms: number | null;
    kill_max_avg_latency_ms: number;
    breach_reason: string;
  };
  receipt_sha256?: string;
  run_id?: number;
  error?: string;
}

export interface GovernedRolloutResponse {
  telemetry_mode: string;
  claims_allowed: false;
  all_passed?: boolean;
  any_auto_rolled_back?: boolean;
  all_rolled_back?: boolean;
  targets: GovernedRolloutTargetResult[];
}

export interface HealthResponse {
  status: string;
  service?: string;
  version?: string;
  telemetry_mode?: string;
}

export interface ReadinessResponse {
  status: string;
  database?: string;
  journal_mode?: string;
  simulation_runs_count?: number;
  platform_contract_records_count?: number;
  error?: string;
}

export interface DriftFeedbackProposalResponse {
  proposal_id: string;
  created_at: string;
  status: "draft_awaiting_meaning_review";
  review_required: true;
  claims_allowed: false;
  atlas_promotion_authorized: false;
  telemetry_mode: string;
  proposal_sha256: string;
  source_run_id: number;
  source_module: string;
  hardware_id: string;
  passed_kill_criteria: boolean;
  disproof_signal: "weakens" | "triggers_disproof" | "baseline" | "strengthens";
  target_atlas_slug: string;
  reason: string;
  ledger_run_id: number;
}
