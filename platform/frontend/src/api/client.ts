import type {
  ClusterPlanResponse,
  CalibrationResponse,
  CrossDomainMissionResponse,
  EdgeSynthResponse,
  FrontierSignalsResponse,
  GovernedRolloutResponse,
  KnowledgeGraphResponse,
  LedgerDiffResponse,
  LedgerRunsResponse,
  LiveRouterBenchResponse,
  MissionCompareResponse,
  MissionCompileResponse,
  MissionLiveVerifyResponse,
  MissionPreset,
  PreflightResponse,
  QuantCompileResponse,
  RooflineResponse,
  RouterFleetPolicyResponse,
  RouterFleetResponse,
  ServingSimResponse,
  TensorProfileResponse,
  UploadedTensorProfileResponse,
  VisualPlanResponse,
} from "../types/contracts";

async function req<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    throw new Error(`API ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  roofline: (hardwareId: string) =>
    req<RooflineResponse>(`/api/v1/serving/roofline?hardware_id=${encodeURIComponent(hardwareId)}`),
  simulateServing: (body: Record<string, unknown>) =>
    req<ServingSimResponse>("/api/v1/serving/simulate", { method: "POST", body: JSON.stringify(body) }),
  runLiveRouterBench: () =>
    req<LiveRouterBenchResponse>("/api/v1/serving/run-live-router-bench", { method: "POST" }),
  inspectRouterFleet: (targets: string[]) =>
    req<RouterFleetResponse>("/api/v1/serving/fleet/status", { method: "POST", body: JSON.stringify({ targets }) }),
  applyRouterFleetPolicy: (body: { targets: string[]; b_on: number; b_off: number; prefix_chars: number }) =>
    req<RouterFleetPolicyResponse>("/api/v1/serving/fleet/policy", { method: "POST", body: JSON.stringify(body) }),
  calibrateTelemetry: (body: { format: "jsonl" | "prometheus"; hardware_id: string; source_name: string; source_ref: string; source_text: string }) =>
    req<CalibrationResponse>("/api/v1/ledger/calibrate", { method: "POST", body: JSON.stringify(body) }),
  compileQuant: (body: Record<string, unknown>) =>
    req<QuantCompileResponse>("/api/v1/quant/compile", { method: "POST", body: JSON.stringify(body) }),
  profileTensors: (body: Record<string, unknown>) =>
    req<TensorProfileResponse>("/api/v1/quant/profile-tensors", { method: "POST", body: JSON.stringify(body) }),
  profileSafetensors: async (file: File, activationName: string, weightName: string, svdRank: number): Promise<UploadedTensorProfileResponse> => {
    const q = new URLSearchParams({ filename: file.name, activation_tensor_name: activationName,
      weight_tensor_name: weightName, svd_rank: String(svdRank) });
    const res = await fetch(`/api/v1/quant/profile-safetensors?${q.toString()}`, {
      method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: file,
    });
    if (!res.ok) throw new Error(`API ${res.status}: ${await res.text()}`);
    return res.json() as Promise<UploadedTensorProfileResponse>;
  },
  synthesizeEdge: (body: Record<string, unknown>) =>
    req<EdgeSynthResponse>("/api/v1/edge/synthesize", { method: "POST", body: JSON.stringify(body) }),
  planCluster: (body: Record<string, unknown>) =>
    req<ClusterPlanResponse>("/api/v1/cluster/plan", { method: "POST", body: JSON.stringify(body) }),
  planVisual: (body: Record<string, unknown>) =>
    req<VisualPlanResponse>("/api/v1/visual/plan", { method: "POST", body: JSON.stringify(body) }),
  missionPresets: () => req<{ presets: MissionPreset[] }>("/api/v1/mission/presets"),
  compileContractMission: async (body: { mission_spec: Record<string, unknown>; evidence_bundles: Record<string, unknown>[] }) => {
    const csrfResponse = await fetch("/api/v1/mission/session/csrf", { credentials: "same-origin" });
    if (!csrfResponse.ok) {
      throw new Error(`API ${csrfResponse.status}: ${await csrfResponse.text()}`);
    }
    const { csrf_token: csrfToken } = (await csrfResponse.json()) as { csrf_token: string };
    return req<Record<string, unknown>>("/api/v1/mission/compile-contract", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrfToken },
      body: JSON.stringify(body),
    });
  },
  compileMission: (body: Record<string, unknown>) =>
    req<MissionCompileResponse>("/api/v1/mission/compile", { method: "POST", body: JSON.stringify(body) }),
  compareMission: (body: Record<string, unknown>) =>
    req<MissionCompareResponse>("/api/v1/mission/compare", { method: "POST", body: JSON.stringify(body) }),
  verifyMissionLive: (body: Record<string, unknown>) =>
    req<MissionLiveVerifyResponse>("/api/v1/mission/verify-live", { method: "POST", body: JSON.stringify(body) }),
  exportMissionBundle: async (body: Record<string, unknown>): Promise<Blob> => {
    const res = await fetch("/api/v1/mission/export-bundle", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      throw new Error(`API ${res.status}: ${await res.text()}`);
    }
    return res.blob();
  },
  exportContractReviewBundle: async (planId: string): Promise<Blob> => {
    const res = await fetch(`/api/v1/mission/contracts/${encodeURIComponent(planId)}/export-review-bundle`, {
      method: "GET",
      credentials: "same-origin",
    });
    if (!res.ok) {
      throw new Error(`API ${res.status}: ${await res.text()}`);
    }
    return res.blob();
  },
  ledgerRuns: (module?: string, limit = 12) => {
    const q = new URLSearchParams({ limit: String(limit) });
    if (module) q.set("module", module);
    return req<LedgerRunsResponse>(`/api/v1/ledger/runs?${q.toString()}`);
  },
  ledgerDiff: (runA: number, runB: number) =>
    req<LedgerDiffResponse>(`/api/v1/ledger/diff?run_a=${runA}&run_b=${runB}`),
  knowledgeGraph: () => req<KnowledgeGraphResponse>("/api/v1/knowledge/graph"),
  frontierSignals: () => req<FrontierSignalsResponse>("/api/v1/knowledge/frontier-signals"),
  compileCrossDomainMissions: (signalSlugs: string[]) =>
    req<CrossDomainMissionResponse>("/api/v1/knowledge/cross-domain-missions", {
      method: "POST", body: JSON.stringify({ signal_slugs: signalSlugs }),
    }),
  evaluatePreflight: (body: Record<string, unknown>) =>
    req<PreflightResponse>("/api/v1/preflight/evaluate", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  governedRollout: (body: Record<string, unknown>, bearerToken?: string) =>
    req<GovernedRolloutResponse>("/api/v1/serving/fleet/governed-rollout", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(bearerToken ? { Authorization: `Bearer ${bearerToken}` } : {}),
      },
      body: JSON.stringify(body),
    }),
  rollbackFleet: (body: Record<string, unknown>, bearerToken?: string) =>
    req<GovernedRolloutResponse>("/api/v1/serving/fleet/rollback", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(bearerToken ? { Authorization: `Bearer ${bearerToken}` } : {}),
      },
      body: JSON.stringify(body),
    }),
};
