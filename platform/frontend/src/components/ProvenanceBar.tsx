import { useState } from "react";

interface Props {
  equation: string;
  paperRef: string;
  killCriterion: string;
  telemetryMode?: string;
}

export function ProvenanceBar({ equation, paperRef, killCriterion, telemetryMode = "SIMULATED · Zero-GPU Physics Kernel" }: Props) {
  const [open, setOpen] = useState(false);
  return (
    <div className="prov-bar">
      <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
        <span className="pill pill-accent">{telemetryMode}</span>
        <span className="pill pill-muted">Kill Check: {killCriterion}</span>
      </div>
      <button type="button" className="btn-secondary" onClick={() => setOpen((v) => !v)}>
        {open ? "Hide Equation & Paper" : "Show Governing Equation & Paper"}
      </button>
      {open && (
        <div className="drawer" style={{ width: "100%" }}>
          <div><strong>Governing Equation:</strong> <code>{equation}</code></div>
          <div style={{ marginTop: "0.35rem" }}><strong>Backed by:</strong> {paperRef}</div>
        </div>
      )}
    </div>
  );
}
