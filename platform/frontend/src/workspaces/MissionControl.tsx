import { useEffect, useState } from "react";
import { api } from "../api/client";
import { ProvenanceBar } from "../components/ProvenanceBar";
import { RooflineChart } from "../components/RooflineChart";
import type {
  MissionCompileResponse,
  MissionPreset,
  RooflineResponse,
  ServingSimResponse,
} from "../types/contracts";

type ArtifactTab = "router_yaml" | "launch_sh" | "quant_recipe_json" | "adr_markdown";

const ARTIFACT_LABELS: Record<ArtifactTab, string> = {
  router_yaml: "roofline-router.yaml",
  launch_sh: "launch.sh",
  quant_recipe_json: "quant-recipe.json",
  adr_markdown: "ADR Report (.md)",
};

export function MissionControl({ onNavigate }: { onNavigate: (tab: string) => void }) {
  const [hw, setHw] = useState("h100_sxm_80gb");
  const [roof, setRoof] = useState<RooflineResponse | null>(null);
  const [sim, setSim] = useState<ServingSimResponse | null>(null);
  const [presets, setPresets] = useState<MissionPreset[]>([]);
  const [activePresetId, setActivePresetId] = useState<string>("enterprise_coding_agent_70b");
  const [compiled, setCompiled] = useState<MissionCompileResponse | null>(null);
  const [compiling, setCompiling] = useState(false);
  const [artifactTab, setArtifactTab] = useState<ArtifactTab>("router_yaml");

  useEffect(() => {
    void api.roofline(hw).then(setRoof);
    void api.simulateServing({ hardware_id: hw, num_gpus: 8 }).then(setSim);
  }, [hw]);

  const runCompile = async (preset: MissionPreset) => {
    setActivePresetId(preset.preset_id);
    setCompiling(true);
    try {
      const { preset_id: _ignored, ...payload } = preset;
      const res = await api.compileMission(payload);
      setCompiled(res);
    } finally {
      setCompiling(false);
    }
  };

  useEffect(() => {
    void api.missionPresets().then((res) => {
      setPresets(res.presets);
      if (res.presets.length > 0) {
        void runCompile(res.presets[0]);
      }
    });
  }, []);

  const b1 = roof?.points.find((p) => p.batch_tokens === 1);
  const verdictOk = compiled?.verdict === "READY_TO_DEPLOY";

  return (
    <div>
      <ProvenanceBar
        equation="P_attained = min(P_peak, I * B_HBM)  |  I_ridge = P_peak / B_HBM"
        paperRef="MIT 6.5940 Lec 2–22 + Labs 1–12 · BitSmith + ElasticServe + TinyForge + FastGen + ClusterCoPilot"
        killCriterion="Goodput/$ gain >= 15% over static baseline; every compiled preset satisfies hardware memory & SLO bounds"
      />

      <div className="card" style={{ marginBottom: "1rem" }} data-testid="mission-compiler-card">
        <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.75rem", marginBottom: "0.75rem" }}>
          <div>
            <h2 style={{ margin: 0 }}>Unified End-to-End Mission Compiler</h2>
            <div className="muted" style={{ fontSize: "0.85rem" }}>
              Couples BitSmith quantization, ElasticServe / roofline-router, TinyForge SRAM, FastGen visual, and ClusterCoPilot into runnable deployment artifacts.
            </div>
          </div>
          {compiled && (
            <span
              data-testid="mission-verdict-pill"
              style={{
                padding: "0.3rem 0.7rem",
                borderRadius: "999px",
                fontWeight: 700,
                fontSize: "0.8rem",
                background: verdictOk ? "rgba(16, 185, 129, 0.16)" : "rgba(245, 158, 11, 0.18)",
                color: verdictOk ? "var(--ok)" : "var(--warn)",
                border: `1px solid ${verdictOk ? "var(--ok)" : "var(--warn)"}`,
              }}
            >
              {compiled.verdict}
            </span>
          )}
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginBottom: "0.85rem" }}>
          {presets.map((p) => {
            const active = p.preset_id === activePresetId;
            return (
              <button
                key={p.preset_id}
                type="button"
                data-testid={`preset-btn-${p.preset_id}`}
                className={active ? "btn-primary" : "btn-secondary"}
                onClick={() => void runCompile(p)}
                disabled={compiling}
              >
                {p.name}
              </button>
            );
          })}
        </div>

        {compiled ? (
          <div className="grid-2" style={{ alignItems: "start" }}>
            <div>
              <div className="muted" style={{ fontSize: "0.82rem", marginBottom: "0.5rem" }}>
                <strong>Target:</strong> {compiled.hardware_name} · <strong>Modality:</strong> <code>{compiled.modality}</code> · <strong>Decode B=1 Util:</strong> {compiled.roofline_b1_util_pct}% · <strong>Kill Criterion:</strong> {compiled.kill_criterion}
              </div>
              <div style={{ display: "grid", gap: "0.5rem" }} data-testid="mission-stages-list">
                {compiled.stages.map((st) => (
                  <div
                    key={st.stage}
                    style={{
                      padding: "0.6rem 0.75rem",
                      borderRadius: "8px",
                      border: "1px solid var(--border)",
                      background: "var(--bg-subtle, rgba(128,128,128,0.05))",
                    }}
                  >
                    <div style={{ fontWeight: 700, fontSize: "0.88rem" }}>{st.stage}</div>
                    <div style={{ fontSize: "0.84rem", marginTop: "0.15rem" }}><code>{st.decision}</code></div>
                    <div className="muted" style={{ fontSize: "0.8rem", marginTop: "0.2rem" }}>{st.metric}</div>
                    <div className="muted" style={{ fontSize: "0.75rem", marginTop: "0.15rem" }}>Ref: {st.paper}</div>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem", marginBottom: "0.5rem" }}>
                {(Object.keys(ARTIFACT_LABELS) as ArtifactTab[]).map((tab) => (
                  <button
                    key={tab}
                    type="button"
                    data-testid={`artifact-tab-${tab}`}
                    className={artifactTab === tab ? "btn-primary" : "btn-secondary"}
                    style={{ fontSize: "0.78rem", padding: "0.3rem 0.55rem" }}
                    onClick={() => setArtifactTab(tab)}
                  >
                    {ARTIFACT_LABELS[tab]}
                  </button>
                ))}
              </div>
              <pre
                data-testid="mission-artifact-viewer"
                style={{
                  margin: 0,
                  padding: "0.75rem",
                  borderRadius: "8px",
                  border: "1px solid var(--border)",
                  background: "var(--bg-subtle, rgba(128,128,128,0.06))",
                  fontSize: "0.78rem",
                  lineHeight: 1.45,
                  maxHeight: "300px",
                  overflow: "auto",
                  whiteSpace: "pre-wrap",
                  wordBreak: "break-word",
                }}
              >
                {compiled.artifacts[artifactTab]}
              </pre>
            </div>
          </div>
        ) : (
          <p className="muted">Compiling cross-layer deployment plan…</p>
        )}
      </div>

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
          <h2>North-Star Product Workspaces</h2>
          <div style={{ display: "grid", gap: "0.55rem" }}>
            <button type="button" className="btn-secondary" style={{ textAlign: "left" }} onClick={() => onNavigate("serving")}>
              <strong>1. ElasticServe</strong> — Diurnal Replay, Live Proxy Benchmark &amp; PD Disaggregation
            </button>
            <button type="button" className="btn-secondary" style={{ textAlign: "left" }} onClick={() => onNavigate("quant")}>
              <strong>2. BitSmith QuantOps</strong> — Tensor Kurtosis Profiler, SmoothQuant, AWQ, SVDQuant &amp; NVFP4
            </button>
            <button type="button" className="btn-secondary" style={{ textAlign: "left" }} onClick={() => onNavigate("edge")}>
              <strong>3. TinyForge Edge</strong> — MCUNetV2 Patch SRAM Waterfall &amp; OFA Slicer
            </button>
            <button type="button" className="btn-secondary" style={{ textAlign: "left" }} onClick={() => onNavigate("cluster")}>
              <strong>4. ClusterCoPilot</strong> — 3D Parallelism, ZeRO/FSDP, Ring All-Reduce &amp; QLoRA
            </button>
            <button type="button" className="btn-secondary" style={{ textAlign: "left" }} onClick={() => onNavigate("visual")}>
              <strong>5. FastGen Visual</strong> — DC-AE 32x, SANA Linear Attention, Radial Video &amp; VAR/HART
            </button>
            <button type="button" className="btn-secondary" style={{ textAlign: "left" }} onClick={() => onNavigate("knowledge")}>
              <strong>6. Knowledge Graph</strong> — 21 Papers → 12 MML Packets → 12 Zero-GPU Labs
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
