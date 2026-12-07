import { useEffect, useRef, useState } from "react";
import { api } from "../api/client";
import { KvBlockHeatmap } from "../components/KvBlockHeatmap";
import { ProvenanceBar } from "../components/ProvenanceBar";
import type { GovernedRolloutResponse, LiveRouterBenchResponse, RegimeEvent, RouterFleetResponse, ServingSimResponse, ServingTick } from "../types/contracts";

export function ElasticServe() {
  const [hw, setHw] = useState("h100_sxm_80gb");
  const [profile, setProfile] = useState("mixed_chat_and_coding_agents");
  const [sim, setSim] = useState<ServingSimResponse | null>(null);
  const [liveTicks, setLiveTicks] = useState<ServingTick[]>([]);
  const [liveEvents, setLiveEvents] = useState<RegimeEvent[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [routerBench, setRouterBench] = useState<LiveRouterBenchResponse | null>(null);
  const [routerLoading, setRouterLoading] = useState(false);
  const [fleetTargets, setFleetTargets] = useState(() => localStorage.getItem("roofline-router-fleet") || "http://127.0.0.1:8080");
  const [bOn, setBOn] = useState(() => Number(sessionStorage.getItem("roofline-policy-b-on") || 18));
  const [bOff, setBOff] = useState(() => Number(sessionStorage.getItem("roofline-policy-b-off") || 24));
  const [prefixChars, setPrefixChars] = useState(() => Number(sessionStorage.getItem("roofline-policy-prefix") || 512));
  const [fleet, setFleet] = useState<RouterFleetResponse | null>(null);
  const [fleetError, setFleetError] = useState("");
  const [fleetBusy, setFleetBusy] = useState(false);
  const [approvalRef, setApprovalRef] = useState("");
  const [rollbackRef, setRollbackRef] = useState("runbook:router-rollback-v1");
  const [killMaxMs, setKillMaxMs] = useState(250);
  const [rolloutReceipt, setRolloutReceipt] = useState<GovernedRolloutResponse | null>(null);
  const [rolloutBusy, setRolloutBusy] = useState(false);
  const [rolloutError, setRolloutError] = useState("");
  const esRef = useRef<EventSource | null>(null);

  useEffect(() => {
    void api.simulateServing({ hardware_id: hw, workload_profile: profile, num_gpus: 8 }).then(setSim);
    return () => {
      esRef.current?.close();
    };
  }, [hw, profile]);

  const runLiveProxy = () => {
    setRouterLoading(true);
    void api
      .runLiveRouterBench()
      .then(setRouterBench)
      .finally(() => setRouterLoading(false));
  };

  const selectedTargets = () => fleetTargets.split(/[\n,]+/).map((value) => value.trim()).filter(Boolean);
  const inspectFleet = async () => {
    setFleetBusy(true); setFleetError("");
    try {
      const targets = selectedTargets();
      localStorage.setItem("roofline-router-fleet", targets.join("\n"));
      setFleet(await api.inspectRouterFleet(targets));
    } catch (error) { setFleetError(error instanceof Error ? error.message : String(error)); }
    finally { setFleetBusy(false); }
  };
  const executeGovernedRollout = async () => {
    setRolloutBusy(true); setRolloutError("");
    try {
      const res = await api.governedRollout({
        targets: selectedTargets(),
        b_on: bOn,
        b_off: bOff,
        prefix_chars: prefixChars,
        approval_ref: approvalRef,
        rollback_ref: rollbackRef,
        kill_max_avg_latency_ms: killMaxMs,
      });
      setRolloutReceipt(res);
    } catch (error) {
      setRolloutError(error instanceof Error ? error.message : String(error));
    } finally {
      setRolloutBusy(false);
    }
  };
  const executeManualRollback = async () => {
    const snap = rolloutReceipt?.targets?.[0]?.rollback_snapshot;
    if (!snap) return;
    setRolloutBusy(true); setRolloutError("");
    try {
      const res = await api.rollbackFleet({
        targets: selectedTargets(),
        b_on: snap.low_threshold,
        b_off: snap.high_threshold,
        prefix_chars: snap.prefix_chars,
        rollback_ref: rollbackRef,
      });
      setRolloutReceipt(res);
    } catch (error) {
      setRolloutError(error instanceof Error ? error.message : String(error));
    } finally {
      setRolloutBusy(false);
    }
  };
  const startStream = () => {
    esRef.current?.close();
    setLiveTicks([]);
    setLiveEvents([]);
    setStreaming(true);
    const es = new EventSource(`/api/v1/serving/stream?hardware_id=${encodeURIComponent(hw)}&workload_profile=${encodeURIComponent(profile)}&max_ticks=12`);
    esRef.current = es;
    es.addEventListener("tick", (e) => {
      const t = JSON.parse((e as MessageEvent).data) as ServingTick;
      setLiveTicks((prev) => [...prev, t]);
    });
    es.addEventListener("regime_switch", (e) => {
      const ev = JSON.parse((e as MessageEvent).data) as RegimeEvent;
      setLiveEvents((prev) => [...prev, ev]);
    });
    es.addEventListener("done", () => {
      setStreaming(false);
      es.close();
    });
    es.onerror = () => {
      setStreaming(false);
      es.close();
    };
  };

  const shownTicks = liveTicks.length > 0 ? liveTicks : sim?.ticks ?? [];
  const shownEvents = liveEvents.length > 0 ? liveEvents : sim?.events ?? [];

  return (
    <div>
      <ProvenanceBar
        equation="Speculation OFF at B >= B_off (deadband [18..24]); PD Circuit Breaker at KV_xfer > 15ms"
        paperRef="PagedAttention (vLLM) · DistServe (OSDI 24) · EAGLE-3 (NeurIPS 25) · DuoAttention / LServe"
        killCriterion="Regime switching overhead <= 15ms and beats static goodput/$"
      />
      <div className="controls">
        <label className="ctrl">
          <span>Hardware</span>
          <select value={hw} onChange={(e) => setHw(e.target.value)}>
            <option value="h100_sxm_80gb">H100 SXM (80 GB)</option>
            <option value="b200_192gb">B200 (192 GB)</option>
            <option value="rtx_5090_32gb">RTX 5090 (32 GB)</option>
          </select>
        </label>
        <label className="ctrl">
          <span>Workload Profile</span>
          <select value={profile} onChange={(e) => setProfile(e.target.value)}>
            <option value="mixed_chat_and_coding_agents">Mixed Chat + Coding Agents</option>
            <option value="coding_agents_heavy">Heavy Coding Agents (High Prefix Share)</option>
          </select>
        </label>
        <button type="button" className="btn-primary" onClick={startStream} disabled={streaming}>
          {streaming ? `Streaming SSE (${liveTicks.length}/12)…` : "Replay 24h Diurnal Traffic (SSE)"}
        </button>
        <button type="button" id="run-live-router-btn" className="btn-secondary" onClick={runLiveProxy} disabled={routerLoading}>
          {routerLoading ? "Running Live Proxy…" : "Run Live roofline-router Proxy"}
        </button>
      </div>

      <section className="card" data-testid="router-fleet-panel" style={{ margin: "0 0 1rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem", flexWrap: "wrap" }}>
          <div><h2 style={{ margin: 0 }}>Live Router Fleet</h2><p className="muted">Poll router status and Prometheus metrics. Unapproved policy writes require authenticated approvals; use the Governed Rollout drawer below with an explicit approval ref, rollback snapshot, and canary latency ceiling.</p></div>
          <span className="pill pill-muted">live_router_http</span>
        </div>
        <label className="ctrl" style={{ display: "block", marginBottom: "0.65rem" }}>
          <span>Router base URLs (one per line or comma separated)</span>
          <textarea aria-label="Router base URLs" value={fleetTargets} onChange={(e) => setFleetTargets(e.target.value)} rows={2} style={{ width: "100%" }} />
        </label>
        <div className="controls">
          <label className="ctrl"><span>b_on</span><input aria-label="Policy b_on" type="number" min={0} value={bOn} onChange={(e) => setBOn(Number(e.target.value))} /></label>
          <label className="ctrl"><span>b_off</span><input aria-label="Policy b_off" type="number" min={1} value={bOff} onChange={(e) => setBOff(Number(e.target.value))} /></label>
          <label className="ctrl"><span>prefix_chars</span><input aria-label="Policy prefix_chars" type="number" min={1} max={16384} value={prefixChars} onChange={(e) => setPrefixChars(Number(e.target.value))} /></label>
          <button type="button" className="btn-secondary" onClick={() => void inspectFleet()} disabled={fleetBusy || selectedTargets().length === 0}>{fleetBusy ? "Contacting routers…" : "Poll Fleet Status + Metrics"}</button>
          <button type="button" className="btn-primary" data-testid="btn-apply-fleet-policy" disabled title="Unapproved remote policy writes remain disabled; authenticated approvals, canary verification, and rollback are required">Apply Policy to Fleet (disabled)</button>
        </div>
        <details className="drawer" data-testid="governed-rollout-drawer" style={{ marginTop: "0.75rem" }}>
          <summary style={{ cursor: "pointer", fontWeight: 700 }}>Governed Rollout &amp; Automatic Canary Rollback</summary>
          <p className="muted" style={{ fontSize: "0.82rem", margin: "0.4rem 0 0.6rem" }}>
            Captures a pre-change rollback snapshot from each router, pushes the approved policy, verifies canary Prometheus latency against the kill ceiling, and automatically reverts on breach. Requires authenticated operator bearer token &amp; <code>ROOFLINE_ADMIN_TOKEN</code>.
          </p>
          <div className="controls">
            <label className="ctrl"><span>Approval Ref</span><input type="text" placeholder="approval:atlas-receipt-..." value={approvalRef} onChange={(e) => setApprovalRef(e.target.value)} style={{ width: "180px" }} /></label>
            <label className="ctrl"><span>Rollback Ref</span><input type="text" value={rollbackRef} onChange={(e) => setRollbackRef(e.target.value)} style={{ width: "170px" }} /></label>
            <label className="ctrl"><span>Canary Kill Max (ms)</span><input type="number" min={1} value={killMaxMs} onChange={(e) => setKillMaxMs(Number(e.target.value) || 250)} style={{ width: "90px" }} /></label>
            <button type="button" className="btn-primary" data-testid="btn-governed-rollout" disabled={rolloutBusy || approvalRef.trim().length < 8 || selectedTargets().length === 0} onClick={() => void executeGovernedRollout()}>
              {rolloutBusy ? "Executing Rollout…" : "Execute Governed Rollout"}
            </button>
            {rolloutReceipt?.targets?.[0]?.rollback_snapshot && (
              <button type="button" className="btn-secondary" data-testid="btn-manual-rollback" disabled={rolloutBusy} onClick={() => void executeManualRollback()}>
                Trigger Manual Rollback
              </button>
            )}
          </div>
          {rolloutError && <p role="alert" className="pill pill-warn">{rolloutError}</p>}
          {rolloutReceipt && (
            <pre className="code-box" data-testid="governed-rollout-receipt">{JSON.stringify(rolloutReceipt, null, 2)}</pre>
          )}
        </details>
        {fleetError && <p role="alert" className="pill pill-warn">{fleetError}</p>}
        {fleet && <div style={{ marginTop: "0.75rem" }} data-testid="router-fleet-status">
          {fleet.targets.map((item) => <details key={item.target} className="drawer" open>
            <summary><strong>{item.target}</strong> · {item.ok ? "status + metrics available" : "partial response or error"}</summary>
            {item.status_error && <p role="alert">Status: {item.status_error}</p>}{item.metrics_error && <p role="alert">Metrics: {item.metrics_error}</p>}
            {item.status && <pre className="code-box">{JSON.stringify(item.status, null, 2)}</pre>}{item.metrics && <details><summary>Prometheus metrics</summary><pre className="code-box">{item.metrics}</pre></details>}
          </details>)}
        </div>}
      </section>

      {routerBench && (
        <div className="card" id="live-router-panel" style={{ marginBottom: "1.1rem" }}>
          <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
            <h2>Live OpenAI Reverse Proxy Telemetry (<code>roofline-router</code>)</h2>
            <span className="pill pill-ok">{routerBench.telemetry_mode}</span>
          </div>
          <div className="grid-4" style={{ marginTop: "0.75rem", marginBottom: "0.5rem" }}>
            <div><div className="muted">Proxied Requests</div><strong>{routerBench.summary.total_requests}</strong></div>
            <div><div className="muted">Prefix-Cache Hit Rate</div><strong style={{ color: "var(--ok)" }}>{routerBench.summary.prefix_hit_rate_pct}%</strong></div>
            <div><div className="muted">P50 / P99 Latency</div><strong>{routerBench.summary.p50_ms} ms / {routerBench.summary.p99_ms} ms</strong></div>
            <div><div className="muted">Hysteresis Toggles</div><strong>{routerBench.summary.speculation_toggles}</strong></div>
          </div>
          <details>
            <summary style={{ cursor: "pointer", fontWeight: 600, fontSize: "0.84rem" }}>Inspect Raw Prometheus 0.0.4 /metrics Output</summary>
            <pre className="code-box">{routerBench.prometheus_metrics}</pre>
          </details>
        </div>
      )}

      {sim && (
        <div className="grid-4">
          <div className="card">
            <div className="muted">Goodput Gain vs Co-Located</div>
            <div className="kpi-val" style={{ color: "var(--ok)" }}>+{sim.summary.goodput_gain_vs_coloc_pct}%</div>
          </div>
          <div className="card">
            <div className="muted">Cost / 1M Tokens</div>
            <div className="kpi-val">${sim.summary.cost_per_million_tokens_usd}</div>
          </div>
          <div className="card">
            <div className="muted">DuoAttention 128k KV Cut</div>
            <div className="kpi-val" style={{ color: "var(--ok)" }}>{sim.summary.duo_kv_reduction_x}×</div>
          </div>
          <div className="card">
            <div className="muted">Policy Transitions</div>
            <div className="kpi-val">{shownEvents.length}</div>
          </div>
        </div>
      )}

      <div className="grid-2">
        <div className="card">
          <h2>Diurnal Goodput &amp; Live Regime Decisions</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Hour</th><th>Conc</th><th>Policy</th><th>Static Coloc</th><th>Regime-Aware</th></tr>
              </thead>
              <tbody>
                {shownTicks.map((t) => (
                  <tr key={t.hour}>
                    <td>{String(t.hour).padStart(2, "0")}:00</td>
                    <td>{t.concurrency}</td>
                    <td>
                      <span className={`pill ${t.speculation_on ? "pill-ok" : "pill-muted"}`}>Spec {t.speculation_on ? "ON" : "OFF"}</span>{" "}
                      <span className={`pill ${t.pd_disaggregated ? "pill-accent" : "pill-muted"}`}>{t.pd_disaggregated ? "PD" : "Coloc"}</span>
                    </td>
                    <td>{t.static_coloc.goodput_tok_s} t/s</td>
                    <td><strong>{t.regime_aware.goodput_tok_s} t/s</strong></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <h2>PagedAttention KV Block Heatmap</h2>
          {sim && (
            <KvBlockHeatmap
              requests={sim.kv_paging.sample_requests}
              contigWastePct={sim.kv_paging.contiguous_waste_pct}
              pagedWastePct={sim.kv_paging.paged_waste_pct}
            />
          )}
          <h3 style={{ marginTop: "1rem" }}>Hysteresis &amp; Circuit-Breaker Audit Log</h3>
          <div style={{ display: "grid", gap: "0.4rem", fontSize: "0.8rem" }}>
            {shownEvents.map((ev, i) => (
              <div key={i} className="drawer" style={{ marginTop: 0, padding: "0.5rem 0.65rem" }}>
                <strong>{ev.from_policy} → {ev.to_policy}</strong> ({ev.trigger_metric}) — <span className="muted">{ev.reason}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
