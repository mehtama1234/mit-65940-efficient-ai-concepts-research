import { useEffect, useState } from "react";
import { api } from "../api/client";

export const ATLAS_ORIGIN = (
  (import.meta as unknown as { env?: Record<string, string | undefined> }).env?.VITE_ATLAS_ORIGIN ||
  "http://127.0.0.1:3000"
).replace(/\/+$/, "");

interface JourneyStage {
  step: number;
  label: string;
  target: "atlas" | "roofline";
  href?: string;
  tab?: string;
}

const JOURNEY_STAGES: JourneyStage[] = [
  { step: 1, label: "Question", target: "atlas", href: `${ATLAS_ORIGIN}/overview` },
  { step: 2, label: "Evidence", target: "atlas", href: `${ATLAS_ORIGIN}/evidence` },
  { step: 3, label: "Plan & Compile", target: "roofline", tab: "mission" },
  { step: 4, label: "Execute & Rollout", target: "roofline", tab: "serving" },
  { step: 5, label: "Blind Review", target: "atlas", href: `${ATLAS_ORIGIN}/blind` },
  { step: 6, label: "Audit Ledger", target: "roofline", tab: "mission" },
];

function activeStageForTab(tab: string): number {
  if (tab === "knowledge") return 2;
  if (tab === "mission") return 3;
  return 4;
}

export function PlatformJourneyBar({
  activeTab,
  onSelectTab,
  onOpenPalette,
}: {
  activeTab: string;
  onSelectTab: (tab: string) => void;
  onOpenPalette: () => void;
}) {
  const [apiState, setApiState] = useState<"checking" | "online" | "offline">("checking");
  const currentStep = activeStageForTab(activeTab);

  useEffect(() => {
    let active = true;
    const probe = async () => {
      try {
        await api.health();
        if (active) setApiState("online");
      } catch {
        if (active) setApiState("offline");
      }
    };
    void probe();
    const id = window.setInterval(() => void probe(), 30_000);
    return () => {
      active = false;
      window.clearInterval(id);
    };
  }, []);

  return (
    <div className="journey-bar" data-testid="platform-journey-bar" role="region" aria-label="Platform workflow and status">
      <div className="journey-bar-inner">
        <div className="journey-rail" aria-label="Research-to-execution stages">
          {JOURNEY_STAGES.map((stage) => {
            const isCurrent = stage.step === currentStep;
            if (stage.target === "atlas" && stage.href) {
              return (
                <a
                  key={stage.step}
                  href={stage.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className={`journey-step ${isCurrent ? "active" : ""}`}
                >
                  <span className="journey-num">{stage.step}</span>
                  <span>{stage.label}</span>
                </a>
              );
            }
            return (
              <button
                key={stage.step}
                type="button"
                className={`journey-step ${isCurrent ? "active" : ""}`}
                aria-current={isCurrent ? "step" : undefined}
                onClick={() => {
                  if (stage.tab) onSelectTab(stage.tab);
                  if (stage.step === 6) {
                    window.setTimeout(() => {
                      document.querySelector('[data-testid="audit-ledger-card"]')?.scrollIntoView({ behavior: "smooth" });
                    }, 80);
                  }
                }}
              >
                <span className="journey-num">{stage.step}</span>
                <span>{stage.label}</span>
              </button>
            );
          })}
        </div>

        <div className="journey-status-group">
          <span
            className={`pill ${apiState === "online" ? "pill-ok" : apiState === "offline" ? "pill-danger" : "pill-muted"}`}
            role="status"
            aria-live="polite"
            data-testid="roofline-api-status"
          >
            {apiState === "online" ? "API Online" : apiState === "offline" ? "API Offline" : "Checking API…"}
          </span>
          <span className="pill pill-muted" title="Draft and rehearsal evidence cannot be promoted until human Meaning Review passes.">
            claims_allowed: false
          </span>
          <a
            href={`${ATLAS_ORIGIN}/overview`}
            target="_blank"
            rel="noopener noreferrer"
            className="journey-switch-link"
            data-testid="link-signal-desk-studio"
          >
            Signal-Desk Studio ↗
          </a>
          <button
            type="button"
            className="palette-trigger"
            data-testid="btn-open-command-palette"
            onClick={onOpenPalette}
            aria-label="Open command palette"
          >
            <span>Jump</span>
            <kbd>⌘K</kbd>
          </button>
        </div>
      </div>
    </div>
  );
}
