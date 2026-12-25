#!/usr/bin/env python3
"""Compile RooflineOS whitepaper and keynote Markdown into Sense-to-Silicon House-Kit HTML.

Stdlib-only compiler that:
  1. Copies self-hosted Source Serif 4 variable WOFF2 fonts into site/fonts/.
  2. Compiles docs/ROOFLINEOS_CONFERENCE_WHITEPAPER.md -> site/rooflineos-whitepaper.html.
  3. Compiles docs/ROOFLINEOS_KEYNOTE_DECK.md -> site/rooflineos-keynote.html.
  4. Embeds 3 handcrafted 2.5D isometric hardware SVG plates using exact 3-tone paper
     faces (#fbf8f2, #ebe3d6, #ddd3c4) and strictly ONE #9b4019 Rust focus block per plate.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = REPO_ROOT / "docs"
SITE_DIR = REPO_ROOT / "site"
SITE_FONTS_DIR = SITE_DIR / "fonts"

WHITEPAPER_MD = DOCS_DIR / "ROOFLINEOS_CONFERENCE_WHITEPAPER.md"
KEYNOTE_MD = DOCS_DIR / "ROOFLINEOS_KEYNOTE_DECK.md"
WHITEPAPER_HTML = SITE_DIR / "rooflineos-whitepaper.html"
KEYNOTE_HTML = SITE_DIR / "rooflineos-keynote.html"

ATLAS_FONTS_DIR = Path("/home/antigravity/mehtama1234/frontier-signal-atlas/site/house-kit/fonts")
FONT_FILES = (
    "source-serif-4-latin-wght-normal.woff2",
    "source-serif-4-latin-wght-italic.woff2",
    "LICENSE-SourceSerif4.txt",
)


def copy_house_fonts() -> list[str]:
    """Copy self-hosted Source Serif 4 WOFF2 fonts into site/fonts/."""
    SITE_FONTS_DIR.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    for fname in FONT_FILES:
        src = ATLAS_FONTS_DIR / fname
        dst = SITE_FONTS_DIR / fname
        if src.is_file():
            shutil.copy2(src, dst)
            copied.append(str(dst))
        elif dst.is_file():
            copied.append(str(dst))
        else:
            raise FileNotFoundError(f"Missing house-kit font asset: {src}")
    return copied


def _iso_box(
    cx: float,
    cy: float,
    w: float,
    d: float,
    h: float,
    *,
    focus: bool = False,
    label: str = "",
    sublabel: str = "",
) -> str:
    """Render a crisp 2.5D isometric prism with 3-tone paper faces or ONE Rust focus."""
    # Isometric projection vectors: dx = 0.866, dy = 0.5
    ax, ay = w * 0.866, w * 0.5
    bx, by = d * 0.866, d * 0.5

    # Top face vertices (top, right, bottom, left)
    t_top = (cx, cy - h)
    t_right = (cx + ax, cy + ay - h)
    t_bot = (cx + ax - bx, cy + ay + by - h)
    t_left = (cx - bx, cy + by - h)

    # Bottom vertices needed for left and right faces
    b_right = (cx + ax, cy + ay)
    b_bot = (cx + ax - bx, cy + ay + by)
    b_left = (cx - bx, cy + by)

    def pts(coords: list[tuple[float, float]]) -> str:
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)

    if focus:
        top_fill = "#b34e22"
        left_fill = "#9b4019"
        right_fill = "#7d3213"
        stroke = "#2a1f19"
        text_color = "#f4ede1"
    else:
        top_fill = "#fbf8f2"
        left_fill = "#ebe3d6"
        right_fill = "#ddd3c4"
        stroke = "#211a16"
        text_color = "#211a16"

    out = [
        f'<polygon points="{pts([t_top, t_right, t_bot, t_left])}" fill="{top_fill}" stroke="{stroke}" stroke-width="1.35" stroke-linejoin="round"/>',
        f'<polygon points="{pts([t_left, t_bot, b_bot, b_left])}" fill="{left_fill}" stroke="{stroke}" stroke-width="1.35" stroke-linejoin="round"/>',
        f'<polygon points="{pts([t_bot, t_right, b_right, b_bot])}" fill="{right_fill}" stroke="{stroke}" stroke-width="1.35" stroke-linejoin="round"/>',
    ]

    if label:
        lx = (t_top[0] + t_bot[0]) / 2.0
        ly = (t_top[1] + t_bot[1]) / 2.0
        out.append(
            f'<text x="{lx:.1f}" y="{ly + 4:.1f}" text-anchor="middle" '
            f'font-family="JetBrains Mono,ui-monospace,monospace" font-size="11" '
            f'font-weight="600" fill="{text_color}">{html.escape(label)}</text>'
        )
    if sublabel:
        sx = (t_top[0] + t_bot[0]) / 2.0
        sy = b_bot[1] + 18
        out.append(
            f'<text x="{sx:.1f}" y="{sy:.1f}" text-anchor="middle" '
            f'font-family="Inter,system-ui,sans-serif" font-size="11.5" '
            f'fill="#54493f">{html.escape(sublabel)}</text>'
        )
    return "\n    ".join(out)


def svg_plate_memory_wall() -> str:
    """Plate 1: Memory Wall vs. Fast Chip Memory (ONE Rust focus: narrow wire bridge)."""
    hbm_slab = _iso_box(165, 195, 115, 78, 56, label="HBM STORAGE", sublabel="80 GB · 16-bit weights")
    wire_bridge = _iso_box(390, 188, 92, 34, 18, focus=True, label="MEMORY WIRES", sublabel="3.35 TB/s bottleneck")
    calc_slab = _iso_box(615, 195, 110, 74, 68, label="TENSOR MATH", sublabel="989 TFLOP/s · 99.66% idle")
    sram_pad = _iso_box(592, 122, 46, 32, 16, label="SRAM")

    return f"""<figure class="plate">
  <figcaption class="plate-head">
    <span class="kicker">PLATE 01 · MEMORY WALL VS. FAST CHIP MEMORY</span>
    <span class="plate-note">Rust focus marks the single rate-limiting wire bridge (`h100_sxm_80gb`, B=1)</span>
  </figcaption>
  <svg viewBox="0 0 820 275" role="img" aria-label="Isometric diagram of HBM storage, narrow memory wires in rust focus, and fast tensor calculator with SRAM scratchpad">
    <rect x="0" y="0" width="820" height="275" fill="#fbf8f2"/>
    <line x1="28" y1="242" x2="792" y2="242" stroke="#dccfba" stroke-width="1"/>
    <g stroke="#211a16" stroke-width="1.5" fill="none">
      <line x1="255" y1="166" x2="328" y2="166" stroke-dasharray="4 3"/>
      <polygon points="328,162 336,166 328,170" fill="#211a16"/>
      <line x1="472" y1="166" x2="532" y2="166" stroke-dasharray="4 3"/>
      <polygon points="532,162 540,166 532,170" fill="#211a16"/>
    </g>
    {hbm_slab}
    {wire_bridge}
    {calc_slab}
    {sram_pad}
    <text x="395" y="42" text-anchor="middle" font-family="Source Serif 4,Georgia,serif" font-size="15.5" fill="#211a16">Ridge balance = 295.22 ops/byte · Single-word decode uses 0.34% of peak math</text>
    <text x="410" y="261" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="10.5" fill="#54493f">DETERMINISTIC CATALOG SPEC · PLATFORM/BACKEND/APP/CONFIG.PY · CLAIMS_ALLOWED: FALSE</text>
  </svg>
</figure>"""


def svg_plate_quantization_outliers() -> str:
    """Plate 2: 4-Bit Packing vs. Outlier Spikes (ONE Rust focus: isolated 16-bit outlier column)."""
    fp16_stack = _iso_box(155, 200, 96, 68, 72, label="16-BIT WEIGHTS", sublabel="2 bytes / number")
    w4_packed = _iso_box(420, 204, 96, 68, 22, label="4-BIT PACKED", sublabel="4x fewer wire bytes")
    outlier_col = _iso_box(630, 204, 42, 42, 92, focus=True, label="FP16", sublabel="Rare 50x spike isolated")

    return f"""<figure class="plate">
  <figcaption class="plate-head">
    <span class="kicker">PLATE 02 · 4-BIT PACKING VS. OUTLIER SPIKES</span>
    <span class="plate-note">Rust focus marks the isolated 16-bit spike branch protecting normal 4-bit spacing</span>
  </figcaption>
  <svg viewBox="0 0 820 275" role="img" aria-label="Isometric diagram comparing 16-bit weight storage against compact 4-bit packed blocks and one tall rust-colored 16-bit outlier spike column">
    <rect x="0" y="0" width="820" height="275" fill="#fbf8f2"/>
    <line x1="28" y1="242" x2="792" y2="242" stroke="#dccfba" stroke-width="1"/>
    <g stroke="#211a16" stroke-width="1.5" fill="none">
      <line x1="246" y1="168" x2="340" y2="168"/>
      <polygon points="340,164 348,168 340,172" fill="#211a16"/>
      <line x1="510" y1="168" x2="574" y2="168" stroke-dasharray="4 3"/>
      <polygon points="574,164 582,168 574,172" fill="#211a16"/>
    </g>
    {fp16_stack}
    {w4_packed}
    {outlier_col}
    <text x="410" y="42" text-anchor="middle" font-family="Source Serif 4,Georgia,serif" font-size="15.5" fill="#211a16">99% of numbers shrink to 4 bits · Rank-16 FP16 branch absorbs rare 50x spikes</text>
    <text x="410" y="261" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="10.5" fill="#54493f">BITSMITH (ROOFLINEOS.PRECISION.V1) · SMOOTHQUANT / AWQ / SVDQUANT / NVFP4</text>
  </svg>
</figure>"""


def svg_plate_fail_closed_canary() -> str:
    """Plate 3: Fail-Closed Gate & Canary Rollback (ONE Rust focus: Canary Probe & Ceiling check)."""
    preflight = _iso_box(160, 198, 102, 64, 52, label="7-CHECK GATE", sublabel="Blocks if any check fails")
    canary = _iso_box(408, 198, 102, 64, 52, focus=True, label="CANARY PROBE", sublabel="Checks /admin/status + /metrics")
    rollback = _iso_box(656, 198, 102, 64, 52, label="AUTO-ROLLBACK", sublabel="Restores snapshot + SHA-256")

    return f"""<figure class="plate">
  <figcaption class="plate-head">
    <span class="kicker">PLATE 03 · FAIL-CLOSED GATE &amp; CANARY ROLLBACK</span>
    <span class="plate-note">Rust focus marks live reply-time probe; any breach triggers immediate snapshot restore</span>
  </figcaption>
  <svg viewBox="0 0 820 275" role="img" aria-label="Isometric three-stage governance diagram showing 7-check fail-closed preflight gate, rust-highlighted canary probe, and automatic rollback snapshot restore">
    <rect x="0" y="0" width="820" height="275" fill="#fbf8f2"/>
    <line x1="28" y1="242" x2="792" y2="242" stroke="#dccfba" stroke-width="1"/>
    <g stroke="#211a16" stroke-width="1.5" fill="none">
      <line x1="252" y1="168" x2="320" y2="168"/>
      <polygon points="320,164 328,168 320,172" fill="#211a16"/>
      <line x1="500" y1="168" x2="568" y2="168"/>
      <polygon points="568,164 576,168 568,172" fill="#211a16"/>
      <path d="M 656 122 C 656 76, 160 76, 160 122" stroke="#54493f" stroke-dasharray="5 3"/>
      <polygon points="156,120 160,128 164,120" fill="#54493f"/>
    </g>
    {preflight}
    {canary}
    {rollback}
    <rect x="334" y="60" width="152" height="22" rx="3" fill="#2a1f19"/>
    <text x="410" y="75" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="10.5" fill="#f4ede1">BREACH -&gt; RESTORE</text>
    <text x="410" y="34" text-anchor="middle" font-family="Source Serif 4,Georgia,serif" font-size="15.5" fill="#211a16">Missing controls block release · Latency breach restores rollback_snapshot automatically</text>
    <text x="410" y="261" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="10.5" fill="#54493f">PRODUCTION_PREFLIGHT.PY + ROUTER_FLEET.PY · CLAIMS_ALLOWED: FALSE</text>
  </svg>
</figure>"""


HOUSE_CSS = """
@font-face{font-family:"Source Serif 4";font-style:normal;font-weight:200 900;font-display:swap;src:url("fonts/source-serif-4-latin-wght-normal.woff2") format("woff2")}
@font-face{font-family:"Source Serif 4";font-style:italic;font-weight:200 900;font-display:swap;src:url("fonts/source-serif-4-latin-wght-italic.woff2") format("woff2")}

:root{
  --paper:#f4ede1;
  --card:#fbf8f2;
  --sand:#ece3d3;
  --espresso:#2a1f19;
  --ink:#211a16;
  --mute:#54493f;
  --line:#dccfba;
  --rust:#9b4019;
  --rust-wash:#f6e9dc;
  --font-display:"Source Serif 4",Georgia,serif;
  --font-read:"Source Serif 4",Georgia,serif;
  --font-ui:Inter,"IBM Plex Sans",system-ui,-apple-system,sans-serif;
  --font-mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}

*{box-sizing:border-box}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{
  margin:0;
  background:var(--paper);
  color:var(--ink);
  font:400 1.08rem/1.66 var(--font-read);
  -webkit-font-smoothing:antialiased;
}
::selection{background:var(--espresso);color:var(--paper)}

.topbar{
  position:sticky;top:0;z-index:20;
  background:var(--espresso);color:var(--paper);
  border-bottom:1px solid #4a3a30;
}
.topbar-in{
  max-width:1040px;margin:0 auto;padding:12px 20px;
  display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;
}
.brand{
  display:flex;align-items:center;gap:10px;
  text-decoration:none;color:var(--paper);
  font:600 .84rem/1 var(--font-mono);letter-spacing:.1em;text-transform:uppercase;
}
.badge{
  background:var(--rust);color:var(--paper);
  padding:4px 8px;border-radius:4px;font-weight:700;
}
.nav{display:flex;flex-wrap:wrap;align-items:center;gap:14px}
.nav a,.nav button{
  color:#e4d9c8;text-decoration:none;background:none;border:0;cursor:pointer;
  font:500 .88rem/1.2 var(--font-ui);padding:6px 10px;border-radius:5px;
}
.nav a:hover,.nav button:hover{background:#3c2d25;color:var(--paper)}
.nav a[aria-current="page"]{background:var(--paper);color:var(--espresso);font-weight:600}

.wrap{max-width:960px;margin:0 auto;padding:34px 20px 64px}
.gov-strip{
  background:var(--sand);border:1px solid var(--line);border-left:4px solid var(--rust);
  border-radius:6px;padding:14px 18px;margin:0 0 28px;
  font:400 .92rem/1.5 var(--font-ui);color:var(--mute);
}
.gov-strip strong{color:var(--ink)}

.doc-card{
  background:var(--card);border:1px solid var(--line);border-radius:8px;
  padding:36px 40px;box-shadow:0 1px 0 rgba(42,31,25,.05),0 24px 48px -28px rgba(42,31,25,.32);
}
@media (max-width:720px){.doc-card{padding:22px 18px}}

h1,h2,h3{font-family:var(--font-display);font-weight:500;letter-spacing:-.01em;color:var(--ink);text-wrap:balance}
h1{font-size:clamp(1.9rem,1.4rem + 2.2vw,2.9rem);line-height:1.1;margin:0 0 18px}
h2{font-size:clamp(1.42rem,1.15rem + 1.1vw,1.9rem);line-height:1.18;margin:38px 0 14px;padding-top:18px;border-top:1px solid var(--line)}
h3{font-size:clamp(1.16rem,1.02rem + .5vw,1.38rem);line-height:1.25;margin:26px 0 10px;color:var(--espresso)}

p{margin:0 0 14px;max-width:68ch}
ul,ol{margin:0 0 16px;padding-left:22px;max-width:68ch}
li{margin:0 0 8px}
hr{border:0;border-top:1px solid var(--line);margin:30px 0}
code{
  font-family:var(--font-mono);font-size:.86em;
  background:var(--sand);color:var(--espresso);
  padding:2px 5px;border-radius:4px;
}
pre{
  background:var(--espresso);color:var(--paper);
  padding:16px 18px;border-radius:6px;overflow-x:auto;
  font:400 .84rem/1.45 var(--font-mono);margin:16px 0 20px;
}
pre code{background:none;color:inherit;padding:0;font-size:inherit}

.toc{
  background:var(--sand);border:1px solid var(--line);border-radius:6px;
  padding:18px 22px;margin:20px 0 28px;
}
.toc-title{
  font:600 .78rem/1 var(--font-mono);letter-spacing:.14em;text-transform:uppercase;
  color:var(--rust);margin:0 0 10px;
}
.toc ol{margin:0;padding-left:20px;max-width:none}
.toc li{margin:4px 0;font:400 .95rem/1.45 var(--font-ui)}
.toc a{color:var(--ink);text-decoration:none;border-bottom:1px solid transparent}
.toc a:hover{border-bottom-color:var(--rust);color:var(--rust)}

.table-wrap{overflow-x:auto;margin:18px 0 22px;border:1px solid var(--line);border-radius:6px}
table{width:100%;border-collapse:collapse;font:400 .88rem/1.45 var(--font-ui);background:var(--card)}
th{
  background:var(--sand);color:var(--espresso);font-weight:600;
  text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);
}
td{padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}
tr:last-child td{border-bottom:0}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}

.plate{
  margin:24px 0 28px;background:var(--card);
  border:1px solid var(--line);border-radius:8px;overflow:hidden;
  box-shadow:0 1px 0 rgba(42,31,25,.05),0 12px 26px -18px rgba(42,31,25,.32);
}
.plate-head{
  display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;
  padding:10px 16px;background:var(--sand);border-bottom:1px solid var(--line);
}
.kicker{
  font:600 .76rem/1 var(--font-mono);letter-spacing:.13em;text-transform:uppercase;
  color:var(--rust);
}
.plate-note{font:400 .82rem/1.3 var(--font-ui);color:var(--mute)}
.plate svg{display:block;width:100%;height:auto}

/* Keynote deck controls */
.deck-bar{
  display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;
  margin:0 0 18px;padding:12px 16px;background:var(--sand);
  border:1px solid var(--line);border-radius:6px;font-family:var(--font-ui);
}
.deck-btns{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.btn{
  background:var(--espresso);color:var(--paper);border:1px solid var(--espresso);
  border-radius:5px;padding:8px 14px;cursor:pointer;font:500 .88rem/1 var(--font-ui);
}
.btn:hover{background:#3e2f26}
.btn.ghost{background:var(--card);color:var(--ink);border-color:var(--line)}
.btn.ghost:hover{border-color:var(--rust);color:var(--rust)}
.btn.rust{background:var(--rust);border-color:var(--rust);color:var(--paper)}
.slide-counter{font:600 .88rem/1 var(--font-mono);color:var(--espresso)}
.progress{height:4px;background:var(--line);border-radius:99px;overflow:hidden;margin:0 0 20px}
.progress > span{display:block;height:100%;background:var(--rust);transition:width .2s ease}

.slide{
  display:none;background:var(--card);border:1px solid var(--line);border-radius:8px;
  padding:34px 38px;box-shadow:0 1px 0 rgba(42,31,25,.05),0 24px 48px -28px rgba(42,31,25,.32);
}
.slide.active{display:block}
body.all-slides .slide{display:block;margin:0 0 26px}
.slide-kicker{
  font:600 .78rem/1 var(--font-mono);letter-spacing:.14em;text-transform:uppercase;
  color:var(--rust);margin:0 0 10px;
}
.notes{
  margin-top:22px;padding:14px 18px;background:var(--rust-wash);
  border:1px solid var(--line);border-left:3px solid var(--rust);border-radius:6px;
  font:400 .92rem/1.55 var(--font-ui);color:var(--mute);
}
.notes strong{color:var(--espresso)}
body.hide-notes .notes{display:none}

.footer{
  margin-top:40px;padding-top:18px;border-top:1px solid var(--line);
  font:400 .86rem/1.5 var(--font-ui);color:var(--mute);
  display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;
}

@media print{
  .topbar,.deck-bar,.progress,.no-print{display:none!important}
  body{background:#fff}
  .doc-card,.slide{box-shadow:none;border-color:#ccc;display:block!important;page-break-inside:avoid}
}
"""


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "section"


def _render_inline(text: str) -> str:
    """Render inline markdown (code, bold, italic) safely."""
    tokens: list[str] = []

    def _code_repl(m: re.Match[str]) -> str:
        idx = len(tokens)
        tokens.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{idx}\x00"

    protected = re.sub(r"`([^`]+)`", _code_repl, text)
    escaped = html.escape(protected)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)

    for idx, code_html in enumerate(tokens):
        escaped = escaped.replace(f"\x00CODE{idx}\x00", code_html)
    return escaped


def markdown_to_html(
    md_text: str,
    *,
    inject_plates: dict[str, str] | None = None,
    collect_toc: list[tuple[str, str]] | None = None,
) -> str:
    """Minimal deterministic Markdown-to-HTML compiler (stdlib only)."""
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)
    plates = inject_plates or {}
    used_plates: set[str] = set()

    def _maybe_inject(heading_text: str) -> None:
        for needle, plate_html in plates.items():
            if needle in heading_text and needle not in used_plates:
                out.append(plate_html)
                used_plates.add(needle)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        # Horizontal rule
        if stripped == "---":
            out.append("<hr>")
            i += 1
            continue

        # Headings
        hm = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            raw_title = hm.group(2).strip()
            hid = _slugify(raw_title)
            if lvl == 2 and collect_toc is not None:
                collect_toc.append((hid, raw_title))
            out.append(f'<h{lvl} id="{hid}">{_render_inline(raw_title)}</h{lvl}>')
            _maybe_inject(raw_title)
            i += 1
            continue

        # Pipe table
        if stripped.startswith("|") and i + 1 < n and lines[i + 1].strip().startswith("|---"):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            align_cells = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            is_num = [a.endswith(":") for a in align_cells]
            i += 2
            body_rows: list[list[str]] = []
            while i < n and lines[i].strip().startswith("|"):
                body_rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1

            thead = "".join(
                f'<th{" class=\"num\"" if (idx < len(is_num) and is_num[idx]) else ""}>{_render_inline(c)}</th>'
                for idx, c in enumerate(header_cells)
            )
            tbody_parts: list[str] = []
            for row in body_rows:
                tds = "".join(
                    f'<td{" class=\"num\"" if (idx < len(is_num) and is_num[idx]) else ""}>{_render_inline(c)}</td>'
                    for idx, c in enumerate(row)
                )
                tbody_parts.append(f"<tr>{tds}</tr>")
            out.append(
                f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead>'
                f'<tbody>{"".join(tbody_parts)}</tbody></table></div>'
            )
            continue

        # Ordered list (with optional indented sub-bullets)
        if re.match(r"^\d+\.\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_text = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                i += 1
                sub_items: list[str] = []
                while i < n and re.match(r"^\s+-\s+", lines[i]):
                    sub_items.append(f"<li>{_render_inline(re.sub(r'^\\s+-\\s+', '', lines[i]))}</li>")
                    i += 1
                sub_html = f"<ul>{''.join(sub_items)}</ul>" if sub_items else ""
                items.append(f"<li>{_render_inline(item_text)}{sub_html}</li>")
            out.append(f"<ol>{''.join(items)}</ol>")
            continue

        # Unordered list (with optional indented sub-bullets)
        if re.match(r"^-\s+", stripped):
            items = []
            while i < n and re.match(r"^-\s+", lines[i].strip()) and not lines[i].startswith("  "):
                item_text = re.sub(r"^-\s+", "", lines[i].strip())
                i += 1
                sub_items = []
                while i < n and re.match(r"^\s+-\s+", lines[i]):
                    sub_items.append(f"<li>{_render_inline(re.sub(r'^\\s+-\\s+', '', lines[i]))}</li>")
                    i += 1
                sub_html = f"<ul>{''.join(sub_items)}</ul>" if sub_items else ""
                items.append(f"<li>{_render_inline(item_text)}{sub_html}</li>")
            out.append(f"<ul>{''.join(items)}</ul>")
            continue

        # Paragraph
        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt == "---"
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith("|")
                or re.match(r"^-\s+", nxt)
                or re.match(r"^\d+\.\s+", nxt)
            ):
                break
            para_lines.append(nxt)
            i += 1
        out.append(f"<p>{_render_inline(' '.join(para_lines))}</p>")

    return "\n".join(out)


def _page_shell(title: str, description: str, active_nav: str, body_html: str, extra_script: str = "") -> str:
    wp_cur = ' aria-current="page"' if active_nav == "whitepaper" else ""
    kn_cur = ' aria-current="page"' if active_nav == "keynote" else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<meta name="theme-color" content="#2a1f19">
<link rel="preload" href="fonts/source-serif-4-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<style>{HOUSE_CSS}</style>
</head>
<body>
<header class="topbar">
  <div class="topbar-in">
    <a class="brand" href="rooflineos-whitepaper.html">
      <span class="badge">ROOFLINEOS</span>
      <span>SENSE-TO-SILICON · MIT 6.5940</span>
    </a>
    <nav class="nav" aria-label="Primary">
      <a href="rooflineos-whitepaper.html"{wp_cur}>Whitepaper</a>
      <a href="rooflineos-keynote.html"{kn_cur}>Keynote Deck</a>
      <a href="index.html">Course Home</a>
      <button type="button" onclick="window.print()">Print / PDF</button>
    </nav>
  </div>
</header>
<main class="wrap">
{body_html}
  <footer class="footer">
    <span>MIT 6.5940 RooflineOS · Sense-to-Silicon House-Kit Publication</span>
    <span><code>review_status: "draft_awaiting_meaning_review"</code> · <code>claims_allowed: false</code></span>
  </footer>
</main>
{extra_script}
</body>
</html>
"""


def compile_whitepaper() -> Path:
    md_text = WHITEPAPER_MD.read_text(encoding="utf-8")
    toc: list[tuple[str, str]] = []
    plates = {
        "Carrying Billions of Stored Numbers": svg_plate_memory_wall(),
        "Packing Numbers Into Four Bits": svg_plate_quantization_outliers(),
        "Missing Safety Checks Block Live Changes": svg_plate_fail_closed_canary(),
    }
    content_html = markdown_to_html(md_text, inject_plates=plates, collect_toc=toc)

    toc_items = "".join(f'<li><a href="#{hid}">{html.escape(title)}</a></li>' for hid, title in toc)
    toc_html = (
        '<nav class="toc" aria-label="Thesis Outline">'
        '<p class="toc-title">Stand-Alone Thesis Outline (Read Only The Headers For The Full Story)</p>'
        f"<ol>{toc_items}</ol></nav>"
    )

    body = f"""  <div class="gov-strip">
    <strong>Honesty &amp; Provenance Gate:</strong> Deterministic chip-physics math models and fail-closed safety contracts only.
    <code>claims_allowed: false</code> · <code>execution_authorized: false</code> · 3 external <code>HOLD</code> gates open.
  </div>
  <article class="doc-card">
    {toc_html}
    {content_html}
  </article>"""

    html_doc = _page_shell(
        title="Fast AI Chips Wait On Memory Wires · RooflineOS Whitepaper",
        description="Plain-language chip physics, five hardware families, fail-closed safety gates, and pinned specs (claims_allowed: false).",
        active_nav="whitepaper",
        body_html=body,
    )
    WHITEPAPER_HTML.write_text(html_doc, encoding="utf-8")
    return WHITEPAPER_HTML


def compile_keynote() -> Path:
    raw = KEYNOTE_MD.read_text(encoding="utf-8")
    if raw.startswith("---\n"):
        parts = raw.split("\n---\n")
        raw_slides = parts[1:]
    else:
        raw_slides = raw.split("\n---\n")

    slide_plates: dict[int, str] = {
        2: svg_plate_memory_wall(),
        5: svg_plate_quantization_outliers(),
        9: svg_plate_fail_closed_canary(),
    }

    slide_htmls: list[str] = []
    total = len(raw_slides)
    for idx, raw_slide in enumerate(raw_slides, start=1):
        notes_match = re.search(r"<!--\s*Speaker Notes:\s*(.*?)\s*-->", raw_slide, flags=re.S)
        notes_text = notes_match.group(1).strip() if notes_match else ""
        slide_md = re.sub(r"<!--.*?-->", "", raw_slide, flags=re.S).strip()

        rendered_body = markdown_to_html(slide_md)
        plate_block = slide_plates.get(idx, "")
        notes_block = (
            f'<aside class="notes"><strong>Speaker Notes:</strong> {_render_inline(notes_text)}</aside>'
            if notes_text
            else ""
        )
        active_cls = " active" if idx == 1 else ""
        slide_htmls.append(
            f'<section class="slide{active_cls}" data-slide="{idx}" aria-label="Slide {idx} of {total}">'
            f'<p class="slide-kicker">SLIDE {idx:02d} OF {total:02d} · ROOFLINEOS HARDWARE TRACK</p>'
            f"{rendered_body}{plate_block}{notes_block}</section>"
        )

    deck_body = f"""  <div class="gov-strip">
    <strong>Keynote Governance Boundary:</strong> 10 stand-alone thesis slides with embedded isometric hardware plates.
    <code>claims_allowed: false</code> · <code>draft_awaiting_meaning_review</code>.
  </div>
  <div class="deck-bar no-print" role="region" aria-label="Slide controls">
    <div class="deck-btns">
      <button class="btn" id="prev-btn" type="button">&larr; Prev</button>
      <button class="btn rust" id="next-btn" type="button">Next &rarr;</button>
      <span class="slide-counter" id="slide-counter">01 / {total:02d}</span>
    </div>
    <div class="deck-btns">
      <button class="btn ghost" id="notes-btn" type="button">Hide Notes</button>
      <button class="btn ghost" id="all-btn" type="button">Show All Slides</button>
    </div>
  </div>
  <div class="progress no-print" aria-hidden="true"><span id="prog-fill" style="width:{100.0 / max(total, 1):.1f}%"></span></div>
  <div id="slides-root">
    {"".join(slide_htmls)}
  </div>"""

    deck_script = f"""<script>
(function(){{
  const slides = Array.from(document.querySelectorAll('.slide'));
  const counter = document.getElementById('slide-counter');
  const prog = document.getElementById('prog-fill');
  const prevBtn = document.getElementById('prev-btn');
  const nextBtn = document.getElementById('next-btn');
  const notesBtn = document.getElementById('notes-btn');
  const allBtn = document.getElementById('all-btn');
  let idx = 0;

  function show(n){{
    idx = Math.max(0, Math.min(slides.length - 1, n));
    slides.forEach((s, i) => s.classList.toggle('active', i === idx));
    counter.textContent = String(idx + 1).padStart(2, '0') + ' / ' + String(slides.length).padStart(2, '0');
    prog.style.width = (((idx + 1) / slides.length) * 100).toFixed(1) + '%';
  }}

  prevBtn.addEventListener('click', () => show(idx - 1));
  nextBtn.addEventListener('click', () => show(idx + 1));
  notesBtn.addEventListener('click', () => {{
    const hidden = document.body.classList.toggle('hide-notes');
    notesBtn.textContent = hidden ? 'Show Notes' : 'Hide Notes';
  }});
  allBtn.addEventListener('click', () => {{
    const all = document.body.classList.toggle('all-slides');
    allBtn.textContent = all ? 'Single Slide View' : 'Show All Slides';
  }});
  document.addEventListener('keydown', (e) => {{
    if (e.key === 'ArrowRight' || e.key === ' ') {{ e.preventDefault(); show(idx + 1); }}
    else if (e.key === 'ArrowLeft') {{ e.preventDefault(); show(idx - 1); }}
    else if (e.key === 'Home') {{ e.preventDefault(); show(0); }}
    else if (e.key === 'End') {{ e.preventDefault(); show(slides.length - 1); }}
  }});
}})();
</script>"""

    html_doc = _page_shell(
        title="Fast AI Chips Wait On Memory Wires · RooflineOS Keynote Deck",
        description="10-slide Sense-to-Silicon House-Kit keynote deck on memory wires, five hardware families, and fail-closed governance.",
        active_nav="keynote",
        body_html=deck_body,
        extra_script=deck_script,
    )
    KEYNOTE_HTML.write_text(html_doc, encoding="utf-8")
    return KEYNOTE_HTML


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export RooflineOS docs to Sense-to-Silicon House-Kit HTML.")
    parser.parse_args(argv)

    copied_fonts = copy_house_fonts()
    wp_out = compile_whitepaper()
    kn_out = compile_keynote()

    print(
        json.dumps(
            {
                "ok": True,
                "fonts": copied_fonts,
                "outputs": [str(wp_out), str(kn_out)],
                "claims_allowed": False,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
