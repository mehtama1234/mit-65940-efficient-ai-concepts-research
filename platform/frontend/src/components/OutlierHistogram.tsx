export function OutlierHistogram({ before, after }: { before: number[]; after: number[] }) {
  const maxVal = Math.max(1, ...before, ...after);
  const w = 560;
  const h = 150;
  const barW = w / Math.max(before.length, 1);
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="svg-box" role="img" aria-label="Outlier Channel Histogram">
      {before.map((v, i) => {
        const bh = (v / maxVal) * (h - 24);
        const ah = ((after[i] || 0) / maxVal) * (h - 24);
        return (
          <g key={i}>
            <rect x={i * barW} y={h - 16 - bh} width={Math.max(2, barW - 2)} height={bh} fill="var(--danger)" fillOpacity={0.45} />
            <rect x={i * barW} y={h - 16 - ah} width={Math.max(2, barW - 2)} height={ah} fill="var(--ok)" fillOpacity={0.9} />
          </g>
        );
      })}
      <text x={4} y={h - 3} fontSize={10} fill="var(--muted)">
        Red = Raw Outlier Activations · Green = After SmoothQuant Per-Channel Migration
      </text>
    </svg>
  );
}
