import { useCallback, useEffect, useState } from "react";
import { fetchReadiness } from "./api/client";
import { CommandPalette } from "./components/CommandPalette";
import { PlatformJourneyBar } from "./components/PlatformJourneyBar";
import { WorkspaceErrorBoundary } from "./components/WorkspaceErrorBoundary";
import type { ReadinessResponse } from "./types/contracts";
import { BitSmith } from "./workspaces/BitSmith";
import { ClusterCoPilot } from "./workspaces/ClusterCoPilot";
import { ElasticServe } from "./workspaces/ElasticServe";
import { FastGen } from "./workspaces/FastGen";
import { KnowledgeGraph } from "./workspaces/KnowledgeGraph";
import { MissionControl } from "./workspaces/MissionControl";
import { TinyForge } from "./workspaces/TinyForge";

const TABS = [
  { id: "mission", label: "Mission Control" },
  { id: "serving", label: "ElasticServe" },
  { id: "quant", label: "BitSmith" },
  { id: "edge", label: "TinyForge" },
  { id: "cluster", label: "ClusterCoPilot" },
  { id: "visual", label: "FastGen" },
  { id: "knowledge", label: "Knowledge Graph" },
] as const;

const VALID_TABS = new Set<string>(TABS.map((t) => t.id));

function readTabFromUrl(): string {
  try {
    const param = new URLSearchParams(window.location.search).get("tab") || "";
    return VALID_TABS.has(param) ? param : "mission";
  } catch {
    return "mission";
  }
}

export function App() {
  const [tab, setTab] = useState<string>(readTabFromUrl);
  const [launchPresetId, setLaunchPresetId] = useState<string | null>(null);
  const [paletteOpen, setPaletteOpen] = useState<boolean>(false);
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);
  const [theme, setTheme] = useState<"dark" | "light">(() => {
    try {
      return (localStorage.getItem("rooflineos-theme") as "dark" | "light") || "dark";
    } catch {
      return "dark";
    }
  });

  useEffect(() => {
    let active = true;
    const poll = () => {
      void fetchReadiness().then((data) => {
        if (active) setReadiness(data);
      });
    };
    poll();
    const timer = window.setInterval(poll, 30_000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme === "dark" ? "research-dark" : "research-light");
    try {
      localStorage.setItem("rooflineos-theme", theme);
    } catch {
      // ignore
    }
  }, [theme]);

  const navigateTab = useCallback((nextTab: string) => {
    const resolved = VALID_TABS.has(nextTab) ? nextTab : "mission";
    setTab(resolved);
    try {
      const url = new URL(window.location.href);
      if (resolved === "mission") {
        url.searchParams.delete("tab");
      } else {
        url.searchParams.set("tab", resolved);
      }
      if (url.toString() !== window.location.href) {
        window.history.pushState({ tab: resolved }, "", url.toString());
      }
    } catch {
      // ignore history errors in sandboxed frames
    }
  }, []);

  useEffect(() => {
    const onPopState = () => setTab(readTabFromUrl());
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPaletteOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  }, []);

  const handleLaunchPreset = (presetId: string) => {
    setLaunchPresetId(presetId);
    navigateTab("mission");
  };

  const activeLabel = TABS.find((t) => t.id === tab)?.label ?? "Mission Control";
  const isReady = readiness?.status === "ready";
  const journalMode = (readiness?.journal_mode ?? "wal").toUpperCase();
  const runCount = readiness?.simulation_runs_count ?? 0;

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-workspace">
        Skip to workspace content
      </a>
      <PlatformJourneyBar
        activeTab={tab}
        onSelectTab={navigateTab}
        onOpenPalette={() => setPaletteOpen(true)}
      />
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <span className="brand-dot" />
            <span>RooflineOS</span>
          </div>
          <nav className="nav-tabs" aria-label="Workspaces">
            {TABS.map((t) => (
              <button
                key={t.id}
                type="button"
                data-tab={t.id}
                aria-current={tab === t.id ? "page" : undefined}
                className={`nav-btn ${tab === t.id ? "active" : ""}`}
                onClick={() => navigateTab(t.id)}
              >
                {t.label}
              </button>
            ))}
          </nav>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span
              data-testid="roofline-readiness-pill"
              className={`pill ${isReady ? "pill-ok" : "pill-muted"}`}
              aria-live="polite"
              title={
                isReady
                  ? `SQLite ${journalMode} · ${runCount} runs · ${readiness?.platform_contract_records_count ?? 0} contract records`
                  : "RooflineOS readiness probe unreachable"
              }
            >
              {isReady ? `DB: ${journalMode} · ready · ${runCount} runs` : "API offline"}
            </span>
            <button type="button" className="theme-btn" onClick={toggleTheme}>
              {theme === "dark" ? "Light Mode" : "Dark Mode"}
            </button>
          </div>
        </div>
      </header>
      <main id="main-workspace" className="main-wrap" tabIndex={-1}>
        <WorkspaceErrorBoundary workspaceName={activeLabel}>
          {tab === "mission" && <MissionControl onNavigate={navigateTab} initialPresetId={launchPresetId} />}
          {tab === "serving" && <ElasticServe />}
          {tab === "quant" && <BitSmith />}
          {tab === "edge" && <TinyForge />}
          {tab === "cluster" && <ClusterCoPilot />}
          {tab === "visual" && <FastGen />}
          {tab === "knowledge" && <KnowledgeGraph onLaunchPreset={handleLaunchPreset} />}
        </WorkspaceErrorBoundary>
      </main>
      <CommandPalette
        open={paletteOpen}
        onClose={() => setPaletteOpen(false)}
        onSelectTab={navigateTab}
        onToggleTheme={toggleTheme}
      />
    </div>
  );
}
