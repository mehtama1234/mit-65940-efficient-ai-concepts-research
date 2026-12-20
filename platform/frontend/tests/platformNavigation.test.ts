import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  CLAIMS_HONESTY_LABEL,
  DEFAULT_ATLAS_ORIGIN,
  DEFAULT_ROOFLINE_TAB,
  HARDWARE_FAMILY_CARDS,
  ROOFLINE_TABS,
  VALID_ROOFLINE_TABS,
  activeStageForTab,
  buildJourneyStages,
  buildRooflineStations,
  buildTabUrl,
  formatStationDetail,
  isStationHighlighted,
  normalizeAtlasOrigin,
  readTabFromSearch,
  renderRooflineConferenceBriefMarkdown,
  resolveRooflineTab,
} from "../src/components/floorHelpers";

const BANNED_MARKETING_CLICHES = [
  "revolutionary",
  "paradigm shift",
  "state-of-the-art",
  "holistic",
  "unlocks",
  "seamless",
  "game-changer",
  "synergy",
];

describe("RooflineOS tab and URL sync helpers", () => {
  it("resolves all 7 declared workspace tabs and falls back to mission for unknown input", () => {
    assert.equal(ROOFLINE_TABS.length, 7);
    for (const tab of ROOFLINE_TABS) {
      assert.equal(resolveRooflineTab(tab.id), tab.id);
      assert.equal(VALID_ROOFLINE_TABS.has(tab.id), true);
    }
    assert.equal(resolveRooflineTab(""), DEFAULT_ROOFLINE_TAB);
    assert.equal(resolveRooflineTab(null), DEFAULT_ROOFLINE_TAB);
    assert.equal(resolveRooflineTab(undefined), DEFAULT_ROOFLINE_TAB);
    assert.equal(resolveRooflineTab("nonexistent"), DEFAULT_ROOFLINE_TAB);
  });

  it("reads ?tab= from URL search strings with safe fallback", () => {
    assert.equal(readTabFromSearch("?tab=quant"), "quant");
    assert.equal(readTabFromSearch("?run_id=42&tab=cluster"), "cluster");
    assert.equal(readTabFromSearch("?tab=invalid"), "mission");
    assert.equal(readTabFromSearch(""), "mission");
  });

  it("builds tab URLs while preserving unrelated query parameters and hash", () => {
    const base = "https://roofline.local/app?run_id=17&handoff_b64=abc123#ledger";

    const servingUrl = new URL(buildTabUrl(base, "serving"));
    assert.equal(servingUrl.searchParams.get("tab"), "serving");
    assert.equal(servingUrl.searchParams.get("run_id"), "17");
    assert.equal(servingUrl.searchParams.get("handoff_b64"), "abc123");
    assert.equal(servingUrl.hash, "#ledger");

    const missionUrl = new URL(buildTabUrl(servingUrl.toString(), "mission"));
    assert.equal(missionUrl.searchParams.has("tab"), false);
    assert.equal(missionUrl.searchParams.get("run_id"), "17");
    assert.equal(missionUrl.searchParams.get("handoff_b64"), "abc123");
    assert.equal(missionUrl.hash, "#ledger");

    const unknownUrl = new URL(buildTabUrl(servingUrl.toString(), "unknown_tab"));
    assert.equal(unknownUrl.searchParams.has("tab"), false);
  });
});

describe("PlatformJourneyBar stage and Atlas origin helpers", () => {
  it("normalizes Atlas origin and builds 6 ordered workflow stages", () => {
    assert.equal(normalizeAtlasOrigin(undefined), DEFAULT_ATLAS_ORIGIN);
    assert.equal(normalizeAtlasOrigin("https://atlas.example.org///"), "https://atlas.example.org");

    const stages = buildJourneyStages("https://atlas.example.org/");
    assert.equal(stages.length, 6);
    assert.deepEqual(
      stages.map((s) => s.step),
      [1, 2, 3, 4, 5, 6],
    );
    assert.equal(stages[0].href, "https://atlas.example.org/overview");
    assert.equal(stages[1].href, "https://atlas.example.org/evidence");
    assert.equal(stages[2].tab, "mission");
    assert.equal(stages[3].tab, "serving");
    assert.equal(stages[4].href, "https://atlas.example.org/blind");
    assert.equal(stages[5].tab, "mission");
  });

  it("maps workspace tabs to the expected journey stage and preserves claims_allowed: false", () => {
    assert.equal(CLAIMS_HONESTY_LABEL, "claims_allowed: false");
    assert.equal(activeStageForTab("knowledge"), 2);
    assert.equal(activeStageForTab("mission"), 3);
    assert.equal(activeStageForTab("unknown"), 3);
    for (const familyTab of ["serving", "quant", "edge", "cluster", "visual"]) {
      assert.equal(activeStageForTab(familyTab), 4);
    }
  });
});

describe("RooflineFloorSheet 5 hardware families and station contracts", () => {
  it("declares exactly 5 hardware families with valid tabs, HOLD external boundary, and claims_allowed: false", () => {
    assert.equal(HARDWARE_FAMILY_CARDS.length, 5);
    assert.deepEqual(
      HARDWARE_FAMILY_CARDS.map((f) => f.name),
      ["ElasticServe", "BitSmith", "TinyForge", "ClusterCoPilot", "FastGen"],
    );

    const seenTabs = new Set<string>();
    for (const family of HARDWARE_FAMILY_CARDS) {
      assert.equal(VALID_ROOFLINE_TABS.has(family.tab), true);
      assert.equal(seenTabs.has(family.tab), false);
      seenTabs.add(family.tab);
      assert.equal(family.local, "PASS (local)");
      assert.match(family.ext, /^HOLD \(/);
      assert.equal(family.claims_allowed, false);
    }
  });

  it("builds 6 floor stations with fail-closed Preflight Gate, Ghost GPU station, and claims_allowed: false", () => {
    const stations = buildRooflineStations("https://atlas.example.org/");
    assert.equal(stations.length, 6);
    assert.deepEqual(
      stations.map((s) => s.id),
      ["handoff", "compiler", "preflight", "families", "ledger", "gpu-ghost"],
    );

    const handoff = stations[0];
    const preflight = stations[2];
    const families = stations[3];
    const ghost = stations[5];

    assert.equal(handoff.href, "https://atlas.example.org/floor");
    assert.equal(preflight.isGate, true);
    assert.equal(ghost.isGhost, true);
    assert.match(ghost.metric, /HOLD/);

    for (const st of stations) {
      assert.equal(st.claims_allowed, false);
      if (st.tab) {
        assert.equal(VALID_ROOFLINE_TABS.has(st.tab), true);
      }
    }

    assert.equal(isStationHighlighted(preflight, "rehearsal"), true);
    assert.equal(isStationHighlighted(families, "rehearsal"), false);
    assert.equal(isStationHighlighted(families, "rollback"), true);
    assert.equal(isStationHighlighted(preflight, "blocked"), true);

    assert.equal(formatStationDetail(preflight, "rehearsal"), preflight.detail);
    assert.match(formatStationDetail(preflight, "blocked"), /Preflight blocked/);
    assert.match(formatStationDetail(families, "rollback"), /Canary rollback active/);
  });

  it("contains zero banned marketing cliches across station and hardware family copy", () => {
    const stations = buildRooflineStations(DEFAULT_ATLAS_ORIGIN);
    const corpus = [
      ...stations.flatMap((s) => [s.short, s.name, s.metric, s.detail]),
      ...HARDWARE_FAMILY_CARDS.flatMap((f) => [f.name, f.eq, f.gate, f.local, f.ext]),
    ]
      .join(" ")
      .toLowerCase();

    for (const cliche of BANNED_MARKETING_CLICHES) {
      assert.equal(corpus.includes(cliche), false, `Found banned cliche: ${cliche}`);
    }
  });

  it("renders a Markdown Hardware Conference Brief with 6 stations, 5 families, waiting_or_movement, claims_allowed: false, and HOLD gates", () => {
    const brief = renderRooflineConferenceBriefMarkdown();

    assert.match(brief, /^# RooflineOS Hardware Conference Brief/m);
    assert.equal(brief.includes("waiting_or_movement"), true);
    assert.equal(brief.includes("claims_allowed: false"), true);
    assert.equal(brief.includes("HOLD"), true);
    assert.equal(brief.includes(`${DEFAULT_ATLAS_ORIGIN}/conference`), true);

    for (const family of ["ElasticServe", "BitSmith", "TinyForge", "ClusterCoPilot", "FastGen"]) {
      assert.equal(brief.includes(family), true, `Missing hardware family: ${family}`);
    }

    for (const num of ["01", "02", "03", "04", "05", "06"]) {
      assert.equal(brief.includes(`Station ${num}`), true, `Missing floor station: ${num}`);
    }

    const customBrief = renderRooflineConferenceBriefMarkdown({
      atlasOrigin: "https://atlas.example.org///",
      mode: "blocked",
    });
    assert.equal(customBrief.includes("https://atlas.example.org/conference"), true);
    assert.equal(customBrief.includes("Preflight blocked"), true);
  });

  it("emits zero banned marketing cliches in renderRooflineConferenceBriefMarkdown output", () => {
    const modes = ["rehearsal", "blocked", "rollback"] as const;
    for (const mode of modes) {
      const lower = renderRooflineConferenceBriefMarkdown({ mode }).toLowerCase();
      for (const cliche of BANNED_MARKETING_CLICHES) {
        assert.equal(lower.includes(cliche), false, `Found banned cliche in ${mode} brief: ${cliche}`);
      }
    }
  });
});

