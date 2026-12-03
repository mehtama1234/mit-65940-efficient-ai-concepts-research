import { useEffect, useState } from "react";
import { api } from "../api/client";
import { ProvenanceBar } from "../components/ProvenanceBar";
import type { FrontierSignalsResponse, KnowledgeGraphResponse } from "../types/contracts";

export function KnowledgeGraph({ onLaunchPreset }: { onLaunchPreset?: (presetId: string) => void }) {
  const [kg, setKg] = useState<KnowledgeGraphResponse | null>(null);
  const [frontier, setFrontier] = useState<FrontierSignalsResponse | null>(null);
  const [limitFilter, setLimitFilter] = useState("all");

  useEffect(() => {
    void api.knowledgeGraph().then(setKg);
    void api.frontierSignals().then(setFrontier);
  }, []);

  if (!kg) return <p className="muted">Loading knowledge graph…</p>;
  const limits = Array.from(new Set(kg.papers.map((p) => p.fundamental_limit))).sort();
  const filteredPapers = limitFilter === "all" ? kg.papers : kg.papers.filter((p) => p.fundamental_limit === limitFilter);

  return (
    <div>
      <ProvenanceBar
        equation="Frontier Signals (9) → Papers (21) → MML Packets (12) → Zero-GPU Labs (12) → Executable Missions"
        paperRef="Live provenance loaded from frontier-signal-atlas, papers/paper-registry.json, mml/*.json, and data/exports/lab-verification-results.json"
        killCriterion="Every platform recommendation traces to a verified paper, equation, and disproof test"
      />

      {frontier && (
        <div className="card" style={{ marginBottom: "1rem" }} data-testid="frontier-signal-bridge">
          <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.5rem", marginBottom: "0.65rem" }}>
            <div>
              <h2 style={{ margin: 0 }}>Frontier Signal Atlas → Executable Mission Bridge ({frontier.count} Trends)</h2>
              <div className="muted" style={{ fontSize: "0.84rem" }}>
                Theme: <code>{frontier.theme_id}</code> · Source: <code>{frontier.telemetry_mode}</code> · Launch any pinned research trend directly into the Mission Compiler.
              </div>
            </div>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(270px, 1fr))", gap: "0.65rem" }}>
            {frontier.signals.map((sig) => (
              <div
                key={sig.slug}
                data-testid={`frontier-signal-${sig.slug}`}
                style={{
                  padding: "0.7rem",
                  borderRadius: "8px",
                  border: "1px solid var(--border)",
                  background: "var(--bg-subtle, rgba(128,128,128,0.05))",
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "space-between",
                  gap: "0.45rem",
                }}
              >
                <div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", marginBottom: "0.3rem" }}>
                    <span className="pill pill-accent">{sig.fundamental_limit}</span>
                    <span className="pill pill-muted">{sig.maturity}</span>
                  </div>
                  <div style={{ fontWeight: 700, fontSize: "0.88rem" }}>{sig.title}</div>
                  {sig.gap_diagnosis && (
                    <div className="muted" style={{ fontSize: "0.8rem", marginTop: "0.25rem" }}>
                      <strong>Gap:</strong> {sig.gap_diagnosis}
                    </div>
                  )}
                </div>
                {onLaunchPreset && (
                  <button
                    type="button"
                    className="btn-secondary"
                    data-testid={`launch-signal-${sig.slug}`}
                    style={{ fontSize: "0.78rem", alignSelf: "flex-start" }}
                    onClick={() => onLaunchPreset(sig.recommended_preset_id)}
                  >
                    Launch in Mission Compiler →
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="controls">
        <button type="button" className={limitFilter === "all" ? "btn-primary" : "btn-secondary"} onClick={() => setLimitFilter("all")}>
          All Papers ({kg.counts.papers})
        </button>
        {limits.map((l) => (
          <button key={l} type="button" className={limitFilter === l ? "btn-primary" : "btn-secondary"} onClick={() => setLimitFilter(l)}>
            {l}
          </button>
        ))}
      </div>

      <div className="grid-2">
        <div className="card">
          <h2>Paper &amp; Findings Registry ({filteredPapers.length})</h2>
          <div style={{ display: "grid", gap: "0.75rem" }}>
            {filteredPapers.map((p) => (
              <div key={p.id} className="drawer" style={{ marginTop: 0 }}>
                <span className="pill pill-accent">{p.fundamental_limit}</span> <span className="pill pill-muted">{p.year}</span>
                <div style={{ fontWeight: 700, marginTop: "0.3rem" }}>{p.title}</div>
                <div className="muted" style={{ marginTop: "0.2rem" }}>{p.core_mechanism}</div>
                <div style={{ fontSize: "0.8rem", marginTop: "0.25rem" }}><strong>Failure mode:</strong> {p.failure_mode}</div>
              </div>
            ))}
          </div>
        </div>
        <div className="card">
          <h2>MML Plain-Language Recall Checks ({kg.counts.mml_packets})</h2>
          <div style={{ display: "grid", gap: "0.75rem" }}>
            {kg.mml_packets.slice(0, 6).map((m) => (
              <div key={m.slug} className="drawer" style={{ marginTop: 0 }}>
                <span className="pill pill-ok">{m.fundamental_limit}</span>
                <div style={{ fontWeight: 700, marginTop: "0.25rem" }}>{m.title}</div>
                <p className="muted" style={{ margin: "0.25rem 0" }}>{m.layer_1_plain_answer}</p>
                <details>
                  <summary style={{ cursor: "pointer", fontWeight: 600 }}>Transfer Quiz &amp; Rubric</summary>
                  <p style={{ margin: "0.35rem 0" }}><strong>Scenario:</strong> {m.transfer.scenario}</p>
                  <p style={{ margin: "0.35rem 0" }}><strong>Strong:</strong> {m.rubric.strong}</p>
                </details>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
