import { useEffect, useState } from "react";
import { api } from "../api/client";
import { ProvenanceBar } from "../components/ProvenanceBar";
import { SramWaterfall } from "../components/SramWaterfall";
import type { EdgeSynthResponse } from "../types/contracts";

export function TinyForge() {
  const [sramKb, setSramKb] = useState(256);
  const [devices, setDevices] = useState(20);
  const [patchOn, setPatchOn] = useState(false);
  const [tinyEngineOn, setTinyEngineOn] = useState(true);
  const [data, setData] = useState<EdgeSynthResponse | null>(null);

  useEffect(() => {
    void api
      .synthesizeEdge({
        sram_budget_kb: sramKb,
        num_target_devices: devices,
        enable_patch_inference: patchOn,
        enable_tinyengine_inplace: tinyEngineOn,
      })
      .then(setData);
  }, [sramKb, devices, patchOn, tinyEngineOn]);

  return (
    <div>
      <ProvenanceBar
        equation="Peak_SRAM = max_l (Size(in_l) + Size(out_l)) <= 256 KB  |  MCUNetV2 4×4 Patch cuts peak ~12.2×"
        paperRef="Once-for-All (ICLR 20) · MCUNet & MCUNetV2 (NeurIPS 20/21) · TinyEngine (MIT 6.5940 Lec 10-11)"
        killCriterion="Peak live activation SRAM MUST sit <= target MCU SRAM ceiling"
      />
      <div className="controls">
        <label className="ctrl">
          <span>MCU SRAM Cap: {sramKb} KB</span>
          <input type="range" min={128} max={512} step={32} value={sramKb} onChange={(e) => setSramKb(Number(e.target.value))} />
        </label>
        <label className="ctrl">
          <span>Target Fleet Devices: {devices}</span>
          <input type="range" min={1} max={50} value={devices} onChange={(e) => setDevices(Number(e.target.value))} />
        </label>
        <button
          type="button"
          id="toggle-mcunet-patch"
          className={patchOn ? "btn-primary" : "btn-secondary"}
          onClick={() => setPatchOn((v) => !v)}
        >
          MCUNetV2 Patch Inference: {patchOn ? "ON (4×4)" : "OFF (Full Frame)"}
        </button>
        <button
          type="button"
          className={tinyEngineOn ? "btn-primary" : "btn-secondary"}
          onClick={() => setTinyEngineOn((v) => !v)}
        >
          TinyEngine In-Place: {tinyEngineOn ? "ON" : "OFF"}
        </button>
      </div>

      {data && (
        <>
          <div className="grid-4">
            <div className="card">
              <div className="muted">Peak Activation SRAM</div>
              <div className="kpi-val" id="edge-peak-sram" style={{ color: data.fits_sram ? "var(--ok)" : "var(--danger)" }}>
                {data.optimized_peak_sram_kb} KB
              </div>
              <span className={`pill ${data.fits_sram ? "pill-ok" : "pill-danger"}`}>
                {data.fits_sram ? "FITS_SRAM" : "OVERFLOW_CRASH"}
              </span>
            </div>
            <div className="card">
              <div className="muted">Peak SRAM Reduction</div>
              <div className="kpi-val">{data.peak_sram_reduction_x}×</div>
              <div className="muted">Full frame: {data.full_frame_peak_sram_kb} KB</div>
            </div>
            <div className="card">
              <div className="muted">OFA Supernet Savings</div>
              <div className="kpi-val" style={{ color: "var(--ok)" }}>{data.ofa_training_savings_x}×</div>
              <div className="muted">Amortized across {devices} devices</div>
            </div>
            <div className="card">
              <div className="muted">Estimated MCU Latency</div>
              <div className="kpi-val">{data.estimated_latency_ms} ms</div>
              <div className="muted">{data.tinyengine_codegen}</div>
            </div>
          </div>
          <div className="card">
            <h2>Layer-by-Layer Peak Activation SRAM Waterfall</h2>
            <SramWaterfall stages={data.waterfall} budgetKb={data.sram_budget_kb} />
          </div>
        </>
      )}
    </div>
  );
}
