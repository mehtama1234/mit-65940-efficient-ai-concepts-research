import { useEffect, useState } from "react";
import { api } from "../api/client";
import { ProvenanceBar } from "../components/ProvenanceBar";
import type { VisualPlanResponse } from "../types/contracts";

export function FastGen() {
  const [resolution, setResolution] = useState(1024);
  const [dcaeFactor, setDcaeFactor] = useState(32);
  const [attentionMode, setAttentionMode] = useState("sana_linear");
  const [paradigm, setParadigm] = useState("diffusion_dit");
  const [svdquantOn, setSvdquantOn] = useState(true);
  const [data, setData] = useState<VisualPlanResponse | null>(null);

  useEffect(() => {
    void api
      .planVisual({
        resolution,
        dcae_factor: dcaeFactor,
        attention_mode: attentionMode,
        video_frames: attentionMode === "radial_video" ? 32 : 1,
        generation_paradigm: paradigm,
        enable_svdquant_w4a4: svdquantOn,
      })
      .then(setData);
  }, [resolution, dcaeFactor, attentionMode, paradigm, svdquantOn]);

  return (
    <div>
      <ProvenanceBar
        equation="N_latent = (H / f)²  |  Softmax O(N²·D) vs SANA Linear O(N·D·d) vs Radial O(N log N·D)  |  SVDQuant W4A4"
        paperRef="DC-AE & SANA (ICLR 25) · Radial Attention (2025) · VAR & HART (NeurIPS 24 / ICLR 25) · SVDQuant (ICLR 25)"
        killCriterion="4K image or long-video generation must fit target GPU VRAM ceiling without quadratic attention blowup"
      />

      <div className="controls">
        <label className="ctrl">
          <span>Resolution</span>
          <select id="fastgen-resolution" value={resolution} onChange={(e) => setResolution(Number(e.target.value))}>
            <option value={512}>512 × 512</option>
            <option value={1024}>1024 × 1024 (1K)</option>
            <option value={2048}>2048 × 2048 (2K)</option>
            <option value={4096}>4096 × 4096 (4K)</option>
          </select>
        </label>

        <label className="ctrl">
          <span>DC-AE Spatial Factor</span>
          <select id="fastgen-dcae" value={dcaeFactor} onChange={(e) => setDcaeFactor(Number(e.target.value))}>
            <option value={8}>8× (Standard VAE)</option>
            <option value={32}>32× (DC-AE 16× fewer tokens)</option>
            <option value={64}>64× (DC-AE 64× fewer tokens)</option>
          </select>
        </label>

        <label className="ctrl">
          <span>Attention Kernel</span>
          <select id="fastgen-attn" value={attentionMode} onChange={(e) => setAttentionMode(e.target.value)}>
            <option value="softmax">Softmax O(N²)</option>
            <option value="sana_linear">SANA ReLU Linear O(N·d)</option>
            <option value="radial_video">Radial Video O(N log N)</option>
          </select>
        </label>

        <label className="ctrl">
          <span>Sampling Paradigm</span>
          <select value={paradigm} onChange={(e) => setParadigm(e.target.value)}>
            <option value="diffusion_dit">Diffusion DiT (20 steps)</option>
            <option value="var_hart">VAR / HART (10 scales)</option>
          </select>
        </label>

        <button
          type="button"
          id="toggle-svdquant-w4a4"
          className={svdquantOn ? "btn-primary" : "btn-secondary"}
          onClick={() => setSvdquantOn((v) => !v)}
        >
          SVDQuant W4A4: {svdquantOn ? "ON" : "OFF (FP16)"}
        </button>
      </div>

      {data && (
        <>
          <div className="grid-4">
            <div className="card">
              <div className="muted">Latent Tokens / Frame</div>
              <div className="kpi-val" id="fastgen-tokens">
                {data.tokens_per_frame.toLocaleString()}
              </div>
              <div className="muted">
                {data.token_reduction_x}× fewer than 8× ({data.quadratic_attn_reduction_x}× N² cut)
              </div>
            </div>

            <div className="card">
              <div className="muted">Attention Compute / Step</div>
              <div className="kpi-val" id="fastgen-attn-gflops">
                {data.selected_attn_gflops.toLocaleString()} GFLOPs
              </div>
              <div className="muted">{data.attn_compute_reduction_x}× cut vs 8× Softmax</div>
            </div>

            <div className="card">
              <div className="muted">VRAM Footprint</div>
              <div
                className="kpi-val"
                id="fastgen-vram"
                style={{ color: data.fits_target_vram ? "var(--ok)" : "var(--danger)" }}
              >
                {data.optimized_vram_gb} GB
              </div>
              <span className={`pill ${data.fits_target_vram ? "pill-ok" : "pill-danger"}`}>
                {data.fits_target_vram ? `FITS ${data.target_vram_gb} GB` : `EXCEEDS ${data.target_vram_gb} GB`}
              </span>
            </div>

            <div className="card">
              <div className="muted">End-to-End Speedup</div>
              <div className="kpi-val" style={{ color: "var(--ok)" }}>
                {data.total_speedup_x}×
              </div>
              <div className="muted">
                {data.optimized_latency_ms} ms vs {data.baseline_latency_ms} ms ({data.effective_steps} steps)
              </div>
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <h2>Baseline vs FastGen Comparison Bars</h2>
              <svg className="svg-box" viewBox="0 0 600 220" role="img" aria-label="FastGen comparison bars">
                {data.comparisons.map((c, idx) => {
                  const y = 20 + idx * 66;
                  const maxVal = Math.max(c.baseline_val, c.optimized_val, 1e-6);
                  const baseW = Math.max(8, (c.baseline_val / maxVal) * 340);
                  const optW = Math.max(8, (c.optimized_val / maxVal) * 340);
                  return (
                    <g key={c.metric}>
                      <text x={8} y={y} fill="var(--fg)" fontSize="12" fontWeight="700">
                        {c.metric} ({c.reduction_x}× reduction)
                      </text>
                      <rect x={8} y={y + 8} width={baseW} height={14} rx={4} fill="var(--muted)" opacity={0.45} />
                      <text x={16 + baseW} y={y + 19} fill="var(--muted)" fontSize="11">
                        {c.baseline_label}: {c.baseline_val.toLocaleString()} {c.unit}
                      </text>
                      <rect x={8} y={y + 27} width={optW} height={14} rx={4} fill="var(--accent)" />
                      <text x={16 + optW} y={y + 38} fill="var(--fg)" fontSize="11" fontWeight="600">
                        {c.optimized_label}: {c.optimized_val.toLocaleString()} {c.unit}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>

            <div className="card">
              <h2>Attention &amp; Sampling Breakdown</h2>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Kernel Mode</th>
                      <th>GFLOPs / Step</th>
                      <th>Notes</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>8× VAE + Softmax</td>
                      <td>{data.softmax_gflops_baseline.toLocaleString()}</td>
                      <td>Quadratic baseline ({data.baseline_tokens_per_frame.toLocaleString()} tok/frame)</td>
                    </tr>
                    <tr>
                      <td>DC-AE {data.dcae_factor}× + Softmax</td>
                      <td>{data.softmax_gflops_dcae.toLocaleString()}</td>
                      <td>{data.quadratic_attn_reduction_x}× quadratic cut</td>
                    </tr>
                    <tr>
                      <td>DC-AE {data.dcae_factor}× + SANA Linear</td>
                      <td>{data.sana_linear_gflops.toLocaleString()}</td>
                      <td>ReLU linear attention O(N·d)</td>
                    </tr>
                    <tr>
                      <td>DC-AE {data.dcae_factor}× + Radial Video</td>
                      <td>{data.radial_video_gflops.toLocaleString()}</td>
                      <td>{data.radial_sparsity_pct}% sparse across {data.video_frames} frame(s)</td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <p className="muted" style={{ marginTop: "0.75rem" }}>
                Active kernel: <strong>{data.attention_label}</strong> · Paradigm: <strong>{data.paradigm_label}</strong> · FP16 VRAM {data.fp16_vram_gb} GB vs Optimized {data.optimized_vram_gb} GB ({data.vram_reduction_x}×).
              </p>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
