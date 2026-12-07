import { useEffect, useMemo, useRef, useState } from "react";
import { ATLAS_ORIGIN } from "./PlatformJourneyBar";

export interface CommandItem {
  id: string;
  group: string;
  label: string;
  hint: string;
  action: () => void;
}

export function CommandPalette({
  open,
  onClose,
  onSelectTab,
  onToggleTheme,
}: {
  open: boolean;
  onClose: () => void;
  onSelectTab: (tab: string) => void;
  onToggleTheme: () => void;
}) {
  const [query, setQuery] = useState("");
  const [cursor, setCursor] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const items = useMemo<CommandItem[]>(
    () => [
      { id: "tab-mission", group: "RooflineOS Workspaces", label: "Mission Control", hint: "Compile contract, preflight gate & audit ledger", action: () => onSelectTab("mission") },
      { id: "tab-serving", group: "RooflineOS Workspaces", label: "ElasticServe", hint: "Roofline model, KV cache, router fleet & governed rollout", action: () => onSelectTab("serving") },
      { id: "tab-quant", group: "RooflineOS Workspaces", label: "BitSmith", hint: "AWQ/SmoothQuant/SVDQuant tensor profiling", action: () => onSelectTab("quant") },
      { id: "tab-edge", group: "RooflineOS Workspaces", label: "TinyForge", hint: "SRAM/Flash patch scheduling for edge MCUs", action: () => onSelectTab("edge") },
      { id: "tab-cluster", group: "RooflineOS Workspaces", label: "ClusterCoPilot", hint: "3D parallelism, ZeRO & QLoRA planner", action: () => onSelectTab("cluster") },
      { id: "tab-visual", group: "RooflineOS Workspaces", label: "FastGen", hint: "Sparse diffusion & video token budgets", action: () => onSelectTab("visual") },
      { id: "tab-knowledge", group: "RooflineOS Workspaces", label: "Knowledge Graph", hint: "Papers, MML packets & frontier signals", action: () => onSelectTab("knowledge") },
      {
        id: "scroll-preflight",
        group: "Governance & Audit",
        label: "Open Production Preflight Gate",
        hint: "Inspect hardware, auth & governance blockers",
        action: () => {
          onSelectTab("mission");
          window.setTimeout(() => {
            document.querySelector('[data-testid="preflight-gate-panel"]')?.scrollIntoView({ behavior: "smooth" });
          }, 80);
        },
      },
      {
        id: "scroll-ledger",
        group: "Governance & Audit",
        label: "Jump to Audit Ledger & Drift Feedback",
        hint: "Inspect runs, diff metrics, propose Atlas feedback",
        action: () => {
          onSelectTab("mission");
          window.setTimeout(() => {
            document.querySelector('[data-testid="audit-ledger-card"]')?.scrollIntoView({ behavior: "smooth" });
          }, 80);
        },
      },
      {
        id: "atlas-overview",
        group: "Signal-Desk Studio (Atlas)",
        label: "Atlas Overview & Decision Desk",
        hint: "Research intake, hypotheses & governance",
        action: () => window.open(`${ATLAS_ORIGIN}/overview`, "_blank", "noopener,noreferrer"),
      },
      {
        id: "atlas-agents",
        group: "Signal-Desk Studio (Atlas)",
        label: "Atlas AgentOS",
        hint: "Plan runs & deep-link MissionSpec to RooflineOS",
        action: () => window.open(`${ATLAS_ORIGIN}/agents`, "_blank", "noopener,noreferrer"),
      },
      {
        id: "atlas-blind",
        group: "Signal-Desk Studio (Atlas)",
        label: "Atlas Blinded Review",
        hint: "Independent human Meaning Review & drift adjudication",
        action: () => window.open(`${ATLAS_ORIGIN}/blind`, "_blank", "noopener,noreferrer"),
      },
      {
        id: "toggle-theme",
        group: "Preferences",
        label: "Toggle Dark / Light Theme",
        hint: "Switch visual theme",
        action: onToggleTheme,
      },
    ],
    [onSelectTab, onToggleTheme],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (item) =>
        item.label.toLowerCase().includes(q) ||
        item.hint.toLowerCase().includes(q) ||
        item.group.toLowerCase().includes(q),
    );
  }, [items, query]);

  useEffect(() => {
    if (open) {
      setQuery("");
      setCursor(0);
      window.setTimeout(() => inputRef.current?.focus(), 10);
    }
  }, [open]);

  useEffect(() => {
    if (cursor >= filtered.length) setCursor(0);
  }, [filtered.length, cursor]);

  if (!open) return null;

  const execute = (item: CommandItem | undefined) => {
    if (!item) return;
    item.action();
    onClose();
  };

  return (
    <div
      className="palette-backdrop"
      data-testid="command-palette"
      role="dialog"
      aria-modal="true"
      aria-label="Command palette"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="palette-modal">
        <div className="palette-header">
          <input
            ref={inputRef}
            type="search"
            className="palette-input"
            data-testid="command-palette-input"
            placeholder="Jump to workspace, governance gate, or Signal-Desk Studio…"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setCursor(0);
            }}
            onKeyDown={(e) => {
              if (e.key === "Escape") {
                e.preventDefault();
                onClose();
              } else if (e.key === "ArrowDown") {
                e.preventDefault();
                setCursor((c) => (filtered.length ? (c + 1) % filtered.length : 0));
              } else if (e.key === "ArrowUp") {
                e.preventDefault();
                setCursor((c) => (filtered.length ? (c - 1 + filtered.length) % filtered.length : 0));
              } else if (e.key === "Enter") {
                e.preventDefault();
                execute(filtered[cursor]);
              }
            }}
          />
          <button type="button" className="btn-secondary" onClick={onClose} aria-label="Close command palette">
            Esc
          </button>
        </div>
        <div className="palette-list" role="listbox" aria-label="Available commands">
          {filtered.length === 0 ? (
            <div className="palette-empty muted">No matching commands.</div>
          ) : (
            filtered.map((item, idx) => (
              <button
                key={item.id}
                type="button"
                role="option"
                aria-selected={idx === cursor}
                data-testid={`palette-item-${item.id}`}
                className={`palette-item ${idx === cursor ? "selected" : ""}`}
                onMouseEnter={() => setCursor(idx)}
                onClick={() => execute(item)}
              >
                <div>
                  <div className="palette-item-label">{item.label}</div>
                  <div className="palette-item-hint">{item.hint}</div>
                </div>
                <span className="pill pill-muted">{item.group}</span>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
