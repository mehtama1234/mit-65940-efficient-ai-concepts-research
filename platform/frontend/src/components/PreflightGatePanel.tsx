import { useState } from "react";
import { api } from "../api/client";
import type { PreflightResponse } from "../types/contracts";

const FAMILIES = [
  { id: "serving", label: "Regime-Aware Serving" },
  { id: "precision", label: "Precision & Outlier Compilation" },
  { id: "edge", label: "Edge & Robotics (TinyForge)" },
  { id: "visual", label: "Realtime Visual & Video (FastGen)" },
  { id: "training", label: "Cluster Training & PEFT" },
] as const;

export function PreflightGatePanel() {
  const [family, setFamily] = useState<string>("serving");
  const [targetRef, setTargetRef] = useState<string>("");
  const [workloadRef, setWorkloadRef] = useState<string>("");
  const [reviewer, setReviewer] = useState<string>("");
  const [rollbackRef, setRollbackRef] = useState<string>("");
  const [receipt, setReceipt] = useState<PreflightResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const runPreflight = async () => {
    setLoading(true);
    try {
      const res = await api.evaluatePreflight({
        family,
        target_ref: targetRef,
        workload_ref: workloadRef,
        reviewer_principal: reviewer,
        rollback_ref: rollbackRef,
      });
      setReceipt(res);
    } finally {
      setLoading(false);
    }
  };

  const ready = receipt?.overall_status === "READY_FOR_EXTERNAL_ACCEPTANCE_RUN";

  return (
    <div className="card" style={{ marginTop: "1rem" }} data-testid="preflight-gate-card">
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.75rem", marginBottom: "0.75rem" }}>
        <div>
          <h2 style={{ margin: 0 }}>Production Acceptance Preflight Gate</h2>
          <div className="muted" style={{ fontSize: "0.84rem" }}>
            Audits shared governance (IdP/JWKS, signing keys, HTTPS CSRF, independent reviewer, rollback) and family-specific hardware/workload gates before any external acceptance run.
          </div>
        </div>
        {receipt && (
          <span
            data-testid="preflight-status-pill"
            style={{
              padding: "0.3rem 0.7rem",
              borderRadius: "999px",
              fontWeight: 700,
              fontSize: "0.78rem",
              background: ready ? "rgba(16, 185, 129, 0.16)" : "rgba(245, 158, 11, 0.18)",
              color: ready ? "var(--ok)" : "var(--warn)",
              border: `1px solid ${ready ? "var(--ok)" : "var(--warn)"}`,
            }}
          >
            {receipt.overall_status} ({receipt.passed_count}/{receipt.total_checks})
          </span>
        )}
      </div>

      <div className="controls" style={{ marginBottom: "0.75rem" }}>
        <label className="ctrl">
          <span>Workload Family</span>
          <select value={family} onChange={(e) => setFamily(e.target.value)} data-testid="preflight-family-select">
            {FAMILIES.map((f) => (
              <option key={f.id} value={f.id}>
                {f.label}
              </option>
            ))}
          </select>
        </label>
        <label className="ctrl">
          <span>Target URL / Device</span>
          <input
            type="text"
            placeholder="https://serving.internal.org"
            value={targetRef}
            onChange={(e) => setTargetRef(e.target.value)}
            style={{ width: "170px" }}
          />
        </label>
        <label className="ctrl">
          <span>Workload / Trace Ref</span>
          <input
            type="text"
            placeholder="trace:prod-sha256-..."
            value={workloadRef}
            onChange={(e) => setWorkloadRef(e.target.value)}
            style={{ width: "160px" }}
          />
        </label>
        <label className="ctrl">
          <span>Independent Reviewer</span>
          <input
            type="text"
            placeholder="user:reviewer@org"
            value={reviewer}
            onChange={(e) => setReviewer(e.target.value)}
            style={{ width: "150px" }}
          />
        </label>
        <label className="ctrl">
          <span>Rollback Ref</span>
          <input
            type="text"
            placeholder="runbook:rollback-v1"
            value={rollbackRef}
            onChange={(e) => setRollbackRef(e.target.value)}
            style={{ width: "150px" }}
          />
        </label>
        <button
          type="button"
          className="btn-primary"
          data-testid="btn-run-preflight"
          onClick={() => void runPreflight()}
          disabled={loading}
        >
          {loading ? "Auditing…" : "Run Production Gate Preflight"}
        </button>
      </div>

      {receipt && (
        <div data-testid="preflight-receipt">
          <div className="muted" style={{ fontSize: "0.8rem", marginBottom: "0.55rem" }}>
            <strong>Receipt SHA-256:</strong> <code>{receipt.receipt_sha256.slice(0, 16)}…</code> ·
            <strong> Host Env:</strong> <code>{receipt.environment_inventory.platform_environment}</code> ·
            <strong> GPU:</strong> {receipt.environment_inventory.nvidia_gpu_detected ? "Detected" : "Absent"} ·
            <strong> Disk Free:</strong> {receipt.environment_inventory.disk_free_gb} GB ·
            <strong> Claims Allowed:</strong> <code>false</code>
          </div>
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.82rem" }}>
              <thead>
                <tr>
                  <th style={{ textAlign: "left", padding: "0.35rem" }}>Gate</th>
                  <th style={{ textAlign: "left", padding: "0.35rem" }}>Status</th>
                  <th style={{ textAlign: "left", padding: "0.35rem" }}>Observed</th>
                  <th style={{ textAlign: "left", padding: "0.35rem" }}>Remediation</th>
                </tr>
              </thead>
              <tbody>
                {receipt.checks.map((c) => (
                  <tr key={c.id} style={{ borderTop: "1px solid var(--border)" }}>
                    <td style={{ padding: "0.35rem", fontWeight: 600 }}>{c.title}</td>
                    <td style={{ padding: "0.35rem", fontWeight: 700, color: c.passed ? "var(--ok)" : "var(--warn)" }}>
                      {c.status}
                    </td>
                    <td style={{ padding: "0.35rem" }} className="muted">{c.detail}</td>
                    <td style={{ padding: "0.35rem" }} className="muted">{c.remediation || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
