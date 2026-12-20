export const DEFAULT_ROOFLINE_TAB = "mission";
export const DEFAULT_ATLAS_ORIGIN = "http://127.0.0.1:3000";
export const CLAIMS_HONESTY_LABEL = "claims_allowed: false" as const;

export const ROOFLINE_TABS = [
  { id: "mission", label: "Mission Control" },
  { id: "serving", label: "ElasticServe" },
  { id: "quant", label: "BitSmith" },
  { id: "edge", label: "TinyForge" },
  { id: "cluster", label: "ClusterCoPilot" },
  { id: "visual", label: "FastGen" },
  { id: "knowledge", label: "Knowledge Graph" },
] as const;

export type RooflineTabId = (typeof ROOFLINE_TABS)[number]["id"];

export const VALID_ROOFLINE_TABS: ReadonlySet<string> = new Set<string>(
  ROOFLINE_TABS.map((t) => t.id),
);

export function resolveRooflineTab(candidate: string | null | undefined): RooflineTabId {
  if (candidate && VALID_ROOFLINE_TABS.has(candidate)) {
    return candidate as RooflineTabId;
  }
  return DEFAULT_ROOFLINE_TAB;
}

export function readTabFromSearch(search: string): RooflineTabId {
  try {
    const param = new URLSearchParams(search).get("tab");
    return resolveRooflineTab(param);
  } catch {
    return DEFAULT_ROOFLINE_TAB;
  }
}

export function buildTabUrl(currentHref: string, nextTab: string): string {
  const resolved = resolveRooflineTab(nextTab);
  const url = new URL(currentHref);
  if (resolved === DEFAULT_ROOFLINE_TAB) {
    url.searchParams.delete("tab");
  } else {
    url.searchParams.set("tab", resolved);
  }
  return url.toString();
}

export function normalizeAtlasOrigin(rawOrigin?: string): string {
  const trimmed = (rawOrigin || "").trim();
  const base = trimmed || DEFAULT_ATLAS_ORIGIN;
  return base.replace(/\/+$/, "");
}

export interface JourneyStage {
  step: number;
  label: string;
  target: "atlas" | "roofline";
  href?: string;
  tab?: RooflineTabId;
}

export function buildJourneyStages(atlasOrigin: string): JourneyStage[] {
  const origin = normalizeAtlasOrigin(atlasOrigin);
  return [
    { step: 1, label: "Question", target: "atlas", href: `${origin}/overview` },
    { step: 2, label: "Evidence", target: "atlas", href: `${origin}/evidence` },
    { step: 3, label: "Plan & Compile", target: "roofline", tab: "mission" },
    { step: 4, label: "Execute & Rollout", target: "roofline", tab: "serving" },
    { step: 5, label: "Blind Review", target: "atlas", href: `${origin}/blind` },
    { step: 6, label: "Audit Ledger", target: "roofline", tab: "mission" },
  ];
}

export function activeStageForTab(tab: string): number {
  const resolved = resolveRooflineTab(tab);
  if (resolved === "knowledge") return 2;
  if (resolved === "mission") return 3;
  return 4;
}

export type FloorSimulationMode = "rehearsal" | "blocked" | "rollback";

export interface RooflineStation {
  id: string;
  num: string;
  short: string;
  name: string;
  metric: string;
  detail: string;
  tab?: RooflineTabId;
  href?: string;
  isGate?: boolean;
  isGhost?: boolean;
  claims_allowed: false;
  x: number;
}

export function buildRooflineStations(atlasOrigin: string): RooflineStation[] {
  const origin = normalizeAtlasOrigin(atlasOrigin);
  return [
    {
      id: "handoff",
      num: "01",
      short: "Atlas Handoff",
      name: "Signal-Desk MissionSpec (?handoff_b64=)",
      metric: "Digest-pinned v1",
      detail: "Receives source-pinned MissionSpec + EvidenceBundle directly from Signal-Desk Studio.",
      href: `${origin}/floor`,
      claims_allowed: false,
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
      claims_allowed: false,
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
      claims_allowed: false,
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
      claims_allowed: false,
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
      claims_allowed: false,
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
      claims_allowed: false,
      x: 744,
    },
  ];
}

export interface HardwareFamilyCard {
  tab: RooflineTabId;
  name: string;
  eq: string;
  gate: string;
  local: string;
  ext: string;
  claims_allowed: false;
}

export const HARDWARE_FAMILY_CARDS: readonly HardwareFamilyCard[] = [
  {
    tab: "serving",
    name: "ElasticServe",
    eq: "P = min(P_peak, I · B_HBM)",
    gate: "TTFT <= 500ms · TPOT <= 35ms",
    local: "PASS (local)",
    ext: "HOLD (GPU)",
    claims_allowed: false,
  },
  {
    tab: "quant",
    name: "BitSmith",
    eq: "MSE(W·X, Q(W)·X)",
    gate: "Rel L2 <= 5% · INT4",
    local: "PASS (local)",
    ext: "HOLD (GPU)",
    claims_allowed: false,
  },
  {
    tab: "edge",
    name: "TinyForge",
    eq: "Peak SRAM <= Budget",
    gate: "Zero OOM · Patch schedule",
    local: "PASS (local)",
    ext: "HOLD (MCU)",
    claims_allowed: false,
  },
  {
    tab: "cluster",
    name: "ClusterCoPilot",
    eq: "Mem_GPU = State / (DP·TP·PP)",
    gate: "Fits HBM · Bubble <= 15%",
    local: "PASS (local)",
    ext: "HOLD (Cluster)",
    claims_allowed: false,
  },
  {
    tab: "visual",
    name: "FastGen",
    eq: "FLOPs ∝ Tokens² · Steps",
    gate: "Token budget <= Ceiling",
    local: "PASS (local)",
    ext: "HOLD (GPU)",
    claims_allowed: false,
  },
] as const;

export function isStationHighlighted(
  station: RooflineStation,
  mode: FloorSimulationMode,
): boolean {
  return Boolean(
    station.isGate ||
      (mode === "rollback" && station.id === "families") ||
      (mode === "blocked" && station.id === "preflight"),
  );
}

export function formatStationDetail(
  station: RooflineStation,
  mode: FloorSimulationMode,
): string {
  if (mode === "blocked") {
    return `${station.detail} (Preflight blocked: external GPU & OIDC/JWKS required.)`;
  }
  if (mode === "rollback") {
    return `${station.detail} (Canary rollback active: reverted router policy on SLA breach.)`;
  }
  return station.detail;
}

export interface RooflineConferenceBriefOptions {
  atlasOrigin?: string;
  mode?: FloorSimulationMode;
}

export function renderRooflineConferenceBriefMarkdown(
  options: RooflineConferenceBriefOptions = {},
): string {
  const origin = normalizeAtlasOrigin(options.atlasOrigin);
  const mode: FloorSimulationMode = options.mode ?? "rehearsal";
  const stations = buildRooflineStations(origin);

  const lines: string[] = [
    "# RooflineOS Hardware Conference Brief",
    "",
    `- Review Gate: \`${CLAIMS_HONESTY_LABEL}\` (\`draft_awaiting_meaning_review\`)`,
    `- External Hardware Gate: \`HOLD\` (0/5 external hardware targets closed; local rehearsal only)`,
    `- Fundamental Limit: \`waiting_or_movement\` (compute cores sit idle waiting for weights, activations, and KV-cache bytes to move across HBM, SRAM, and cluster links)`,
    `- Active Simulation State: \`${mode}\``,
    `- Companion Atlas Conference Desk: ${origin}/conference`,
    "",
    "## 1. Plain-Language Hardware Bottleneck (`waiting_or_movement`)",
    "",
    "Most modern AI workloads stall not because math units run out of arithmetic speed, but because data takes too long to move from memory into the compute core.",
    "RooflineOS checks every deployment plan against memory bandwidth, on-chip SRAM, quantization error, and interconnect limits before any run leaves local rehearsal.",
    "",
    "## 2. Six RooflineOS Floor Stations",
    "",
    ...stations.map((st) => {
      const tag = st.isGhost ? " [GHOST · HOLD]" : st.isGate ? " [FAIL-CLOSED GATE]" : "";
      const detail = formatStationDetail(st, mode);
      return `- **Station ${st.num} — ${st.short} (${st.name})**${tag} · \`${st.metric}\`: ${detail} (\`${CLAIMS_HONESTY_LABEL}\`)`;
    }),
    "",
    "## 3. Five Hardware Families & External Gates",
    "",
    "| Family | Roofline / Budget Equation | Target Gate | Local Status | External Hardware Gate | Claims |",
    "| --- | --- | --- | --- | --- | --- |",
    ...HARDWARE_FAMILY_CARDS.map(
      (fam) =>
        `| ${fam.name} | \`${fam.eq}\` | ${fam.gate} | ${fam.local} | ${fam.ext} | \`${CLAIMS_HONESTY_LABEL}\` |`,
    ),
    "",
    "## 4. External Acceptance Boundary (`HOLD`)",
    "",
    "- Local deterministic verification passes inside the rehearsal floor, but external promotion stays closed (`HOLD`) until live target hardware (NVIDIA GPU, MCU, or multi-node cluster), OIDC/JWKS identity verification, signing keys, and independent human review all pass.",
    `- All figures and rehearsal checks in this brief remain \`${CLAIMS_HONESTY_LABEL}\` until human meaning review is recorded.`,
    "",
  ];

  return lines.join("\n");
}

