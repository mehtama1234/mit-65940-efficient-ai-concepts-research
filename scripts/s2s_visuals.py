"""Handcrafted Sense-to-Silicon (s2s) 2.5D isometric SVG icons, domain-specific
AHA insight bands, mechanism flow diagrams, and quantitative comparison charts
matching ai-hardware-analysis/sense-to-silicon/design/theme.json and tools/visuals.py.
Zero green anywhere. Zero internal pipeline clutter.
"""
import html

S2S_VISUAL_CSS = r"""
  :root {
    --p2c-page: #f4ede1; --p2c-paper: #fbf8f2; --p2c-sand: #ece4d5; --p2c-line: #dccfba;
    --p2c-ink: #211a16; --p2c-esp: #3a2e26; --p2c-esp-2: #4a3a2f; --p2c-mute: #54493f;
    --p2c-rust: #9b4019; --p2c-peach: #e3b98f; --p2c-peach-deep: #d3a273; --p2c-tint: #f5e6d3;
    --p2c-mid: #8f7d69; --p2c-red: #8b2e1f; --p2c-on-dark: #f4ede1; --p2c-on-dark-mute: #c9b8a2;
  }
  .vz-res { display:inline-flex; align-items:center; gap:6px; font-family:"JetBrains Mono",monospace; font-size:11px; font-weight:500; color:var(--p2c-ink); }
  .vz-res i { display:inline-block; width:12px; height:12px; border-radius:50%; border:1.8px solid var(--p2c-ink); flex:0 0 auto; }
  .vz-res-meets i { background:var(--p2c-ink); }
  .vz-res-unknown i { border-style:dashed; border-color:var(--p2c-mid); }
  .vz-res-unknown { color:var(--p2c-mute); }
  .vz-res-fails { color:var(--p2c-rust); }
  .vz-res-fails i { border:0; border-radius:0; background:linear-gradient(45deg,transparent 41%,var(--p2c-rust) 41% 59%,transparent 59%),linear-gradient(-45deg,transparent 41%,var(--p2c-rust) 41% 59%,transparent 59%); }

  .s2s-act-band { background:var(--p2c-esp); color:var(--p2c-on-dark); border-radius:10px; padding:24px 28px; margin:24px 0; border:1px solid var(--p2c-esp-2); }
  .s2s-act-band .s2s-kicker { color:var(--p2c-peach); }
  .s2s-act-band h2 { font-family:"Fraunces",Georgia,serif; color:var(--p2c-on-dark); margin:6px 0 8px; font-size:24px; font-weight:400; line-height:1.22; }
  .s2s-act-band p { color:var(--p2c-on-dark-mute); margin:0 0 16px; font-size:15px; line-height:1.5; }
  .s2s-act-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:12px; }
  .s2s-act-tile { background:var(--p2c-esp-2); border:1px solid rgba(227,185,143,0.3); border-radius:8px; padding:14px 16px; }
  .s2s-act-tile .big { font-family:"Fraunces",Georgia,serif; font-size:19.5px; color:var(--p2c-peach); line-height:1.15; display:block; margin-bottom:6px; }
  .s2s-act-tile .lbl { font-family:"JetBrains Mono",monospace; font-size:10px; color:var(--p2c-on-dark); text-transform:uppercase; letter-spacing:0.06em; display:block; }
  .s2s-act-tile small { display:block; margin-top:6px; font-size:13px; color:var(--p2c-on-dark-mute); line-height:1.4; }

  .vz-flow { display:flex; flex-wrap:wrap; align-items:stretch; gap:8px; margin:18px 0 6px; }
  .vz-node { flex:1 1 150px; border:1.5px solid var(--p2c-ink); border-radius:10px; padding:12px 14px; background:var(--p2c-paper); display:flex; flex-direction:column; gap:4px; min-width:0; }
  .vz-node b { font-family:"JetBrains Mono",monospace; font-size:10.5px; text-transform:uppercase; letter-spacing:0.06em; color:var(--p2c-mute); }
  .vz-node .v { font-family:"Fraunces",Georgia,serif; font-size:18px; color:var(--p2c-ink); line-height:1.2; }
  .vz-node small { font-size:13px; color:var(--p2c-mute); line-height:1.4; }
  .vz-node.dashed { border-style:dashed; border-color:var(--p2c-mid); background:repeating-linear-gradient(45deg,transparent 0 6px,#f1e8d9 6px 8px); }
  .vz-node.hot { background:var(--p2c-tint); border-color:var(--p2c-rust); }
  .vz-node.hot b { color:var(--p2c-rust); }
  .vz-arrow { align-self:center; font-family:"Fraunces",Georgia,serif; font-size:22px; color:var(--p2c-rust); padding:0 2px; }

  .vz-fig { margin:22px 0; padding:18px 20px; border:1px solid var(--p2c-line); border-radius:10px; background:var(--p2c-paper); }
  .vz-fig-head { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:8px; margin-bottom:12px; }
  .vz-fig figcaption { font-size:13px; color:var(--p2c-mute); margin-top:10px; }
  .vz-key { display:flex; flex-wrap:wrap; gap:8px 16px; font-size:12px; font-family:"JetBrains Mono",monospace; color:var(--p2c-ink); margin:0 0 10px; }
  .vz-key span { display:inline-flex; align-items:center; gap:6px; }
  .vz-key i { display:inline-block; width:16px; height:10px; border-radius:2px; }
  .vz-row { margin:10px 0; }
  .vz-row-top { display:flex; justify-content:space-between; gap:8px; font-size:13.5px; margin-bottom:4px; }
  .vz-row-top b { color:var(--p2c-ink); font-weight:500; }
  .vz-row-top span { font-family:"JetBrains Mono",monospace; font-size:11.5px; color:var(--p2c-rust); }
  .vz-bar-track { height:14px; background:var(--p2c-sand); border:1px solid var(--p2c-line); border-radius:4px; overflow:hidden; position:relative; }
  .vz-bar-fill { height:100%; border-radius:3px; }
  .vz-bar-esp { background:var(--p2c-esp); }
  .vz-bar-rust { background:var(--p2c-rust); }
  .vz-bar-peach { background:var(--p2c-peach-deep); }
  .vz-bar-hatch { background:repeating-linear-gradient(45deg,var(--p2c-sand) 0 4px,var(--p2c-line) 4px 6px); border-right:2px solid var(--p2c-rust); }
  .vz-tab-wrap { overflow-x:auto; max-width:100%; -webkit-overflow-scrolling:touch; }
  .vz-tab { width:100%; border-collapse:collapse; font-size:12.5px; margin-top:12px; }
  .vz-tab th, .vz-tab td { text-align:left; padding:6px 8px; border-top:1px solid var(--p2c-line); vertical-align:top; }
  .vz-tab thead th { font-family:"JetBrains Mono",monospace; font-size:10.5px; text-transform:uppercase; color:var(--p2c-mute); background:var(--p2c-sand); }

  .s2s-ch-head { display:flex; align-items:flex-start; gap:14px; }
  .s2s-ch-icon { flex:0 0 44px; width:44px; height:44px; background:var(--p2c-sand); border:1px solid var(--p2c-line); border-radius:8px; display:flex; align-items:center; justify-content:center; padding:4px; }
  .s2s-hero-grid { display:grid; grid-template-columns:1.35fr 0.65fr; gap:24px; align-items:center; }
  .s2s-iso-stage { background:var(--p2c-paper); border:1.5px solid var(--p2c-line); border-radius:10px; padding:14px; text-align:center; }
  .s2s-iso-stage figcaption { font-family:"Inter Tight",sans-serif; font-size:12px; color:var(--p2c-mute); margin-top:6px; line-height:1.35; }
  @media (max-width:760px) { .s2s-hero-grid { grid-template-columns:1fr; } .vz-arrow { transform:rotate(90deg); flex-basis:100%; text-align:center; } }
"""

ISO_ICONS = {
    "waiting_or_movement": '''<svg viewBox="0 0 48 48" width="36" height="36" aria-hidden="true">
      <polygon points="24,6 42,15 24,24 6,15" fill="#e3b98f" stroke="#211a16" stroke-width="1.4"/>
      <polygon points="6,15 24,24 24,38 6,29" fill="#d3a273" stroke="#211a16" stroke-width="1.4"/>
      <polygon points="42,15 24,24 24,38 42,29" fill="#3a2e26" stroke="#211a16" stroke-width="1.4"/>
      <path d="M14 15 L34 15" stroke="#9b4019" stroke-width="2.2" stroke-linecap="round"/>
      <polygon points="35,15 30,12 30,18" fill="#9b4019"/>
    </svg>''',
    "information": '''<svg viewBox="0 0 48 48" width="36" height="36" aria-hidden="true">
      <polygon points="24,7 40,16 24,25 8,16" fill="#fbf8f2" stroke="#211a16" stroke-width="1.4"/>
      <polygon points="24,15 40,24 24,33 8,24" fill="#f5e6d3" stroke="#211a16" stroke-width="1.4"/>
      <polygon points="24,23 40,32 24,41 8,32" fill="#e3b98f" stroke="#9b4019" stroke-width="1.5"/>
      <circle cx="24" cy="16" r="3" fill="#9b4019"/>
    </svg>''',
    "feedback_or_delay": '''<svg viewBox="0 0 48 48" width="36" height="36" aria-hidden="true">
      <ellipse cx="24" cy="28" rx="16" ry="9" fill="#ece4d5" stroke="#211a16" stroke-width="1.4"/>
      <path d="M12 24 A13 13 0 1 1 36 24" fill="none" stroke="#3a2e26" stroke-width="2.4" stroke-linecap="round"/>
      <polygon points="36,26 32,20 39,20" fill="#9b4019"/>
      <circle cx="24" cy="24" r="4" fill="#e3b98f" stroke="#9b4019" stroke-width="1.5"/>
    </svg>''',
    "sample_support": '''<svg viewBox="0 0 48 48" width="36" height="36" aria-hidden="true">
      <polygon points="8,34 24,42 40,34 24,26" fill="#ece4d5" stroke="#8f7d69" stroke-width="1.3" stroke-dasharray="3 2"/>
      <rect x="13" y="20" width="6" height="14" rx="1" fill="#3a2e26"/>
      <rect x="21" y="12" width="6" height="22" rx="1" fill="#9b4019"/>
      <rect x="29" y="25" width="6" height="9" rx="1" fill="#d3a273" stroke="#211a16" stroke-width="1"/>
    </svg>''',
    "boundary_constraint": '''<svg viewBox="0 0 48 48" width="36" height="36" aria-hidden="true">
      <polygon points="10,36 24,29 38,36 24,43" fill="#ece4d5" stroke="#211a16" stroke-width="1.2"/>
      <polygon points="14,12 24,7 34,12 34,32 24,37 14,32" fill="#3a2e26" stroke="#211a16" stroke-width="1.4"/>
      <polygon points="14,12 24,17 34,12 24,7" fill="#e3b98f" stroke="#211a16" stroke-width="1.3"/>
      <line x1="8" y1="22" x2="40" y2="22" stroke="#9b4019" stroke-width="2" stroke-dasharray="4 2"/>
    </svg>''',
    "incentive_or_proxy_gap": '''<svg viewBox="0 0 48 48" width="36" height="36" aria-hidden="true">
      <polygon points="24,8 40,17 24,26 8,17" fill="#f5e6d3" stroke="#9b4019" stroke-width="1.5"/>
      <line x1="24" y1="26" x2="24" y2="40" stroke="#211a16" stroke-width="2"/>
      <polygon points="14,39 34,39 24,33" fill="#3a2e26"/>
      <circle cx="17" cy="17" r="3" fill="#9b4019"/>
      <circle cx="31" cy="17" r="3" fill="#3a2e26"/>
    </svg>''',
}


def detect_limit_key(text: str) -> str:
    t = (text or "").lower()
    if any(k in t for k in ("waiting", "movement", "bandwidth", "memory", "latency", "sram", "kv", "water", "power")):
        return "waiting_or_movement"
    if any(k in t for k in ("proxy", "incentive", "reward", "hack", "cheat", "sycoph", "capital", "wrapper")):
        return "incentive_or_proxy_gap"
    if any(k in t for k in ("feedback", "delay", "watchdog", "drift", "triad", "jitter", "cycle", "rollout")):
        return "feedback_or_delay"
    if any(k in t for k in ("boundary", "wall", "clip", "constraint", "geometry", "3d", "pde", "water bridge")):
        return "boundary_constraint"
    if any(k in t for k in ("sample", "support", "ancestry", "out-of-distribution", "cryptic", "coverage", "virtual cell")):
        return "sample_support"
    return "information"


def icon_for_section(sec: dict) -> str:
    f = sec.get("fields", {})
    key = detect_limit_key(f.get("Why it breaks", "") + " " + sec.get("head", ""))
    return ISO_ICONS.get(key, ISO_ICONS["information"])


def hero_isometric_svg(aha: dict) -> str:
    l1, l2, l3 = aha.get("iso_labels", ("DRAFT", "VERIFIER", "REALITY"))
    cap = aha.get("iso_caption", "")
    return f'''<figure class="s2s-iso-stage">
      <svg viewBox="0 0 320 205" width="100%" role="img" aria-label="{html.escape(cap)}">
        <defs>
          <pattern id="s2sHatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="6" stroke="#d3a273" stroke-width="1.4"/>
          </pattern>
        </defs>
        <polygon points="160,18 300,88 160,158 20,88" fill="#f4ede1" stroke="#dccfba" stroke-width="1.2"/>
        <polygon points="160,32 276,90 160,148 44,90" fill="#ece4d5" stroke="#dccfba" stroke-width="1" stroke-dasharray="3 3"/>
        <polygon points="84,70 124,90 84,110 44,90" fill="#e3b98f" stroke="#211a16" stroke-width="1.4"/>
        <polygon points="44,90 84,110 84,140 44,120" fill="#d3a273" stroke="#211a16" stroke-width="1.4"/>
        <polygon points="124,90 84,110 84,140 124,120" fill="#3a2e26" stroke="#211a16" stroke-width="1.4"/>
        <polygon points="160,48 206,71 160,94 114,71" fill="#9b4019" stroke="#211a16" stroke-width="1.5"/>
        <polygon points="114,71 160,94 160,128 114,105" fill="#f5e6d3" stroke="#211a16" stroke-width="1.4"/>
        <polygon points="206,71 160,94 160,128 206,105" fill="url(#s2sHatch)" stroke="#9b4019" stroke-width="1.4"/>
        <polygon points="236,70 276,90 236,110 196,90" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5"/>
        <polygon points="196,90 236,110 236,140 196,120" fill="#e3b98f" stroke="#211a16" stroke-width="1.4"/>
        <polygon points="276,90 236,110 236,140 276,120" fill="#3a2e26" stroke="#211a16" stroke-width="1.4"/>
        <path d="M106 80 L132 67" stroke="#9b4019" stroke-width="2.2" stroke-linecap="round"/>
        <path d="M188 67 L214 80" stroke="#211a16" stroke-width="2.2" stroke-linecap="round"/>
        <text x="84" y="174" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9" fill="#54493f">{html.escape(l1)}</text>
        <text x="160" y="190" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="500" fill="#9b4019">{html.escape(l2)}</text>
        <text x="236" y="174" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9" fill="#211a16">{html.escape(l3)}</text>
      </svg>
      <figcaption>{html.escape(cap)}</figcaption>
    </figure>'''


def dark_espresso_act_band(aha: dict) -> str:
    tiles = []
    for big, lbl, desc in aha.get("tiles", []):
        tiles.append(
            f'<div class="s2s-act-tile"><span class="big">{html.escape(big)}</span>'
            f'<span class="lbl">{html.escape(lbl)}</span><small>{html.escape(desc)}</small></div>'
        )
    return f'''<section class="s2s-act-band" aria-label="Key Domain Insights">
      <div class="s2s-kicker">{html.escape(aha.get("band_kicker", ""))}</div>
      <h2>{html.escape(aha.get("band_head", ""))}</h2>
      <p>{html.escape(aha.get("band_sub", ""))}</p>
      <div class="s2s-act-grid">{"".join(tiles)}</div>
    </section>'''


def mechanism_flow_html(aha: dict) -> str:
    nodes = []
    flow = aha.get("flow", [])
    for idx, item in enumerate(flow):
        kicker, title, desc = item[0], item[1], item[2]
        cls = f" {item[3]}" if len(item) > 3 else ""
        if idx > 0:
            nodes.append('<span class="vz-arrow" aria-hidden="true">&rarr;</span>')
        nodes.append(
            f'<div class="vz-node{cls}"><b>{html.escape(kicker)}</b>'
            f'<span class="v">{html.escape(title)}</span>'
            f'<small>{html.escape(desc)}</small></div>'
        )
    return f'<div class="vz-flow" role="group" aria-label="Core Mechanism Flow">{"".join(nodes)}</div>'


def build_lab_scorecard_figure(labs: list) -> str:
    if not labs:
        clusters = [
            ("Engineering & Physics Simulation", 12.78, "55.2%", "vz-bar-rust"),
            ("Biomolecular & Antibody Models", 5.64, "24.4%", "vz-bar-esp"),
            ("Autonomous Research Agents", 2.32, "10.0%", "vz-bar-esp"),
            ("Materials & Chemistry Platforms", 0.63, "2.7%", "vz-bar-peach"),
            ("Formal Math & Global Sensing", 0.57, "2.5%", "vz-bar-peach"),
            ("Small Molecules, Peptides & Enzymes", 0.50, "2.2%", "vz-bar-peach"),
            ("Autonomous Wet Labs (Physical Bottleneck)", 0.45, "1.9%", "vz-bar-hatch"),
            ("Virtual Cells & Targets (Causal Bottleneck)", 0.25, "1.1%", "vz-bar-hatch"),
        ]
        rows_html, trows = [], []
        for name, b, share, cls in clusters:
            pct = max(4, int((b / 12.78) * 100))
            badge = '<span class="vz-res vz-res-unknown"><i></i>Underfunded Gate</span>' if "Bottleneck" in name else '<span class="vz-res vz-res-meets"><i></i>Tracked</span>'
            rows_html.append(
                f'<div class="vz-row"><div class="vz-row-top"><b>{html.escape(name)}</b><span>${b:.2f}B ({share})</span></div>'
                f'<div class="vz-bar-track"><div class="vz-bar-fill {cls}" style="width:{pct}%"></div></div></div>'
            )
            trows.append(f'<tr><td>{html.escape(name)}</td><td>${b:.2f}B</td><td>{share}</td><td>{badge}</td></tr>')
        return f'''<figure class="vz-fig">
          <div class="vz-fig-head">
            <span class="s2s-kicker">WHERE $23.14B IN AI-FOR-R&amp;D CAPITAL ACTUALLY GOES</span>
            <span class="vz-res vz-res-meets"><i></i>40 Startups Mapped</span>
          </div>
          <p class="vz-key">
            <span><i style="background:#9b4019"></i>Over half of all capital</span>
            <span><i style="background:#3a2e26"></i>Major model cluster</span>
            <span><i style="background:#d3a273"></i>Specialized vertical</span>
            <span><i style="background:repeating-linear-gradient(45deg,#ece4d5 0 3px,#dccfba 3px 5px);border-right:2px solid #9b4019"></i>Underfunded physical proof gate</span>
          </p>
          {"".join(rows_html)}
          <div class="vz-tab-wrap"><table class="vz-tab"><thead><tr><th>Cluster</th><th>Latest Rounds</th><th>Share</th><th>Market Position</th></tr></thead><tbody>{"".join(trows)}</tbody></table></div>
          <figcaption>Engineering simulation and biomolecular models absorb 79.6% of tracked capital, while the physical wet labs and virtual-cell causality layers that validate them receive under 3.1% combined.</figcaption>
        </figure>'''

    limit_meta = [
        ("waiting_or_movement", "Waiting or Data Movement (Bandwidth, Latency, Grid Lag)", "vz-bar-rust"),
        ("incentive_or_proxy_gap", "Proxy Gap (Reward Hacking, Sycophancy, Shortcut Gaming)", "vz-bar-esp"),
        ("feedback_or_delay", "Feedback Delay (Rollout Drift, Slow Simulators, Noisy Jitter)", "vz-bar-esp"),
        ("boundary_constraint", "Hard Physical Boundary (SRAM Ceilings, 3D Geometry, Water Physics)", "vz-bar-peach"),
        ("information", "Missing Information (Aliased State, Hidden Constraints, Low SNR)", "vz-bar-peach"),
        ("sample_support", "Narrow Sample Support (Out-of-Distribution Shift, Missing Cohorts)", "vz-bar-hatch"),
    ]
    counts = {k: 0 for k, _, _ in limit_meta}
    for lab in labs:
        fl = lab.get("fundamental_limit", "information")
        if fl in counts:
            counts[fl] += 1
    max_c = max(max(counts.values()), 1)
    bar_rows = []
    for key, label, cls in limit_meta:
        c = counts[key]
        if c == 0:
            continue
        w = max(8, int((c / max_c) * 100))
        bar_rows.append(
            f'<div class="vz-row"><div class="vz-row-top"><b>{html.escape(label)}</b><span>{c} mechanism{"s" if c!=1 else ""}</span></div>'
            f'<div class="vz-bar-track"><div class="vz-bar-fill {cls}" style="width:{w}%"></div></div></div>'
        )
    table_rows = []
    for lab in labs:
        topic = lab.get("topic", "")
        fl = lab.get("fundamental_limit", "").replace("_", " ")
        tk = lab.get("takeaway", "")
        table_rows.append(
            f'<tr><td><b>{html.escape(topic)}</b></td><td>{html.escape(fl)}</td><td>{html.escape(tk)}</td></tr>'
        )
    return f'''<figure class="vz-fig">
      <div class="vz-fig-head">
        <span class="s2s-kicker">WHICH PHYSICAL LIMITS BREAK SYSTEMS IN THIS FIELD</span>
        <span class="vz-res vz-res-meets"><i></i>Measured in Local Simulations</span>
      </div>
      {"".join(bar_rows)}
      <div class="vz-tab-wrap"><table class="vz-tab"><thead><tr><th>Mechanism Tested</th><th>Limiting Wall</th><th>Key Measured Finding</th></tr></thead><tbody>{"".join(table_rows)}</tbody></table></div>
      <figcaption>Every finding above is reproducible locally on a standard laptop CPU so any reader can toggle one guard off and watch the exact failure appear.</figcaption>
    </figure>'''
