import { useEffect, useState } from "react";
import { api } from "../api/client";

export function MissionHandoffBanner() {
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
      if (
        !mission ||
        typeof mission !== "object" ||
        Array.isArray(mission) ||
        !Array.isArray(evidence) ||
        evidence.length === 0 ||
        evidence.some((bundle) => !bundle || typeof bundle !== "object" || Array.isArray(bundle))
      ) {
        throw new Error("mission_spec must be an object and evidence_bundles must contain at least one EvidenceBundle object.");
      }
      const missionSpec = mission as Record<string, unknown>;
      const evidenceBundles = evidence as Record<string, unknown>[];
      const planBundle = await api.compileContractMission({ mission_spec: missionSpec, evidence_bundles: evidenceBundles });
      setMissionContractOutput(
        JSON.stringify(
          {
            mission_spec: missionSpec,
            evidence_bundles: evidenceBundles,
            plan_bundle: planBundle,
          },
          null,
          2,
        ),
      );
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

  return (
    <section
      className="card"
      style={{ marginBottom: "1rem" }}
      aria-labelledby="source-bound-compile-heading"
      data-testid="source-bound-compile"
    >
      <h2 id="source-bound-compile-heading" style={{ margin: "0 0 0.35rem" }}>
        Compile an Atlas mission contract
      </h2>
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
        <span className="muted" style={{ fontSize: "0.78rem" }}>
          Production browser sessions require an upstream-set Secure, HttpOnly cookie and CSRF configuration.
        </span>
      </div>
      {missionContractError && <p role="alert" className="error">{missionContractError}</p>}
      {missionContractOutput && (
        <div style={{ marginTop: "0.8rem" }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "0.5rem", marginBottom: "0.4rem" }}>
            <strong style={{ fontSize: "0.85rem" }}>PlanBundle plus original inputs for AgentOS review</strong>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => void copyMissionContract()}
              data-testid="copy-source-bound-handoff"
            >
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
  );
}
