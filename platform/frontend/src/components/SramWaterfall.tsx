interface Stage {
  stage: string;
  full_frame_kb: number;
  optimized_kb: number;
  exceeds_sram: boolean;
}

export function SramWaterfall({ stages, budgetKb }: { stages: Stage[]; budgetKb: number }) {
  const maxVal = Math.max(budgetKb * 1.25, ...stages.map((s) => Math.max(s.full_frame_kb, s.optimized_kb)));
  const budgetPct = Math.min(100, (100 * budgetKb) / maxVal);
  return (
    <div style={{ position: "relative", paddingTop: "1.4rem" }}>
      <div
        style={{
          position: "absolute",
          top: 0,
          bottom: 0,
          left: `${budgetPct}%`,
          borderLeft: "2px dashed var(--danger)",
          pointerEvents: "none",
        }}
      >
        <span style={{ fontSize: "0.72rem", fontWeight: 700, color: "var(--danger)", marginLeft: "4px", whiteSpace: "nowrap" }}>
          SRAM Cap ({budgetKb} KB)
        </span>
      </div>
      <div style={{ display: "grid", gap: "0.65rem" }}>
        {stages.map((s) => {
          const optPct = Math.min(100, (100 * s.optimized_kb) / maxVal);
          return (
            <div key={s.stage}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.8rem" }}>
                <span>{s.stage}</span>
                <strong>{s.optimized_kb} KB</strong>
              </div>
              <div style={{ height: "14px", background: "var(--surface-2)", borderRadius: "5px", overflow: "hidden", marginTop: "3px" }}>
                <div
                  style={{
                    width: `${optPct}%`,
                    height: "100%",
                    background: s.exceeds_sram ? "var(--danger)" : "var(--ok)",
                    transition: "width 200ms ease",
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
