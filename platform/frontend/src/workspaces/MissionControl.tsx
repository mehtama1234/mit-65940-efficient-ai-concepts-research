import { useEffect, useState } from "react";
import { api } from "../api/client";
import { ProvenanceBar } from "../components/ProvenanceBar";
import { RooflineChart } from "../components/RooflineChart";
import type { RooflineResponse, ServingSimResponse } from "../types/contracts";

export function MissionControl({ onNavigate }: { onNavigate: (tab: string) => void }) {
  const [hw, setHw] = useState("h100_sxm_80gb");
  const [roof, setRoof] = useState<RooflineResponse | null>(null);
  const [sim, setSim] = useState<ServingSimResponse | null>(null);

  useEffect(() => {
    void api.roofline(hw).then(setRoof);
    void api.simulateServing({ hardware_id: hw, num_gpus: 8 }).then(setSim);
  }, [hw]);

  const b1 = roof?.points.find((p) => p.batch_tokens === 1);
  return (
    <div>
      <ProvenanceBar
        equation="P_attained = min(P_peak, I * B_HBM)  |  I_ridge = P_peak / B_HBM"
        paperRef="MIT 6.5940 Lec 2 + Lab 1 (Roofline & FlashAttention) · DistServe · EAGLE-3"
        killCriterion="Goodput/$ gain >= 15% over static baseline"
      />
      <div className="controls">
        <label className="ctrl">
          <span>Target Accelerator</span>
          <select value={hw} onChange={(e) => setHw(e.target.value)}>
            <option value="h100_sxm_80gb">NVIDIA H100 SXM (80 GB)</option>
            <option value="b200_192gb">NVIDIA B200 (192 GB)</option>
            <option value="rtx_5090_32gb">NVIDIA RTX 5090 (32 GB)</option>
            <option value="apple_m4_max_128gb">Apple M4 Max Unified (128 GB)</option>
          </select>
        </label>
      </div>

      <div className="grid-4">
        <div className="card">
          <div className="muted">Decode B=1 Compute Util</div>
          <div className="kpi-val" style={{ color: "var(--warn)" }}>{b1 ? `${b1.utilization_pct}%` : "…"}</div>
          <div className="muted">Strictly memory-bandwidth bound</div>
        </div>
        <div className="card">
          <div className="muted">FlashAttention HBM Cut (4k)</div>
          <div className="kpi-val" style={{ color: "var(--ok)" }}>{roof ? `${roof.flash_attention.reduction_x}×` : "…"}</div>
          <div className="muted">{roof ? `${roof.flash_attention.naive_hbm_mb} MB → ${roof.flash_attention.flash_hbm_mb} MB` : ""}</div>
        </div>
        <div className="card">
          <div className="muted">Regime-Aware Goodput Gain</div>
          <div className="kpi-val" style={{ color: "var(--ok)" }}>{sim ? `+${sim.summary.goodput_gain_vs_coloc_pct}%` : "…"}</div>
          <div className="muted">vs. static co-located FP8</div>
        </div>
        <div className="card">
          <div className="muted">PagedAttention KV Waste</div>
          <div className="kpi-val">{sim ? `${sim.summary.kv_waste_paged_pct}%` : "…"}</div>
          <div className="muted">Down from {sim?.summary.kv_waste_contiguous_pct ?? "…"}% contiguous</div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h2>Live Hardware Roofline Curve ({roof?.points[0]?.hardware_name ?? hw})</h2>
          {roof ? <RooflineChart data={roof} /> : <p className="muted">Loading physics kernel…</p>}
        </div>
        <div className="card">
          <h2>Five North-Star Product Workspaces</h2>
          <div style={{ display: "grid", gap: "0.6rem" }}>
            <button type="button" className="btn-secondary" style={{ textAlign: "left" }} onClick={() => onNavigate("serving")}>
              <strong>1. ElasticServe</strong> — Diurnal SSE Replay, Auto-Speculation &amp; PD Disaggregation
            </button>
            <button type="button" className="btn-secondary" style={{ textAlign: "left" }} onClick={() => onNavigate("quant")}>
              <strong>2. BitSmith QuantOps</strong> — Outlier Migration (SmoothQuant/AWQ/SVDQuant/NVFP4)
            </button>
            <button type="button" className="btn-secondary" style={{ textAlign: "left" }} onClick={() => onNavigate("edge")}>
              <strong>3. TinyForge Edge</strong> — MCUNetV2 Patch SRAM Waterfall &amp; OFA Slicer
            </button>
            <button type="button" className="btn-secondary" style={{ textAlign: "left" }} onClick={() => onNavigate("cluster")}>
              <strong>4. ClusterCoPilot</strong> — 3D Parallelism, ZeRO/FSDP, Ring All-Reduce &amp; QLoRA
            </button>
            <button type="button" className="btn-secondary" style={{ textAlign: "left" }} onClick={() => onNavigate("knowledge")}>
              <strong>5. Knowledge Graph</strong> — 21 Papers → 11 MML Packets → 11 Zero-GPU Labs
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
