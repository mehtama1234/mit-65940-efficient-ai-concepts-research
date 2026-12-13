import { useState } from "react";
import type {
  MissionCompareResponse,
  MissionCompileResponse,
  MissionLiveVerifyResponse,
} from "../types/contracts";

type ArtifactTab = "router_yaml" | "launch_sh" | "quant_recipe_json" | "adr_markdown";

const ARTIFACT_LABELS: Record<ArtifactTab, string> = {
  router_yaml: "roofline-router.yaml",
  launch_sh: "launch.sh",
  quant_recipe_json: "quant-recipe.json",
  adr_markdown: "ADR Report (.md)",
};

interface MissionRunSummaryProps {
  compiled: MissionCompileResponse | null;
  liveReceipt: MissionLiveVerifyResponse | null;
  compareData: MissionCompareResponse | null;
}

export function MissionRunSummary({ compiled, liveReceipt, compareData }: MissionRunSummaryProps) {
  const [artifactTab, setArtifactTab] = useState<ArtifactTab>("router_yaml");

  return (
    <>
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
    </>
  );
}
