interface Props {
  requests: { id: number; used_tokens: number; contig_reserved: number; paged_reserved: number }[];
  contigWastePct: number;
  pagedWastePct: number;
}

export function KvBlockHeatmap({ requests, contigWastePct, pagedWastePct }: Props) {
  return (
    <div>
      <div className="muted" style={{ marginBottom: "0.5rem" }}>
        Contiguous Waste: <strong style={{ color: "var(--danger)" }}>{contigWastePct}%</strong> · PagedAttention Waste:{" "}
        <strong style={{ color: "var(--ok)" }}>{pagedWastePct}%</strong>
      </div>
      <div style={{ display: "grid", gap: "4px" }}>
        {requests.slice(0, 12).map((r) => {
          const usedPct = Math.min(100, (100 * r.used_tokens) / r.contig_reserved);
          const pagedPct = Math.min(100, (100 * r.paged_reserved) / r.contig_reserved);
          return (
            <div key={r.id} style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.75rem" }}>
              <span style={{ width: "42px", color: "var(--muted)" }}>Req {r.id}</span>
              <div style={{ flex: 1, height: "12px", background: "var(--danger-soft)", borderRadius: "4px", position: "relative", overflow: "hidden" }}>
                <div style={{ width: `${pagedPct}%`, height: "100%", background: "var(--ok-soft)", position: "absolute" }} />
                <div style={{ width: `${usedPct}%`, height: "100%", background: "var(--ok)", position: "absolute" }} />
              </div>
              <span style={{ width: "60px", textAlign: "right", color: "var(--muted)" }}>{r.used_tokens}t</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
