import { useEffect, useState } from "react";
import { api } from "../api/client";
import { ProvenanceBar } from "../components/ProvenanceBar";
import type { ClusterPlanResponse } from "../types/contracts";

export function ClusterCoPilot() {
  const [mode, setMode] = useState<"pretrain" | "posttrain">("pretrain");
  const [paramsB, setParamsB] = useState(70);
  const [numGpus, setNumGpus] = useState(64);
  const [microbatches, setMicrobatches] = useState(48);
  const [precision, setPrecision] = useState("block_fp8");
  const [data, setData] = useState<ClusterPlanResponse | null>(null);

  useEffect(() => {
    void api
      .planCluster({
        mode,
        model_params_b: mode === "posttrain" ? Math.min(paramsB, 32) : paramsB,
        num_gpus: numGpus,
        gpu_hbm_gb: mode === "posttrain" ? 48 : 80,
        microbatches,
        precision,
      })
      .then(setData);
  }, [mode, paramsB, numGpus, microbatches, precision]);

  return (
    <div>
      <ProvenanceBar
        equation="F_bubble = (p - 1) / (m + p - 1)  |  ZeRO-3: 16P / N bytes  |  QLoRA: ~0.63P bytes"
        paperRef="ZeRO/FSDP · Megatron 3D · Ring All-Reduce · DeepSeek-V3 Block-FP8 · QLoRA (MIT 6.5940 Lec 14 & 19)"
        killCriterion="TP stays intra-node NVLink; pipeline bubble < 15%; QLoRA fits 48 GB GPU"
      />
      <div className="controls">
        <button type="button" className={mode === "pretrain" ? "btn-primary" : "btn-secondary"} onClick={() => setMode("pretrain")}>
          Pretrain (3D + ZeRO + FP8)
        </button>
        <button type="button" className={mode === "posttrain" ? "btn-primary" : "btn-secondary"} onClick={() => { setMode("posttrain"); setParamsB(32); }}>
          Enterprise Post-Train (QLoRA)
        </button>
        {mode === "pretrain" && (
          <>
            <label className="ctrl">
              <span>GPUs: {numGpus}</span>
              <input type="range" min={8} max={256} step={8} value={numGpus} onChange={(e) => setNumGpus(Number(e.target.value))} />
            </label>
            <label className="ctrl">
              <span>Microbatches (m): {microbatches}</span>
              <input type="range" min={4} max={96} step={4} value={microbatches} onChange={(e) => setMicrobatches(Number(e.target.value))} />
            </label>
            <label className="ctrl">
              <span>Precision</span>
              <select value={precision} onChange={(e) => setPrecision(e.target.value)}>
                <option value="block_fp8">Block-Scaled FP8</option>
                <option value="nvfp4">NVFP4 (Experimental)</option>
                <option value="bf16">BF16 Baseline</option>
              </select>
            </label>
          </>
        )}
      </div>

      {data && data.mode === "pretrain" && (
        <div className="grid-4">
          <div className="card">
            <div className="muted">3D Topology (DP × TP × PP)</div>
            <div className="kpi-val">{data.dp} × {data.tp} × {data.pp}</div>
            <div className="muted">TP pinned strictly inside NVLink</div>
          </div>
          <div className="card">
            <div className="muted">Pipeline Bubble Fraction</div>
            <div className="kpi-val" style={{ color: (data.pipeline_bubble_pct ?? 0) < 15 ? "var(--ok)" : "var(--warn)" }}>
              {data.pipeline_bubble_pct}%
            </div>
            <div className="muted">Target: &lt; 15% (m &gt;= 6p)</div>
          </div>
          <div className="card">
            <div className="muted">ZeRO-3 State / GPU</div>
            <div className="kpi-val" style={{ color: "var(--ok)" }}>{data.zero3_state_per_gpu_gb} GB</div>
            <div className="muted">Down from {data.unsharded_state_gb} GB unsharded</div>
          </div>
          <div className="card">
            <div className="muted">Ring vs Param-Server Edge</div>
            <div className="kpi-val">{data.ring_vs_param_server_bw_advantage_x}×</div>
            <div className="muted">{data.collective}</div>
          </div>
        </div>
      )}

      {data && data.mode === "posttrain" && (
        <div className="grid-4">
          <div className="card">
            <div className="muted">Full Fine-Tuning (16P)</div>
            <div className="kpi-val" style={{ color: "var(--danger)" }}>{data.full_finetune_gb} GB</div>
          </div>
          <div className="card">
            <div className="muted">LoRA FP16 Base</div>
            <div className="kpi-val">{data.lora_fp16_gb} GB</div>
          </div>
          <div className="card">
            <div className="muted">QLoRA 4-Bit Base</div>
            <div className="kpi-val" style={{ color: "var(--ok)" }}>{data.qlora_4bit_gb} GB</div>
            <span className="pill pill-ok">{data.fits_single_gpu_qlora ? "FITS 48 GB GPU" : "MULTI-GPU"}</span>
          </div>
          <div className="card">
            <div className="muted">Memory Reduction</div>
            <div className="kpi-val">{data.qlora_reduction_x}×</div>
            <div className="muted">{data.recommended_recipe}</div>
          </div>
        </div>
      )}
    </div>
  );
}
