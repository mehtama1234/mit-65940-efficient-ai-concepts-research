import { useEffect, useState } from "react";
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

export function App() {
  const [tab, setTab] = useState<string>("mission");
  const [launchPresetId, setLaunchPresetId] = useState<string | null>(null);
  const [theme, setTheme] = useState<"dark" | "light">(() => {
    try {
      return (localStorage.getItem("rooflineos-theme") as "dark" | "light") || "dark";
    } catch {
      return "dark";
    }
  });

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme === "dark" ? "research-dark" : "research-light");
    try {
      localStorage.setItem("rooflineos-theme", theme);
    } catch {
      // ignore
    }
  }, [theme]);

  const handleLaunchPreset = (presetId: string) => {
    setLaunchPresetId(presetId);
    setTab("mission");
  };

  return (
    <div className="app-shell">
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
                className={`nav-btn ${tab === t.id ? "active" : ""}`}
                onClick={() => setTab(t.id)}
              >
                {t.label}
              </button>
            ))}
          </nav>
          <button
            type="button"
            className="theme-btn"
            onClick={() => setTheme((prev) => (prev === "dark" ? "light" : "dark"))}
          >
            {theme === "dark" ? "Light Mode" : "Dark Mode"}
          </button>
        </div>
      </header>
      <main className="main-wrap">
        {tab === "mission" && <MissionControl onNavigate={setTab} initialPresetId={launchPresetId} />}
        {tab === "serving" && <ElasticServe />}
        {tab === "quant" && <BitSmith />}
        {tab === "edge" && <TinyForge />}
        {tab === "cluster" && <ClusterCoPilot />}
        {tab === "visual" && <FastGen />}
        {tab === "knowledge" && <KnowledgeGraph onLaunchPreset={handleLaunchPreset} />}
      </main>
    </div>
  );
}
