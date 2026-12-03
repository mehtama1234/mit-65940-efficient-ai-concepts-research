import { useEffect, useState } from "react";
import { api } from "../api/client";
import { ProvenanceBar } from "../components/ProvenanceBar";
import type { CrossDomainMissionResponse, FrontierSignalsResponse, KnowledgeGraphResponse } from "../types/contracts";

export function KnowledgeGraph({ onLaunchPreset }: { onLaunchPreset?: (presetId: string) => void }) {
  const [kg, setKg] = useState<KnowledgeGraphResponse | null>(null);
  const [frontier, setFrontier] = useState<FrontierSignalsResponse | null>(null);
  const [limitFilter, setLimitFilter] = useState("all");
  const [selectedSignals, setSelectedSignals] = useState<string[]>([]);
  const [crossDomain, setCrossDomain] = useState<CrossDomainMissionResponse | null>(null);
  const [crossDomainBusy, setCrossDomainBusy] = useState(false);
  const [crossDomainError, setCrossDomainError] = useState("");

  useEffect(() => {
    void api.knowledgeGraph().then(setKg);
    void api.frontierSignals().then(setFrontier);
  }, []);

  if (!kg) return <p className="muted">Loading knowledge graph…</p>;
  const limits = Array.from(new Set(kg.papers.map((p) => p.fundamental_limit))).sort();
  const filteredPapers = limitFilter === "all" ? kg.papers : kg.papers.filter((p) => p.fundamental_limit === limitFilter);
  const selectedThemeCount = new Set(frontier?.signals.filter((sig) => selectedSignals.includes(sig.slug)).map((sig) => sig.theme_id) ?? []).size;

  const compileSelectedSignals = async () => {
    setCrossDomainBusy(true); setCrossDomainError(""); setCrossDomain(null);
    try { setCrossDomain(await api.compileCrossDomainMissions(selectedSignals)); }
    catch (error) { setCrossDomainError(error instanceof Error ? error.message : String(error)); }
    finally { setCrossDomainBusy(false); }
  };

  return (
    <div>
      <ProvenanceBar
        equation="Research signals → source-pinned evidence → candidate hardware missions"
        paperRef="Live provenance loaded from frontier-signal-atlas, papers/paper-registry.json, mml/*.json, and data/exports/lab-verification-results.json"
        killCriterion="Every platform recommendation traces to a verified paper, equation, and disproof test"
      />

      {frontier && (
        <div className="card" style={{ marginBottom: "1rem" }} data-testid="frontier-signal-bridge">
          <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "0.5rem", marginBottom: "0.65rem" }}>
            <div>
              <h2 style={{ margin: 0 }}>Frontier Signal Atlas → Executable Mission Bridge ({frontier.count} Trends)</h2>
              <div className="muted" style={{ fontSize: "0.84rem" }}>
                Themes: {frontier.themes.map((theme) => <span key={theme.theme_id}><code>{theme.title}</code> ({theme.count}) · </span>)} Source: <code>{frontier.telemetry_mode}</code>.
                Packets remain draft evidence; mission budgets are physics-kernel candidates.
              </div>
            </div>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap", marginBottom: "0.65rem" }}>
            <button type="button" className="btn-primary" data-testid="btn-compile-cross-domain"
              onClick={() => void compileSelectedSignals()} disabled={crossDomainBusy || selectedSignals.length < 2 || selectedThemeCount < 2}>
              {crossDomainBusy ? "Compiling candidate missions…" : `Compile cross-theme candidates (${selectedSignals.length} selected)`}
            </button>
            <span className="muted">Select signals from at least two themes. Budget candidates do not prove deployability.</span>
          </div>
          {crossDomainError && <p role="alert" data-testid="cross-domain-error">{crossDomainError}</p>}
          {crossDomain && <div className="drawer" data-testid="cross-domain-mission-result">
            <h3>Cross-domain candidate missions</h3>
            <div className="muted">{crossDomain.telemetry_mode} · source {crossDomain.research_source_mode} · receipt {crossDomain.run_id}</div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(250px, 1fr))", gap: "0.5rem", marginTop: "0.5rem" }}>
              {crossDomain.candidates.map((candidate) => <div key={candidate.preset_id} className="card" data-testid={`cross-domain-candidate-${candidate.preset_id}`}>
                <strong>{candidate.mission_name}</strong><div>{candidate.hardware_name} · {candidate.device_count} device(s) · {candidate.hbm_gb_per_device} GB/device</div>
                <div>Free KV/activation budget: {candidate.free_kv_or_activation_gb} GB · ${candidate.hourly_fleet_cost_usd}/hour fleet</div>
                <div>Decode B=1 utilization: {candidate.roofline_b1_util_pct}% · {candidate.verdict}</div>
                <div className="muted">Kill criterion: {candidate.kill_criterion}</div>
                {onLaunchPreset && <button type="button" className="btn-secondary" onClick={() => onLaunchPreset(candidate.preset_id)}>Review candidate in Mission Compiler →</button>}
              </div>)}
            </div>
            <details style={{ marginTop: "0.5rem" }}><summary>Selected source packets</summary>
              {crossDomain.source_signals.map((signal) => <p key={signal.slug} className="muted"><code>{signal.theme_id}/{signal.slug}</code> · {signal.source_repo}:{signal.source_path} · SHA-256 <code>{signal.source_sha256}</code> · {signal.review_status} · {signal.fundamental_limit} · Disproof: {signal.disproof_test}</p>)}
            </details>
          </div>}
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
                    <span className="pill pill-muted">{sig.theme_id}</span>
                  </div>
                  <div style={{ fontWeight: 700, fontSize: "0.88rem" }}>{sig.title}</div>
                  <label style={{ display: "block", marginTop: "0.35rem", fontSize: "0.8rem" }}>
                    <input type="checkbox" data-testid={`select-frontier-signal-${sig.slug}`} aria-label={`Select signal ${sig.slug}`}
                      checked={selectedSignals.includes(sig.slug)} onChange={(e) => {
                        setSelectedSignals((items) => e.target.checked ? [...items, sig.slug] : items.filter((item) => item !== sig.slug));
                        setCrossDomain(null);
                      }} /> Select for cross-theme mission
                  </label>
                  <div className="muted" style={{ fontSize: "0.76rem", marginTop: "0.25rem" }}>{sig.review_status} · {sig.source_repo}:{sig.source_path}</div>
                  {sig.gap_diagnosis && (
                    <div className="muted" style={{ fontSize: "0.8rem", marginTop: "0.25rem" }}>
                      <strong>Gap:</strong> {sig.gap_diagnosis}
                    </div>
                  )}
                </div>
                {onLaunchPreset && sig.recommended_preset_id && (
                  <button
                    type="button"
                    className="btn-secondary"
                    data-testid={`launch-signal-${sig.slug}`}
                    style={{ fontSize: "0.78rem", alignSelf: "flex-start" }}
                    onClick={() => onLaunchPreset(sig.recommended_preset_id!)}
                  >
                    Launch in Mission Compiler →
                  </button>
                )}
                {!sig.recommended_preset_id && <div className="muted">No mission preset mapping is validated for this signal.</div>}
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
