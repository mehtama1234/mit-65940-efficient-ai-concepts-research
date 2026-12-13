import { useState } from "react";
import { ATLAS_ORIGIN } from "./PlatformJourneyBar";

interface RooflineStation {
  id: string;
  num: string;
  short: string;
  name: string;
  metric: string;
  detail: string;
  tab?: string;
  href?: string;
  isGate?: boolean;
  isGhost?: boolean;
  x: number;
}

const STATIONS: RooflineStation[] = [
  {
    id: "handoff",
    num: "01",
    short: "Atlas Handoff",
    name: "Signal-Desk MissionSpec (?handoff_b64=)",
    metric: "Digest-pinned v1",
    detail: "Receives source-pinned MissionSpec + EvidenceBundle directly from Signal-Desk Studio.",
    href: `${ATLAS_ORIGIN}/floor`,
    x: 24,
  },
  {
    id: "compiler",
    num: "02",
    short: "Compiler",
    name: "Roofline Mission Compiler",
    metric: "Physics ceilings",
    detail: "Checks batch, KV cache, quantization, SRAM, and cluster budgets against roofline equations.",
    tab: "mission",
    x: 168,
  },
  {
    id: "preflight",
    num: "03",
    short: "Preflight Gate",
    name: "Production Acceptance Preflight Gate",
    metric: "Fail-closed check",
    detail: "Blocks external promotion until OIDC/JWKS, signing keys, and target hardware checks exit 0.",
    tab: "mission",
    isGate: true,
    x: 312,
  },
  {
    id: "families",
    num: "04",
    short: "5 Families",
    name: "ElasticServe · BitSmith · TinyForge · Cluster · FastGen",
    metric: "5 hardware planes",
    detail: "Dedicated workspaces for Serving, Quantization, Edge MCU, Distributed Cluster, and Visual Diffusion.",
    tab: "serving",
    x: 456,
  },
  {
    id: "ledger",
    num: "05",
    short: "Audit Ledger",
    name: "SQLite Audit Ledger & Drift Feedback",
    metric: "?drift_b64= return",
    detail: "Records every run, computes metric diffs, and emits SHA-256 drift proposals back to Atlas Blinded Review.",
    tab: "mission",
    x: 600,
  },
  {
    id: "gpu-ghost",
    num: "06",
    short: "External GPU",
    name: "External Hardware Acceptance (Ghost)",
    metric: "HOLD · 0/5 closed",
    detail: "Dashed ghost station: awaiting live NVIDIA GPU target, OIDC/JWKS issuer, and independent human review.",
    tab: "mission",
    isGhost: true,
    x: 744,
  },
];

export function RooflineFloorSheet({ onNavigate }: { onNavigate: (tab: string) => void }) {
  const [selectedId, setSelectedId] = useState<string>("preflight");
  const [mode, setMode] = useState<"rehearsal" | "blocked" | "rollback">("rehearsal");
  const active = STATIONS.find((s) => s.id === selectedId) || STATIONS[2];

  return (
    <section className="card s2s-r-sheet" style={{ marginBottom: "1rem" }} data-testid="roofline-floor-sheet">
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "flex-start", gap: "0.75rem", marginBottom: "0.75rem" }}>
        <div>
          <div className="muted" style={{ fontSize: "0.76rem", textTransform: "uppercase", letterSpacing: "0.06em" }}>
            Sheet 00 · RooflineOS Hardware Execution Floor (Sense-to-Silicon Parity)
          </div>
          <h2 style={{ margin: "0.2rem 0 0.25rem" }}>5 hardware families held at one fail-closed Preflight Gate.</h2>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem", alignItems: "center" }}>
          <select
            aria-label="Roofline floor simulation state"
            value={mode}
            onChange={(e) => setMode(e.target.value as typeof mode)}
            style={{ padding: "0.35rem 0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--surface-2)", color: "var(--fg)" }}
          >
            <option value="rehearsal">State: Local Rehearsal</option>
            <option value="blocked">State: Preflight Blocked</option>
            <option value="rollback">State: Canary Auto-Rollback</option>
          </select>
          <a
            href={`${ATLAS_ORIGIN}/floor`}
            target="_blank"
            rel="noopener noreferrer"
            className="btn-secondary"
            style={{ textDecoration: "none", display: "inline-block" }}
          >
            Open Atlas Floor Sheet ↗
          </a>
        </div>
      </div>

      <div className="s2s-r-desk">
        <svg
          viewBox="0 0 886 205"
          role="img"
          aria-label="2.5D hardware execution floor of RooflineOS"
          className="s2s-r-svg"
        >
          <title>ROOFLINE-000 Floor — 5 Active Stations and 1 Ghost External GPU Acceptance Station</title>
          <defs>
            <marker id="s2s-r-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="currentColor" />
            </marker>
          </defs>
          <line x1="16" y1="176" x2="870" y2="176" stroke="var(--border)" strokeWidth="1" />
          {STATIONS.map((st, idx) => {
            const isSel = st.id === active.id;
            const y = 78;
            const topPts = `${st.x + 12},${y - 20} ${st.x + 124},${y - 20} ${st.x + 112},${y} ${st.x},${y}`;
            const rightPts = `${st.x + 112},${y} ${st.x + 124},${y - 20} ${st.x + 124},${y + 46} ${st.x + 112},${y + 66}`;
            const isHighlightedGate =
              st.isGate || (mode === "rollback" && st.id === "families") || (mode === "blocked" && st.id === "preflight");
            const stroke = st.isGhost ? "var(--muted)" : isHighlightedGate || isSel ? "var(--accent)" : "var(--border)";
            const fillFront = st.isGhost ? "transparent" : isHighlightedGate ? "var(--accent-soft)" : "var(--surface)";
            const fillTop = st.isGhost ? "transparent" : "var(--surface-2)";
            return (
              <g
                key={st.id}
                style={{ cursor: "pointer" }}
                tabIndex={0}
                role="button"
                aria-label={`Roofline station ${st.num}: ${st.name}`}
                data-testid={`roofline-floor-station-${st.id}`}
                onClick={() => setSelectedId(st.id)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    setSelectedId(st.id);
                  }
                }}
              >
                <polygon points={topPts} fill={fillTop} stroke={stroke} strokeWidth="1.3" strokeDasharray={st.isGhost ? "5 4" : undefined} />
                <polygon points={rightPts} fill={fillTop} stroke={stroke} strokeWidth="1.3" strokeDasharray={st.isGhost ? "5 4" : undefined} />
                <rect x={st.x} y={y} width="112" height="66" rx="2" fill={fillFront} stroke={stroke} strokeWidth={isSel ? "2.2" : "1.4"} strokeDasharray={st.isGhost ? "5 4" : undefined} />
                <text x={st.x + 10} y={y + 18} fill="var(--accent)" fontSize="11" fontWeight="700" fontFamily="var(--font-mono)">
                  {st.num}
                </text>
                <text x={st.x + 10} y={y + 36} fill="var(--fg)" fontSize="12.5" fontWeight="700">
                  {st.short}
                </text>
                <text x={st.x + 10} y={y + 54} fill="var(--muted)" fontSize="10" fontFamily="var(--font-mono)">
                  {st.metric}
                </text>
                {idx < STATIONS.length - 1 && (
                  <line
                    x1={st.x + 124}
                    y1={y + 24}
                    x2={st.x + 140}
                    y2={y + 24}
                    stroke="var(--accent)"
                    strokeWidth="1.6"
                    markerEnd="url(#s2s-r-arr)"
                  />
                )}
              </g>
            );
          })}
        </svg>
      </div>

      <div className="drawer" style={{ marginTop: "0.65rem", display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.65rem" }}>
        <div>
          <strong>Station {active.num}: {active.name}</strong>
          <div className="muted" style={{ fontSize: "0.82rem", marginTop: "0.2rem" }}>
            {active.detail}
            {mode === "blocked" && " (Preflight blocked: external GPU & OIDC/JWKS required.)"}
            {mode === "rollback" && " (Canary rollback active: reverted router policy on SLA breach.)"}
          </div>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
          {active.id === "families" ? (
            <>
              <button type="button" className="btn-secondary" onClick={() => onNavigate("serving")}>ElasticServe</button>
              <button type="button" className="btn-secondary" onClick={() => onNavigate("quant")}>BitSmith</button>
              <button type="button" className="btn-secondary" onClick={() => onNavigate("edge")}>TinyForge</button>
              <button type="button" className="btn-secondary" onClick={() => onNavigate("cluster")}>ClusterCoPilot</button>
              <button type="button" className="btn-secondary" onClick={() => onNavigate("visual")}>FastGen</button>
            </>
          ) : active.href ? (
            <a href={active.href} target="_blank" rel="noopener noreferrer" className="btn-primary" style={{ textDecoration: "none" }}>
              Open Atlas Floor ↗
            </a>
          ) : (
            <button type="button" className="btn-secondary" onClick={() => active.tab && onNavigate(active.tab)}>
              Focus {active.short}
            </button>
          )}
        </div>
      </div>

      <div
        data-testid="roofline-five-family-depth"
        style={{
          marginTop: "0.75rem",
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
          gap: "0.55rem",
        }}
      >
        {[
          { tab: "serving", name: "ElasticServe", eq: "P = min(P_peak, I · B_HBM)", gate: "TTFT <= 500ms · TPOT <= 35ms", local: "PASS (local)", ext: "HOLD (GPU)" },
          { tab: "quant", name: "BitSmith", eq: "MSE(W·X, Q(W)·X)", gate: "Rel L2 <= 5% · INT4", local: "PASS (local)", ext: "HOLD (GPU)" },
          { tab: "edge", name: "TinyForge", eq: "Peak SRAM <= Budget", gate: "Zero OOM · Patch schedule", local: "PASS (local)", ext: "HOLD (MCU)" },
          { tab: "cluster", name: "ClusterCoPilot", eq: "Mem_GPU = State / (DP·TP·PP)", gate: "Fits HBM · Bubble <= 15%", local: "PASS (local)", ext: "HOLD (Cluster)" },
          { tab: "visual", name: "FastGen", eq: "FLOPs ∝ Tokens² · Steps", gate: "Token budget <= Ceiling", local: "PASS (local)", ext: "HOLD (GPU)" },
        ].map((fam) => (
          <button
            key={fam.tab}
            type="button"
            className="drawer"
            style={{ marginTop: 0, textAlign: "left", cursor: "pointer" }}
            onClick={() => onNavigate(fam.tab)}
          >
            <div style={{ fontWeight: 700, fontSize: "0.86rem" }}>{fam.name} →</div>
            <div className="muted" style={{ fontSize: "0.74rem", fontFamily: "var(--font-mono)", marginTop: "0.15rem" }}>
              {fam.eq}
            </div>
            <div className="muted" style={{ fontSize: "0.75rem", marginTop: "0.2rem" }}>
              {fam.gate}
            </div>
            <div style={{ marginTop: "0.35rem", display: "flex", gap: "0.3rem", flexWrap: "wrap" }}>
              <span className="pill pill-ok">{fam.local}</span>
              <span className="pill pill-muted">{fam.ext}</span>
            </div>
          </button>
        ))}
      </div>

      <div style={{ marginTop: "0.65rem", paddingTop: "0.5rem", borderTop: "1px solid var(--border)", display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: "0.5rem", fontSize: "0.78rem" }} className="muted">
        <span>FIG. 1 — RooflineOS execution floor &amp; 5-family depth strip. Dashed ghost: external hardware acceptance (hold).</span>
        <code>ROOFLINE-000/001 FLOOR · DRAFT · REV B</code>
      </div>
    </section>
  );
}
