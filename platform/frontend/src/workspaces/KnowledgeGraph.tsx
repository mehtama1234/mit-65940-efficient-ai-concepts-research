import { useEffect, useState } from "react";
import { api } from "../api/client";
import { ProvenanceBar } from "../components/ProvenanceBar";
import type { KnowledgeGraphResponse } from "../types/contracts";

export function KnowledgeGraph() {
  const [kg, setKg] = useState<KnowledgeGraphResponse | null>(null);
  const [limitFilter, setLimitFilter] = useState("all");

  useEffect(() => {
    void api.knowledgeGraph().then(setKg);
  }, []);

  if (!kg) return <p className="muted">Loading knowledge graph…</p>;
  const limits = Array.from(new Set(kg.papers.map((p) => p.fundamental_limit))).sort();
  const filteredPapers = limitFilter === "all" ? kg.papers : kg.papers.filter((p) => p.fundamental_limit === limitFilter);

  return (
    <div>
      <ProvenanceBar
        equation="Papers (21) → MML Packets (11) → Zero-GPU Labs (11) → North-Star Products (5)"
        paperRef="Live repository provenance loaded from papers/paper-registry.json, mml/*.json, and data/exports/lab-verification-results.json"
        killCriterion="Every platform recommendation traces to a verified paper, equation, and disproof test"
      />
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
