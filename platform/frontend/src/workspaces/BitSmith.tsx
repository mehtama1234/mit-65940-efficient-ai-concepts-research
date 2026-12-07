import { useEffect, useState } from "react";
import { api } from "../api/client";
import { OutlierHistogram } from "../components/OutlierHistogram";
import { ProvenanceBar } from "../components/ProvenanceBar";
import type { QuantCompileResponse, TensorProfileResponse, UploadedTensorProfileResponse } from "../types/contracts";

export function BitSmith() {
  const [modelFamily, setModelFamily] = useState("llm_70b");
  const [outlierX, setOutlierX] = useState(50);
  const [alpha, setAlpha] = useState(0.5);
  const [data, setData] = useState<QuantCompileResponse | null>(null);
  const [arch, setArch] = useState("transformer_block");
  const [profiling, setProfiling] = useState(false);
  const [tensorProfile, setTensorProfile] = useState<TensorProfileResponse | null>(null);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [activationTensorName, setActivationTensorName] = useState("activations");
  const [weightTensorName, setWeightTensorName] = useState("weights");
  const [svdRank, setSvdRank] = useState(8);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [uploadedProfile, setUploadedProfile] = useState<UploadedTensorProfileResponse | null>(null);

  useEffect(() => {
    void api
      .compileQuant({ model_family: modelFamily, outlier_magnitude_x: outlierX, alpha, target_bits: 4 })
      .then(setData);
  }, [modelFamily, outlierX, alpha]);

  async function runTensorProfiler() {
    setProfiling(true);
    try {
      const res = await api.profileTensors({
        architecture: arch,
        outlier_magnitude_x: outlierX,
        target_bits: 4,
        alpha,
        group_size: 16,
      });
      setTensorProfile(res);
    } finally {
      setProfiling(false);
    }
  }

  async function runUploadedProfiler() {
    if (!uploadedFile) return;
    setUploading(true); setUploadError(""); setUploadedProfile(null);
    try {
      const result = await api.profileSafetensors(uploadedFile, activationTensorName, weightTensorName, svdRank);
      setUploadedProfile(result);
    } catch (error) { setUploadError(error instanceof Error ? error.message : String(error)); }
    finally { setUploading(false); }
  }

  return (
    <div>
      <ProvenanceBar
        equation="Y = (X diag(s)^-1)(diag(s) W),  s_j = max(|X_j|)^α / max(|W_j|)^(1-α)  |  SVDQuant: W = L1 L2 + R"
        paperRef="SmoothQuant (ICML 23) · AWQ & QServe (MLSys 24) · SVDQuant (ICLR 25) · NVFP4 (2025)"
        killCriterion="This synthetic tensor proxy does not evaluate task quality. Acceptance requires a pinned baseline/candidate task suite on a named target."
      />
      <div className="controls">
        <label className="ctrl">
          <span>Model Family</span>
          <select value={modelFamily} onChange={(e) => setModelFamily(e.target.value)}>
            <option value="llm_70b">LLM 70B</option>
            <option value="llm_32b">LLM 32B</option>
            <option value="diffusion_8b">Diffusion 8B</option>
          </select>
        </label>
        <label className="ctrl">
          <span>Outlier Spike: {outlierX}×</span>
          <input type="range" min={5} max={100} step={5} value={outlierX} onChange={(e) => setOutlierX(Number(e.target.value))} />
        </label>
        <label className="ctrl">
          <span>SmoothQuant α: {alpha.toFixed(2)}</span>
          <input type="range" min={0} max={1} step={0.05} value={alpha} onChange={(e) => setAlpha(Number(e.target.value))} />
        </label>
        <label className="ctrl">
          <span>2D Tensor Block</span>
          <select value={arch} onChange={(e) => setArch(e.target.value)}>
            <option value="transformer_block">Transformer Block (24×128 @ 128×64)</option>
            <option value="mobilenetv2_stage">MobileNetV2 Stage (24×64 @ 64×48)</option>
          </select>
        </label>
        <button
          type="button"
          id="run-tensor-profiler"
          className="btn-primary"
          disabled={profiling}
          onClick={() => void runTensorProfiler()}
        >
          {profiling ? "Profiling seeded matrices…" : "Run Synthetic Tensor Example"}
        </button>
      </div>

      <section className="card" data-testid="safetensors-profile-panel" style={{ margin: "0 0 1.1rem" }}>
        <h2>Profile an uploaded Safetensors layer</h2>
        <p className="muted">The upload must contain activation samples shaped [..., K] and weights shaped [K, N]. Only numeric Safetensors files are read; pickle-based model files are not accepted. Source origin is not independently verified.</p>
        <div className="controls">
          <label className="ctrl"><span>Safetensors file (maximum 32 MiB)</span><input aria-label="Safetensors file" type="file" accept=".safetensors" onChange={(e) => { setUploadedFile(e.target.files?.[0] ?? null); setUploadedProfile(null); }} /></label>
          <label className="ctrl"><span>Activation tensor key</span><input aria-label="Activation tensor key" value={activationTensorName} onChange={(e) => setActivationTensorName(e.target.value)} /></label>
          <label className="ctrl"><span>Weight tensor key</span><input aria-label="Weight tensor key" value={weightTensorName} onChange={(e) => setWeightTensorName(e.target.value)} /></label>
          <label className="ctrl"><span>Randomized SVD rank</span><input aria-label="Randomized SVD rank" type="number" min={1} max={16} value={svdRank} onChange={(e) => setSvdRank(Number(e.target.value))} /></label>
          <button type="button" className="btn-secondary" data-testid="btn-profile-safetensors" onClick={() => void runUploadedProfiler()}
            disabled={uploading || !uploadedFile || !activationTensorName.trim() || !weightTensorName.trim() || svdRank < 1 || svdRank > 16}>
            {uploading ? "Reading and profiling tensors…" : "Profile Uploaded Tensors"}
          </button>
        </div>
        {uploadError && <p role="alert" data-testid="safetensors-error">{uploadError}</p>}
        {uploadedProfile && <div data-testid="uploaded-tensor-receipt" style={{ marginTop: "0.8rem" }}>
          <span className="pill pill-muted">{uploadedProfile.telemetry_mode}</span> · receipt {uploadedProfile.run_id} · {uploadedProfile.channel_count} channels
          <div className="muted">Source status: {uploadedProfile.source_verification} · claims_allowed={String(uploadedProfile.claims_allowed)}</div>
          <div className="muted">SHA-256 <code>{uploadedProfile.source_sha256}</code> · {uploadedProfile.tensor_metadata.activations.name} {JSON.stringify(uploadedProfile.tensor_metadata.activations.shape)} ({uploadedProfile.tensor_metadata.activations.dtype}) · weights {JSON.stringify(uploadedProfile.tensor_metadata.weights.shape)} ({uploadedProfile.tensor_metadata.weights.dtype})</div>
          <div>Scale candidates: SmoothQuant α={uploadedProfile.calibration_candidates.smoothquant.alpha} · AWQ · randomized SVD residual rank {uploadedProfile.calibration_candidates.svdquant.rank} (seed {uploadedProfile.calibration_candidates.svdquant.seed})</div>
          <details open>
            <summary>Per-channel kurtosis, outlier ratios, and scale candidates</summary>
            <div className="table-wrap"><table><thead><tr><th>Ch</th><th>Act. Kurtosis</th><th>Act. Outlier</th><th>Weight Kurtosis</th><th>Weight Outlier</th><th>SmoothQuant</th><th>AWQ</th><th>SVD residual</th></tr></thead>
              <tbody>{uploadedProfile.channels.slice(0, 16).map((channel) => <tr key={channel.channel}>
                <td>{channel.channel}</td><td>{channel.activation.kurtosis ?? "undefined"}</td><td>{channel.activation.outlier_ratio_x ?? "undefined"}</td>
                <td>{channel.weight.kurtosis ?? "undefined"}</td><td>{channel.weight.outlier_ratio_x ?? "undefined"}</td>
                <td>{channel.smoothquant_scale}</td><td>{channel.awq_salience_scale}</td><td>{channel.svdquant_residual_scale}</td>
              </tr>)}</tbody></table></div>
            {uploadedProfile.channels.length > 16 && <div className="muted">The API receipt contains all {uploadedProfile.channel_count} channels; the view shows the first 16.</div>}
          </details>
        </div>}
      </section>

      {tensorProfile && (
        <div className="card" style={{ marginBottom: "1.25rem" }}>
          <h2>Synthetic 2D Tensor Example — {tensorProfile.layer_label}</h2>
          <div className="grid-4" style={{ marginBottom: "0.9rem" }}>
            <div className="drawer" style={{ marginTop: 0 }}>
              <div className="muted">Generated Activation Kurtosis</div>
              <div className="kpi-val" id="tensor-kurtosis">{tensorProfile.activation_stats.kurtosis}</div>
              <div className="muted">Excess: {tensorProfile.activation_stats.excess_kurtosis} (Gaussian = 0)</div>
            </div>
            <div className="drawer" style={{ marginTop: 0 }}>
              <div className="muted">Max / Median Outlier Ratio</div>
              <div className="kpi-val">{tensorProfile.activation_stats.outlier_ratio_x}×</div>
              <div className="muted">Max |X| = {tensorProfile.activation_stats.max_abs}</div>
            </div>
            <div className="drawer" style={{ marginTop: 0 }}>
              <div className="muted">Weight Kurtosis</div>
              <div className="kpi-val">{tensorProfile.weight_stats.kurtosis}</div>
              <div className="muted">
                Shapes: [{tensorProfile.tensor_shapes.activations.join("×")}] @ [{tensorProfile.tensor_shapes.weights.join("×")}]
              </div>
            </div>
            <div className="drawer" style={{ marginTop: 0 }}>
              <div className="muted">Lowest-MSE Method</div>
              <div style={{ fontWeight: 700, marginTop: "0.35rem" }}>{tensorProfile.best_method}</div>
              <span className="pill pill-ok">{tensorProfile.telemetry_mode}</span>
            </div>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Quantization Method</th>
                  <th>Synthetic Output MSE</th>
                  <th>Synthetic MSE Ratio</th>
                  <th>Rel L2 Error</th>
                  <th>SNR (dB)</th>
                </tr>
              </thead>
              <tbody>
                {tensorProfile.methods.map((m) => (
                  <tr key={m.method}>
                    <td><strong>{m.method}</strong></td>
                    <td>{m.output_mse}</td>
                    <td>{m.mse_reduction_x}×</td>
                    <td>{m.relative_l2_err_pct}%</td>
                    <td>{m.snr_db} dB</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {data && (
        <div className="grid-2">
          <div className="card">
            <h2>Activation Outlier Channels (Before vs SmoothQuant)</h2>
            <OutlierHistogram before={data.channels_before} after={data.channels_after_smoothquant} />
            <h3 style={{ marginTop: "1rem" }}>Lowest Synthetic MSE Recipe Config</h3>
            <pre className="code-box">{JSON.stringify(data.winner.kernel_config, null, 2)}</pre>
          </div>
          <div className="card">
            <h2>Synthetic Recipe Estimates</h2>
            <p className="muted">Deterministic tensor proxy only. No model was quantized or compiled, and task quality and target performance were not evaluated.</p>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Method</th><th>Synthetic MSE Ratio</th><th>Estimated Weight Memory</th><th>Estimated Decode Ratio*</th></tr>
                </thead>
                <tbody>
                  {data.recipes.map((r) => (
                    <tr key={r.method}>
                      <td><strong>{r.method}</strong></td>
                      <td>{r.synthetic_mse_reduction_x}×</td>
                      <td>{r.estimated_weight_memory_gb} GB</td>
                      <td>{r.estimated_decode_speedup_x}×</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="muted" style={{ marginTop: "0.75rem" }}>
              *Estimated ratios use declared bandwidth assumptions; no target kernel was executed. Sparsity model (4096×4096): dense {data.sparsity_comparison.dense_mb} MB, 50% CSR {data.sparsity_comparison.csr_mb} MB ({data.sparsity_comparison.csr_speedup_x}× estimated), 2:4 structured {data.sparsity_comparison.nm24_mb} MB ({data.sparsity_comparison.nm24_speedup_x}× estimated).
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
