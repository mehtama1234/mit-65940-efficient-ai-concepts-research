import { useEffect, useState } from "react";
import { api } from "../api/client";
import { AuditLedgerPanel } from "../components/AuditLedgerPanel";
import { PreflightGatePanel } from "../components/PreflightGatePanel";
import { ProvenanceBar } from "../components/ProvenanceBar";
import { RooflineChart } from "../components/RooflineChart";
import { RooflineFloorSheet } from "../components/RooflineFloorSheet";
import type {
  CalibrationResponse,
  MissionCompareResponse,
  MissionCompileResponse,
  MissionLiveVerifyResponse,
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

interface MissionFormState {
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

const DEFAULT_MISSION: MissionFormState = {
  name: "Enterprise 70B Coding-Agent Fleet (8× H100)",
  modality: "llm",
  model_params_b: 70.0,
  hardware_id: "h100_sxm_80gb",
  num_devices: 8,
  slo_ttft_ms: 500.0,
  slo_tpot_ms: 35.0,
  outlier_magnitude_x: 50.0,
  target_bits: 4,
  context_tokens: 131072,
};

export function MissionControl({
  onNavigate,
  initialPresetId,
}: {
  onNavigate: (tab: string) => void;
  initialPresetId?: string | null;
}) {
  const [hw, setHw] = useState("h100_sxm_80gb");
  const [roof, setRoof] = useState<RooflineResponse | null>(null);
  const [calibration, setCalibration] = useState<CalibrationResponse | null>(null);
  const [calibrationText, setCalibrationText] = useState("");
  const [calibrationFormat, setCalibrationFormat] = useState<"jsonl" | "prometheus">("jsonl");
  const [calibrationSourceName, setCalibrationSourceName] = useState("");
  const [calibrationSourceRef, setCalibrationSourceRef] = useState("");
  const [calibrating, setCalibrating] = useState(false);
  const [calibrationError, setCalibrationError] = useState("");
  const [sim, setSim] = useState<ServingSimResponse | null>(null);
  const [presets, setPresets] = useState<MissionPreset[]>([]);
  const [activePresetId, setActivePresetId] = useState<string>(initialPresetId || "enterprise_coding_agent_70b");
  const [form, setForm] = useState<MissionFormState>(DEFAULT_MISSION);
  const [compiled, setCompiled] = useState<MissionCompileResponse | null>(null);
  const [compiling, setCompiling] = useState(false);
  const [compareData, setCompareData] = useState<MissionCompareResponse | null>(null);
  const [comparing, setComparing] = useState(false);
  const [liveReceipt, setLiveReceipt] = useState<MissionLiveVerifyResponse | null>(null);
  const [verifyingLive, setVerifyingLive] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [reviewPlanId, setReviewPlanId] = useState("");
  const [exportingReviewBundle, setExportingReviewBundle] = useState(false);
  const [reviewBundleError, setReviewBundleError] = useState("");
  const [artifactTab, setArtifactTab] = useState<ArtifactTab>("router_yaml");
  const [missionContractInput, setMissionContractInput] = useState("");
  const [missionContractOutput, setMissionContractOutput] = useState("");
  const [missionContractError, setMissionContractError] = useState("");
  const [compilingContract, setCompilingContract] = useState(false);
  const [missionContractCopied, setMissionContractCopied] = useState(false);

  useEffect(() => {
    try {
      const params = new URLSearchParams(window.location.search);
      const b64 = params.get("handoff_b64");
      if (b64) {
        const normalized = b64.replace(/-/g, "+").replace(/_/g, "/");
        const decoded = atob(normalized);
        const parsed = JSON.parse(decoded);
        if (parsed && typeof parsed === "object" && "mission_spec" in parsed && "evidence_bundles" in parsed) {
          setMissionContractInput(JSON.stringify(parsed, null, 2));
        }
      } else {
        const stored = sessionStorage.getItem("roofline-handoff-contract");
        if (stored) {
          setMissionContractInput(stored);
          sessionStorage.removeItem("roofline-handoff-contract");
        }
      }
    } catch {
      // Ignore malformed external handoff parameters
    }
  }, []);

  useEffect(() => {
    void api.roofline(hw).then(setRoof);
    void api.simulateServing({ hardware_id: hw, num_gpus: 8 }).then(setSim);
    setCalibration(null);
  }, [hw]);

  const importCalibration = async () => {
    setCalibrating(true); setCalibrationError(""); setCalibration(null);
    try {
      const result = await api.calibrateTelemetry({ format: calibrationFormat, hardware_id: hw,
        source_name: calibrationSourceName, source_ref: calibrationSourceRef, source_text: calibrationText });
      setCalibration(result);
    } catch (error) { setCalibrationError(error instanceof Error ? error.message : String(error)); }
    finally { setCalibrating(false); }
  };

  const compilePayload = async (payload: MissionFormState, presetId: string) => {
    setActivePresetId(presetId);
    setForm(payload);
    setCompiling(true);
    setCompareData(null);
    setLiveReceipt(null);
    try {
      const res = await api.compileMission(payload as unknown as Record<string, unknown>);
      setCompiled(res);
    } finally {
      setCompiling(false);
    }
  };

  const runPreset = async (preset: MissionPreset) => {
    const { preset_id, ...payload } = preset;
    await compilePayload(payload, preset_id);
  };

  const handleCompare = async () => {
    setComparing(true);
    try {
      const res = await api.compareMission(form as unknown as Record<string, unknown>);
      setCompareData(res);
    } finally {
      setComparing(false);
    }
  };

  const handleVerifyLive = async () => {
    setVerifyingLive(true);
    try {
      const res = await api.verifyMissionLive(form as unknown as Record<string, unknown>);
      setLiveReceipt(res);
    } finally {
      setVerifyingLive(false);
    }
  };

  const handleExportZip = async () => {
    setExporting(true);
    try {
      const blob = await api.exportMissionBundle(form as unknown as Record<string, unknown>);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `rooflineos-${form.modality}-${form.hardware_id}.zip`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } finally {
      setExporting(false);
    }
  };

  const handleExportReviewBundle = async () => {
    const planId = reviewPlanId.trim();
    if (!planId) return;
    setExportingReviewBundle(true);
    setReviewBundleError("");
    try {
      const blob = await api.exportContractReviewBundle(planId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `rooflineos-review-${planId.replace(/[^a-zA-Z0-9_-]/g, "-")}.zip`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (error) {
      setReviewBundleError(error instanceof Error ? error.message : String(error));
    } finally {
      setExportingReviewBundle(false);
    }
  };

  const handleCompileContract = async () => {
    setCompilingContract(true);
    setMissionContractError("");
    setMissionContractOutput("");
    setMissionContractCopied(false);
    try {
      const parsed: unknown = JSON.parse(missionContractInput);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        throw new Error("Paste a JSON object containing mission_spec and evidence_bundles.");
      }
      const candidate = parsed as Record<string, unknown>;
      const mission = candidate.mission_spec;
      const evidence = candidate.evidence_bundles;
      if (!mission || typeof mission !== "object" || Array.isArray(mission) || !Array.isArray(evidence) || evidence.length === 0 ||
          evidence.some((bundle) => !bundle || typeof bundle !== "object" || Array.isArray(bundle))) {
        throw new Error("mission_spec must be an object and evidence_bundles must contain at least one EvidenceBundle object.");
      }
      const missionSpec = mission as Record<string, unknown>;
      const evidenceBundles = evidence as Record<string, unknown>[];
      const planBundle = await api.compileContractMission({ mission_spec: missionSpec, evidence_bundles: evidenceBundles });
      setMissionContractOutput(JSON.stringify({
        mission_spec: missionSpec,
        evidence_bundles: evidenceBundles,
        plan_bundle: planBundle,
      }, null, 2));
    } catch (error) {
      setMissionContractError(error instanceof Error ? error.message : String(error));
    } finally {
      setCompilingContract(false);
    }
  };

  const copyMissionContract = async () => {
    try {
      await navigator.clipboard.writeText(missionContractOutput);
      setMissionContractCopied(true);
      setMissionContractError("");
    } catch (error) {
      setMissionContractError(error instanceof Error ? error.message : "Could not copy the plan handoff.");
    }
  };

  useEffect(() => {
    void api.missionPresets().then((res) => {
      setPresets(res.presets);
      if (res.presets.length > 0) {
        const chosen = (initialPresetId && res.presets.find((p) => p.preset_id === initialPresetId)) || res.presets[0];
        void runPreset(chosen);
      }
    });
  }, [initialPresetId]);

  const b1 = roof?.points.find((p) => p.batch_tokens === 1);
  const verdictIsSimulated = compiled?.telemetry_mode === "simulated_physics_kernel";
  const verdictIsFeasible = compiled?.verdict === "SIMULATED_FEASIBLE";
  const verdictLabel = verdictIsSimulated
    ? verdictIsFeasible
      ? "SIMULATED FEASIBLE · DEPLOYMENT NOT AUTHORIZED"
      : "SIMULATED REVIEW REQUIRED"
    : compiled?.verdict;

  return (
    <div>
      <ProvenanceBar
        equation="P_attained = min(P_peak, I * B_HBM)  |  I_ridge = P_peak / B_HBM"
        paperRef="MIT 6.5940 Lec 2–22 + Labs 1–12 · BitSmith + ElasticServe + TinyForge + FastGen + ClusterCoPilot"
        killCriterion="A measured target run must meet the declared quality/SLO floors and beat the strongest static baseline before acceptance."
      />

      <RooflineFloorSheet onNavigate={onNavigate} />

      <section className="card" style={{ marginBottom: "1rem" }} aria-labelledby="source-bound-compile-heading" data-testid="source-bound-compile">
        <h2 id="source-bound-compile-heading" style={{ margin: "0 0 0.35rem" }}>Compile an Atlas mission contract</h2>
        <aside className="sd-note sd-note--limit" role="note" style={{ marginBottom: "0.65rem" }}>
          <span className="sd-note__icon" aria-hidden="true">!</span>
          <div className="sd-note__body">
            <p className="sd-note__title">Review-only compilation</p>
            <div className="sd-note__text">
              Paste the exact <code>mission_spec</code> and source-pinned <code>evidence_bundles</code> from Atlas AgentOS. A signed RooflineOS session with <code>mission:compile</code> is required. The result is a simulated, unselected plan for read-only AgentOS review; it cannot run or deploy a candidate.
            </div>
          </div>
        </aside>
        <label className="ctrl" style={{ display: "block" }}>
          <span>MissionSpec and EvidenceBundle input (JSON)</span>
          <textarea
            value={missionContractInput}
            onChange={(event) => setMissionContractInput(event.target.value)}
            rows={9}
            spellCheck={false}
            placeholder={'Paste { "mission_spec": { ... }, "evidence_bundles": [ ... ] } from Atlas AgentOS.'}
            aria-label="MissionSpec and EvidenceBundle input (JSON)"
            data-testid="source-bound-compile-input"
            style={{ width: "100%", fontFamily: "var(--mono, monospace)", fontSize: "0.78rem" }}
          />
        </label>
        <div style={{ display: "flex", alignItems: "center", gap: "0.65rem", marginTop: "0.55rem" }}>
          <button
            type="button"
            className="btn-primary"
            onClick={() => void handleCompileContract()}
            disabled={compilingContract || !missionContractInput.trim()}
            data-testid="source-bound-compile-button"
          >
            {compilingContract ? "Compiling held plan…" : "Compile simulated PlanBundle"}
          </button>
          <span className="muted" style={{ fontSize: "0.78rem" }}>Production browser sessions require an upstream-set Secure, HttpOnly cookie and CSRF configuration.</span>
        </div>
        {missionContractError && <p role="alert" className="error">{missionContractError}</p>}
        {missionContractOutput && (
          <div style={{ marginTop: "0.8rem" }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "0.5rem", marginBottom: "0.4rem" }}>
              <strong style={{ fontSize: "0.85rem" }}>PlanBundle plus original inputs for AgentOS review</strong>
              <button type="button" className="btn-secondary" onClick={() => void copyMissionContract()} data-testid="copy-source-bound-handoff">
                {missionContractCopied ? "Copied" : "Copy handoff JSON"}
              </button>
            </div>
            <textarea
              value={missionContractOutput}
              readOnly
              rows={12}
              aria-label="Compiled MissionSpec and PlanBundle handoff (JSON)"
              data-testid="source-bound-compile-output"
              style={{ width: "100%", fontFamily: "var(--mono, monospace)", fontSize: "0.78rem" }}
            />
          </div>
        )}
      </section>

      <div className="card" style={{ marginBottom: "1rem" }} data-testid="mission-compiler-card">
        <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.75rem", marginBottom: "0.75rem" }}>
          <div>
            <h2 style={{ margin: 0 }}>Unified End-to-End Mission Compiler</h2>
            <div className="muted" style={{ fontSize: "0.85rem" }}>
              Couples BitSmith quantization, ElasticServe / roofline-router, TinyForge SRAM, FastGen visual, and ClusterCoPilot into simulation-derived plans and operator-reviewed artifacts. Compilation does not authorize deployment.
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
                background: verdictIsSimulated ? "rgba(245, 158, 11, 0.18)" : "rgba(16, 185, 129, 0.16)",
                color: "var(--warn)",
                border: "1px solid var(--warn)",
              }}
            >
              {verdictLabel}
            </span>
          )}
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginBottom: "0.75rem" }}>
          {presets.map((p) => {
            const active = p.preset_id === activePresetId;
            return (
              <button
                key={p.preset_id}
                type="button"
                data-testid={`preset-btn-${p.preset_id}`}
                className={active ? "btn-primary" : "btn-secondary"}
                onClick={() => void runPreset(p)}
                disabled={compiling}
              >
                {p.name}
              </button>
            );
          })}
        </div>

        <div className="controls" style={{ marginBottom: "0.85rem" }}>
          <label className="ctrl">
            <span>Modality</span>
            <select
              value={form.modality}
              onChange={(e) => setForm((f) => ({ ...f, modality: e.target.value, name: `Custom ${e.target.value} Mission` }))}
            >
              <option value="llm">LLM Serving (4-stage)</option>
              <option value="posttrain_peft">Post-Training / QLoRA</option>
              <option value="visual_diffusion">Visual / Video (FastGen)</option>
              <option value="edge_mcu">Edge MCU (256 KB SRAM)</option>
            </select>
          </label>
          <label className="ctrl">
            <span>Model (B)</span>
            <input
              type="number"
              min={0.004}
              max={1000}
              step={1}
              value={form.model_params_b}
              onChange={(e) => setForm((f) => ({ ...f, model_params_b: Number(e.target.value) || 1 }))}
              style={{ width: "86px" }}
            />
          </label>
          <label className="ctrl">
            <span>Hardware</span>
            <select
              value={form.hardware_id}
              onChange={(e) => setForm((f) => ({ ...f, hardware_id: e.target.value }))}
            >
              <option value="h100_sxm_80gb">H100 SXM (80 GB)</option>
              <option value="b200_192gb">B200 (192 GB)</option>
              <option value="rtx_5090_32gb">RTX 5090 (32 GB)</option>
              <option value="apple_m4_max_128gb">Apple M4 Max (128 GB)</option>
              <option value="jetson_thor_128gb">Jetson Thor (128 GB)</option>
              <option value="cortex_m7_256kb">Cortex-M7 (256 KB)</option>
            </select>
          </label>
          <label className="ctrl">
            <span>Devices</span>
            <input
              type="number"
              min={1}
              max={512}
              value={form.num_devices}
              onChange={(e) => setForm((f) => ({ ...f, num_devices: Math.max(1, Number(e.target.value) || 1) }))}
              style={{ width: "70px" }}
            />
          </label>
          <button
            type="button"
            className="btn-primary"
            data-testid="btn-compile-custom"
            onClick={() => void compilePayload(form, "custom")}
            disabled={compiling}
          >
            {compiling ? "Compiling…" : "Compile Custom"}
          </button>
          <button
            type="button"
            className="btn-secondary"
            data-testid="btn-compare-hardware"
            onClick={() => void handleCompare()}
            disabled={comparing}
          >
            {comparing ? "Comparing…" : "Compare Accelerators"}
          </button>
          <button
            type="button"
            className="btn-secondary"
            data-testid="btn-verify-live"
            onClick={() => void handleVerifyLive()}
            disabled={verifyingLive}
          >
            {verifyingLive ? "Verifying Live Proxy…" : "Verify on Live Proxy"}
          </button>
          <button
            type="button"
            className="btn-secondary"
            data-testid="btn-export-bundle"
            onClick={() => void handleExportZip()}
            disabled={exporting}
          >
            {exporting ? "Packaging…" : "Download Bundle (.zip)"}
          </button>
          {compiled && <button
            type="button"
            className="btn-secondary"
            data-testid="btn-send-policy-to-fleet"
            onClick={() => {
              sessionStorage.setItem("roofline-policy-b-on", String(compiled.hysteresis.b_on));
              sessionStorage.setItem("roofline-policy-b-off", String(compiled.hysteresis.b_off));
              sessionStorage.setItem("roofline-policy-prefix", "512");
              onNavigate("serving");
            }}
          >
            Review Compiled Policy in Fleet →
          </button>}
        </div>

        {compiled ? (
          <div className="grid-2" style={{ alignItems: "start" }}>
            <div>
              <div className="muted" style={{ fontSize: "0.82rem", marginBottom: "0.5rem" }}>
                <strong>Target:</strong> {compiled.hardware_name} · <strong>Modality:</strong> <code>{compiled.modality}</code> · <strong>Decode B=1 Util:</strong> {compiled.roofline_b1_util_pct}% · <strong>Hysteresis:</strong> ON≤{compiled.hysteresis.b_on} / OFF≥{compiled.hysteresis.b_off} · <strong>Kill Criterion:</strong> {compiled.kill_criterion}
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

        {liveReceipt && (
          <div
            data-testid="mission-live-receipt"
            style={{
              marginTop: "0.85rem",
              padding: "0.75rem",
              borderRadius: "8px",
              border: `1px solid ${liveReceipt.verified ? "var(--ok)" : "var(--warn)"}`,
              background: "var(--bg-subtle, rgba(16,185,129,0.06))",
            }}
          >
            <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: "0.5rem", marginBottom: "0.35rem" }}>
              <strong>In-Process Mock Router Verification (run #{liveReceipt.run_id})</strong>
              <span style={{ fontWeight: 700, color: liveReceipt.verified ? "var(--ok)" : "var(--warn)" }}>
                {liveReceipt.verified ? "VERIFIED_PASS" : "VERIFY_CHECK_FAILED"} · {liveReceipt.telemetry_mode}
              </span>
            </div>
            <div className="muted" style={{ fontSize: "0.8rem", marginBottom: "0.35rem" }}>
              This verifies router behavior only. Task quality and target hardware are not measured; deployment authorization is not granted.
            </div>
            <div className="muted" style={{ fontSize: "0.82rem" }}>
              Compiled Hysteresis: <code>ON ≤ {liveReceipt.compiled_hysteresis.b_on} / OFF ≥ {liveReceipt.compiled_hysteresis.b_off}</code> ·
              Requests: <strong>{liveReceipt.summary.total_requests}</strong> ·
              Latency p50/p95/p99: <strong>{liveReceipt.summary.p50_ms} / {liveReceipt.summary.p95_ms} / {liveReceipt.summary.p99_ms} ms</strong> ·
              Prefix Hit Rate: <strong>{liveReceipt.summary.prefix_hit_rate_pct}%</strong> ·
              Speculation ON/OFF: <strong>{liveReceipt.summary.speculation_on_requests} / {liveReceipt.summary.speculation_off_requests}</strong> ({liveReceipt.summary.speculation_toggles} toggles)
            </div>
          </div>
        )}

        {compareData && (
          <div style={{ marginTop: "0.85rem", overflowX: "auto" }} data-testid="mission-compare-table">
            <h3 style={{ margin: "0 0 0.45rem 0", fontSize: "0.95rem" }}>
              Simulated Accelerator Feasibility — No deployment authorization · Lowest-cost simulated-feasible candidate: <code>{compareData.recommended_hardware_id}</code>
            </h3>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.82rem" }}>
              <thead>
                <tr>
                  <th style={{ textAlign: "left", padding: "0.4rem" }}>Accelerator</th>
                  <th style={{ textAlign: "left", padding: "0.4rem" }}>Simulated Feasibility</th>
                  <th style={{ textAlign: "right", padding: "0.4rem" }}>Fleet $/hr</th>
                  <th style={{ textAlign: "right", padding: "0.4rem" }}>Decode B=1 Util</th>
                  <th style={{ textAlign: "left", padding: "0.4rem" }}>Hysteresis</th>
                  <th style={{ textAlign: "left", padding: "0.4rem" }}>Kill Criterion</th>
                </tr>
              </thead>
              <tbody>
                {compareData.candidates.map((c) => (
                  <tr key={c.hardware_id} style={{ borderTop: "1px solid var(--border)" }}>
                    <td style={{ padding: "0.4rem", fontWeight: c.hardware_id === compareData.recommended_hardware_id ? 700 : 400 }}>
                      {c.hardware_name}
                    </td>
                    <td style={{ padding: "0.4rem", color: "var(--warn)", fontWeight: 600 }}>
                      {c.verdict === "SIMULATED_FEASIBLE" ? "SIMULATED FEASIBLE" : c.verdict}
                    </td>
                    <td style={{ padding: "0.4rem", textAlign: "right" }}>${c.hourly_fleet_usd.toFixed(2)}</td>
                    <td style={{ padding: "0.4rem", textAlign: "right" }}>{c.roofline_b1_util_pct}%</td>
                    <td style={{ padding: "0.4rem" }}><code>{c.hysteresis.b_on}/{c.hysteresis.b_off}</code></td>
                    <td style={{ padding: "0.4rem" }} className="muted">{c.kill_criterion}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <section
          aria-labelledby="contract-review-bundle-heading"
          data-testid="contract-review-bundle"
          style={{ marginTop: "1rem", paddingTop: "0.85rem", borderTop: "1px solid var(--border)" }}
        >
          <h3 id="contract-review-bundle-heading" style={{ margin: "0 0 0.35rem", fontSize: "0.95rem" }}>
            Export persisted contract review bundle
          </h3>
          <p className="muted" style={{ margin: "0 0 0.55rem", fontSize: "0.8rem" }}>
            Enter a tenant-owned PlanBundle ID. This download requires a signed RooflineOS operator session with <code>mission:read</code>; it contains review evidence only and does not authorize execution or deployment.
          </p>
          <div style={{ display: "flex", flexWrap: "wrap", alignItems: "end", gap: "0.5rem" }}>
            <label className="ctrl" style={{ minWidth: "min(100%, 320px)" }}>
              <span>Persisted PlanBundle ID</span>
              <input
                type="text"
                value={reviewPlanId}
                onChange={(event) => setReviewPlanId(event.target.value)}
                placeholder="plan:…"
                aria-label="Persisted PlanBundle ID"
                data-testid="review-bundle-plan-id"
              />
            </label>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => void handleExportReviewBundle()}
              disabled={exportingReviewBundle || !reviewPlanId.trim()}
              data-testid="export-review-bundle-button"
            >
              {exportingReviewBundle ? "Preparing review archive…" : "Download review archive"}
            </button>
          </div>
          {reviewBundleError && <p role="alert" className="error">{reviewBundleError}</p>}
        </section>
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
          <h2>Theoretical Roofline and Measured Fit ({roof?.points[0]?.hardware_name ?? hw})</h2>
          {roof ? <RooflineChart data={roof} measured={calibration?.hardware_id === hw ? calibration.measured : null} /> : <p className="muted">Loading physics kernel…</p>}
          <div data-testid="calibration-import" style={{ borderTop: "1px solid var(--border)", marginTop: "0.8rem", paddingTop: "0.8rem" }}>
            <h3>Import measured telemetry</h3>
            <p className="muted">Provide aligned samples with timestamps, arithmetic intensity, achieved TFLOP/s, and a memory/compute regime. At least three memory-bound samples are required. Missing fields are not filled from the simulation.</p>
            <div className="controls">
              <label className="ctrl"><span>Format</span><select aria-label="Calibration format" value={calibrationFormat} onChange={(e) => setCalibrationFormat(e.target.value as "jsonl" | "prometheus")}><option value="jsonl">JSON Lines</option><option value="prometheus">Prometheus</option></select></label>
              <label className="ctrl"><span>Source name</span><input aria-label="Calibration source name" value={calibrationSourceName} onChange={(e) => setCalibrationSourceName(e.target.value)} maxLength={160} /></label>
              <label className="ctrl"><span>Source reference</span><input aria-label="Calibration source reference" value={calibrationSourceRef} onChange={(e) => setCalibrationSourceRef(e.target.value)} maxLength={512} /></label>
            </div>
            <label className="ctrl" style={{ display: "block", margin: "0.6rem 0" }}>
              <span>Raw telemetry text (maximum 256 KiB)</span>
              <textarea aria-label="Raw calibration telemetry" value={calibrationText} onChange={(e) => setCalibrationText(e.target.value)} rows={6} style={{ width: "100%", fontFamily: "monospace" }} />
            </label>
            <button type="button" className="btn-secondary" data-testid="btn-import-calibration" onClick={() => void importCalibration()}
              disabled={calibrating || !calibrationText.trim() || !calibrationSourceName.trim() || !calibrationSourceRef.trim()}>
              {calibrating ? "Checking samples…" : "Fit calibration and overlay"}
            </button>
            {calibrationError && <p role="alert" data-testid="calibration-error">{calibrationError}</p>}
            {calibration && <div data-testid="calibration-receipt" style={{ marginTop: "0.75rem" }}>
              <div><strong>Operator-supplied telemetry fit</strong> · {calibration.telemetry_mode} · ledger run {calibration.run_id} · {calibration.sample_count} samples ({calibration.memory_bound_sample_count} memory-bound)</div>
              <div>B_eff {calibration.measured.b_eff_tb_s} TB/s ± MAD {calibration.measured.b_eff_mad_tb_s} · measured ridge {calibration.measured.i_ridge_flops_per_byte} FLOPs/B</div>
              <div className="muted">SHA-256 of submitted bytes <code>{calibration.source_sha256}</code> · Source {calibration.source_ref} · origin not independently verified</div>
              {calibration.measured.kv_migration_latency_ms.available && <div>KV migration median {calibration.measured.kv_migration_latency_ms.median} ms (n={calibration.measured.kv_migration_latency_ms.sample_count})</div>}
              {calibration.drift_flags.length > 0 && <div role="alert">Drift flags: {calibration.drift_flags.map((flag) => `${flag.sample_id} ${flag.metric}=${flag.observed} (limit ${flag.limit})`).join("; ")}</div>}
              {calibration.drift_flags.length === 0 && <div>{calibration.drift_threshold_count > 0 ? `No drift in ${calibration.drift_threshold_count} supplied threshold checks.` : "No drift thresholds were supplied; no drift verdict is available."}</div>}
            </div>}
            {calibration && <div className="muted" style={{ marginTop: "0.4rem" }}>Solid curve: theoretical · dashed curve: imported fit. The measured fit uses the catalog peak compute ceiling; only bandwidth slope comes from the imported samples.</div>}
          </div>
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

      <PreflightGatePanel />
      <AuditLedgerPanel refreshSignal={(compiled?.run_id ?? 0) + (liveReceipt?.run_id ?? 0)} />
    </div>
  );
}
