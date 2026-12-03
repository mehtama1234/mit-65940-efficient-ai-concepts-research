import type { RooflineResponse } from "../types/contracts";

export function RooflineChart({ data, measured }: {
  data: RooflineResponse;
  measured?: { b_eff_tb_s: number; i_ridge_flops_per_byte: number } | null;
}) {
  const w = 640;
  const h = 260;
  const pad = { l: 58, r: 24, t: 20, b: 38 };
  const logMinX = Math.log10(0.5);
  const logMaxX = Math.log10(1500);
  const logMinY = Math.log10(1);
  const logMaxY = Math.log10(Math.max(data.peak_tflops * 1.5, 100));

  const xPos = (ai: number) =>
    pad.l + ((Math.log10(Math.max(ai, 0.5)) - logMinX) / (logMaxX - logMinX)) * (w - pad.l - pad.r);
  const yPos = (tf: number) =>
    h - pad.b - ((Math.log10(Math.max(tf, 1)) - logMinY) / (logMaxY - logMinY)) * (h - pad.t - pad.b);

  const ridgeX = xPos(data.ridge_point_flops_per_byte);
  const peakY = yPos(data.peak_tflops);
  const startY = yPos(0.5 * data.hbm_bw_tb_s);
  const measuredRidgeX = measured ? xPos(measured.i_ridge_flops_per_byte) : null;
  const measuredPeakY = measured ? yPos(data.peak_tflops) : null;
  const measuredStartY = measured ? yPos(0.5 * measured.b_eff_tb_s) : null;

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="svg-box" role="img" aria-label="Roofline Curve">
      <line x1={pad.l} y1={h - pad.b} x2={w - pad.r} y2={h - pad.b} stroke="currentColor" strokeOpacity={0.3} />
      <line x1={pad.l} y1={pad.t} x2={pad.l} y2={h - pad.b} stroke="currentColor" strokeOpacity={0.3} />
      {/* Ridge guide */}
      <line x1={ridgeX} y1={peakY} x2={ridgeX} y2={h - pad.b} stroke="var(--accent)" strokeDasharray="4 4" strokeOpacity={0.7} />
      {/* Roofline ceiling */}
      <polyline
        fill="none"
        stroke="var(--accent)"
        strokeWidth={3}
        points={`${xPos(0.5)},${startY} ${ridgeX},${peakY} ${w - pad.r},${peakY}`}
      />
      {measured && measuredRidgeX !== null && measuredPeakY !== null && measuredStartY !== null && <>
        <line x1={measuredRidgeX} y1={measuredPeakY} x2={measuredRidgeX} y2={h - pad.b} stroke="var(--warn)" strokeDasharray="2 4" strokeOpacity={0.8} />
        <polyline fill="none" stroke="var(--warn)" strokeWidth={3} strokeDasharray="7 4"
          points={`${xPos(0.5)},${measuredStartY} ${measuredRidgeX},${measuredPeakY} ${w - pad.r},${measuredPeakY}`} />
        <text x={Math.min(measuredRidgeX + 4, w - 150)} y={pad.t + 28} fontSize={10} fill="var(--warn)">
          Measured ridge: {measured.i_ridge_flops_per_byte.toFixed(1)} FLOPs/B
        </text>
      </>}
      {/* Workload points */}
      {data.points.map((pt) => {
        const cx = xPos(pt.arithmetic_intensity);
        const cy = yPos(pt.achieved_tflops);
        const color = pt.regime === "memory_bound" ? "var(--warn)" : "var(--ok)";
        return (
          <g key={pt.batch_tokens}>
            <circle cx={cx} cy={cy} r={5} fill={color} />
            {(pt.batch_tokens === 1 || pt.batch_tokens === 64 || pt.batch_tokens === 512) && (
              <text x={cx + 7} y={cy - 6} fontSize={10} fill="currentColor">
                B={pt.batch_tokens} ({pt.utilization_pct}%)
              </text>
            )}
          </g>
        );
      })}
      <text x={ridgeX + 4} y={pad.t + 12} fontSize={10} fill="var(--accent)">
        Ridge: {data.ridge_point_flops_per_byte} FLOPs/B
      </text>
      <text x={w / 2} y={h - 8} textAnchor="middle" fontSize={11} fill="var(--muted)">
        Arithmetic Intensity (FLOPs / Byte, log scale)
      </text>
      <text x={14} y={h / 2} transform={`rotate(-90 14 ${h / 2})`} textAnchor="middle" fontSize={11} fill="var(--muted)">
        Achieved TFLOP/s
      </text>
    </svg>
  );
}
