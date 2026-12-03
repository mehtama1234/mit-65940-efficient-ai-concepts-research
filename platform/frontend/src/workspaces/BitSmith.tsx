import { useEffect, useState } from "react";
import { api } from "../api/client";
import { OutlierHistogram } from "../components/OutlierHistogram";
import { ProvenanceBar } from "../components/ProvenanceBar";
import type { QuantCompileResponse, TensorProfileResponse } from "../types/contracts";

export function BitSmith() {
  const [modelFamily, setModelFamily] = useState("llm_70b");
  const [outlierX, setOutlierX] = useState(50);
  const [alpha, setAlpha] = useState(0.5);
  const [data, setData] = useState<QuantCompileResponse | null>(null);
  const [arch, setArch] = useState("transformer_block");
  const [profiling, setProfiling] = useState(false);
  const [tensorProfile, setTensorProfile] = useState<TensorProfileResponse | null>(null);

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

  return (
    <div>
      <ProvenanceBar
        equation="Y = (X diag(s)^-1)(diag(s) W),  s_j = max(|X_j|)^α / max(|W_j|)^(1-α)  |  SVDQuant: W = L1 L2 + R"
        paperRef="SmoothQuant (ICML 23) · AWQ & QServe (MLSys 24) · SVDQuant (ICLR 25) · NVFP4 (2025)"
        killCriterion="Automated recipe must pass Task-Eval Guardrail (drop <= 1.0%)"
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
          {profiling ? "Profiling 2D Tensors..." : "Run Real Tensor Profiler"}
        </button>
      </div>

      {tensorProfile && (
        <div className="card" style={{ marginBottom: "1.25rem" }}>
          <h2>Real 2D Tensor Profiler — {tensorProfile.layer_label}</h2>
          <div className="grid-4" style={{ marginBottom: "0.9rem" }}>
            <div className="drawer" style={{ marginTop: 0 }}>
              <div className="muted">Measured Activation Kurtosis</div>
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
                  <th>Measured Output MSE</th>
                  <th>MSE Reduction</th>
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
            <h3 style={{ marginTop: "1rem" }}>Winning Emitted Kernel Config</h3>
            <pre className="code-box">{JSON.stringify(data.winner.kernel_config, null, 2)}</pre>
          </div>
          <div className="card">
            <h2>Ranked Precision Recipes &amp; Task-Eval Guardrail</h2>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Method</th><th>MSE Cut</th><th>Mem</th><th>Drop</th><th>Gate</th></tr>
                </thead>
                <tbody>
                  {data.recipes.map((r) => (
                    <tr key={r.method}>
                      <td><strong>{r.method}</strong></td>
                      <td>{r.mse_reduction_x}×</td>
                      <td>{r.memory_gb} GB</td>
                      <td>{r.est_task_accuracy_drop_pct}%</td>
                      <td>
                        <span className={`pill ${r.eval_gate === "PASS" ? "pill-ok" : r.eval_gate === "WARN" ? "pill-accent" : "pill-danger"}`}>
                          {r.eval_gate}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="muted" style={{ marginTop: "0.75rem" }}>
              Sparsity check (4096×4096): Dense {data.sparsity_comparison.dense_mb} MB vs 50% CSR {data.sparsity_comparison.csr_mb} MB ({data.sparsity_comparison.csr_speedup_x}×) vs 2:4 Structured {data.sparsity_comparison.nm24_mb} MB ({data.sparsity_comparison.nm24_speedup_x}×).
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
