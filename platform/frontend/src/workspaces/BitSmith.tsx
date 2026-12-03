import { useEffect, useState } from "react";
import { api } from "../api/client";
import { OutlierHistogram } from "../components/OutlierHistogram";
import { ProvenanceBar } from "../components/ProvenanceBar";
import type { QuantCompileResponse } from "../types/contracts";

export function BitSmith() {
  const [modelFamily, setModelFamily] = useState("llm_70b");
  const [outlierX, setOutlierX] = useState(50);
  const [alpha, setAlpha] = useState(0.5);
  const [data, setData] = useState<QuantCompileResponse | null>(null);

  useEffect(() => {
    void api
      .compileQuant({ model_family: modelFamily, outlier_magnitude_x: outlierX, alpha, target_bits: 4 })
      .then(setData);
  }, [modelFamily, outlierX, alpha]);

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
      </div>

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
