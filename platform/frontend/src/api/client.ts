import type {
  ClusterPlanResponse,
  CalibrationResponse,
  CrossDomainMissionResponse,
  DriftFeedbackProposalResponse,
  EdgeSynthResponse,
  FrontierSignalsResponse,
  GovernedRolloutResponse,
  HealthResponse,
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
  ReadinessResponse,
  RooflineResponse,
  RouterFleetPolicyResponse,
  RouterFleetResponse,
  ServingSimResponse,
  TensorProfileResponse,
  UploadedTensorProfileResponse,
  VisualPlanResponse,
} from "../types/contracts";

export class ApiClientError extends Error {
  readonly status: number;
  readonly detail: string;

  constructor(message: string, status: number, detail = "") {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.detail = detail;
  }
}

export function explainApiFailure(status: number, rawBody: string): { message: string; detail: string } {
  let detail = rawBody.trim();
  try {
    const parsed = JSON.parse(rawBody) as { detail?: unknown; message?: unknown };
    if (typeof parsed.detail === "string") {
      detail = parsed.detail;
    } else if (Array.isArray(parsed.detail)) {
      detail = parsed.detail
        .map((item) => {
          if (item && typeof item === "object") {
            const issue = item as { loc?: unknown[]; msg?: unknown };
            const field = Array.isArray(issue.loc) ? issue.loc.slice(-1)[0] : undefined;
            return [field, issue.msg].filter((v) => typeof v === "string").join(": ");
          }
          return String(item);
        })
        .filter(Boolean)
        .join("; ");
    } else if (parsed.detail && typeof parsed.detail === "object") {
      const obj = parsed.detail as { message?: unknown };
      detail = typeof obj.message === "string" ? obj.message : JSON.stringify(parsed.detail);
    } else if (typeof parsed.message === "string") {
      detail = parsed.message;
    }
  } catch {
    // Keep plain-text proxy or gateway errors readable.
  }
  const clipped = detail.slice(0, 320);
  if (status === 401) {
    return {
      message: `Authentication required (401). Sign in or provide a valid bearer token before retrying.${clipped ? ` ${clipped}` : ""}`,
      detail: clipped,
    };
  }
  if (status === 403) {
    return {
      message: `Action blocked by governance policy (403). Check required approval or role scope.${clipped ? ` ${clipped}` : ""}`,
      detail: clipped,
    };
  }
  if (status === 503) {
    return {
      message: `Service gate closed (503). Check target availability or required admin token.${clipped ? ` ${clipped}` : ""}`,
      detail: clipped,
    };
  }
  return {
    message: clipped ? `Request failed (${status}): ${clipped}` : `Request failed (${status}).`,
    detail: clipped,
  };
}

const DEFAULT_TIMEOUT_MS = 25_000;

async function req<T>(url: string, init?: RequestInit, timeoutMs = DEFAULT_TIMEOUT_MS): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      signal: init?.signal ?? controller.signal,
      ...init,
    });
    if (!res.ok) {
      const raw = await res.text();
      const { message, detail } = explainApiFailure(res.status, raw);
      throw new ApiClientError(message, res.status, detail);
    }
    return (await res.json()) as Promise<T>;
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiClientError(`Request timed out after ${Math.round(timeoutMs / 1000)}s. Verify the RooflineOS API is reachable.`, 408);
    }
    throw err;
  } finally {
    window.clearTimeout(timer);
  }
}

export async function fetchReadiness(): Promise<ReadinessResponse | null> {
  try {
    return await req<ReadinessResponse>("/api/v1/ready", undefined, 5_000);
  } catch {
    return null;
  }
}

export const api = {
  health: () => req<HealthResponse>("/api/v1/health", undefined, 5_000),
  ready: () => req<ReadinessResponse>("/api/v1/ready", undefined, 5_000),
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
  proposeDriftFeedback: (body: {
    run_id: number;
    reason: string;
    disproof_signal: "weakens" | "triggers_disproof" | "baseline" | "strengthens";
    target_atlas_slug: string;
  }) =>
    req<DriftFeedbackProposalResponse>("/api/v1/ledger/propose-drift-feedback", {
      method: "POST",
      body: JSON.stringify(body),
    }),
};
