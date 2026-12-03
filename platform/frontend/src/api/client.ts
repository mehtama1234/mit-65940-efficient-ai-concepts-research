import type {
  ClusterPlanResponse,
  EdgeSynthResponse,
  KnowledgeGraphResponse,
  LiveRouterBenchResponse,
  MissionCompileResponse,
  MissionPreset,
  QuantCompileResponse,
  RooflineResponse,
  ServingSimResponse,
  TensorProfileResponse,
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
  compileQuant: (body: Record<string, unknown>) =>
    req<QuantCompileResponse>("/api/v1/quant/compile", { method: "POST", body: JSON.stringify(body) }),
  profileTensors: (body: Record<string, unknown>) =>
    req<TensorProfileResponse>("/api/v1/quant/profile-tensors", { method: "POST", body: JSON.stringify(body) }),
  synthesizeEdge: (body: Record<string, unknown>) =>
    req<EdgeSynthResponse>("/api/v1/edge/synthesize", { method: "POST", body: JSON.stringify(body) }),
  planCluster: (body: Record<string, unknown>) =>
    req<ClusterPlanResponse>("/api/v1/cluster/plan", { method: "POST", body: JSON.stringify(body) }),
  planVisual: (body: Record<string, unknown>) =>
    req<VisualPlanResponse>("/api/v1/visual/plan", { method: "POST", body: JSON.stringify(body) }),
  missionPresets: () => req<{ presets: MissionPreset[] }>("/api/v1/mission/presets"),
  compileMission: (body: Record<string, unknown>) =>
    req<MissionCompileResponse>("/api/v1/mission/compile", { method: "POST", body: JSON.stringify(body) }),
  knowledgeGraph: () => req<KnowledgeGraphResponse>("/api/v1/knowledge/graph"),
};
