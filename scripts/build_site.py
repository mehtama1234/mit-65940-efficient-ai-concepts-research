#!/usr/bin/env python3
"""Build the local-only Signal Desk Editorial Reader for MIT 6.5940 (Fall 2026)."""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
ATLAS = json.loads((ROOT / "analysis" / "concepts" / "concept-atlas.json").read_text(encoding="utf-8"))
EXP = json.loads((ROOT / "experiments" / "results" / "summary.json").read_text(encoding="utf-8"))


def esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def load_packets() -> dict[str, dict]:
    out = {}
    for p in sorted((ROOT / "analysis" / "why-ladder").glob("*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        out[p.stem] = data
    return out


def page_shell(title: str, active: str, body_html: str) -> str:
    nav_items = [
        ("earlier-index.html", "Start", "start"),
        ("themes.html", "Themes", "themes"),
        ("lectures.html", "Lectures", "lectures"),
        ("concepts.html", "Why-Ladder", "concepts"),
        ("papers.html", "Papers", "papers"),
        ("vision.html", "Platform Vision", "vision"),
        ("labs.html", "Simulations", "labs"),
        ("learn.html", "Workbench", "learn"),
    ]
    nav_links = "".join(
        f'<a href="{href}" class="ck-nav-link{" is-active" if key == active else ""}">{label}</a>'
        for href, label, key in nav_items
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(title)} — MIT 6.5940 Signal Desk</title>
  <link rel="stylesheet" href="kit/word pieces.css" />
  <link rel="stylesheet" href="kit/site.css" />
  <link rel="stylesheet" href="kit/course.css" />
  <link rel="stylesheet" href="reader.css" />
<style id="s2s-house-kit">
/* Sense-to-Silicon House Kit: Fraunces, Inter Tight, JetBrains Mono + Coffee & Cream */
@font-face{{font-family:"Fraunces";font-style:normal;font-weight:400;font-display:swap;src:url("guide/fonts/fraunces-latin-400-normal.woff2") format("woff2")}}
@font-face{{font-family:"Fraunces";font-style:italic;font-weight:400;font-display:swap;src:url("guide/fonts/fraunces-latin-400-italic.woff2") format("woff2")}}
@font-face{{font-family:"Inter Tight";font-style:normal;font-weight:400;font-display:swap;src:url("guide/fonts/inter-tight-latin-400-normal.woff2") format("woff2")}}
@font-face{{font-family:"Inter Tight";font-style:normal;font-weight:500;font-display:swap;src:url("guide/fonts/inter-tight-latin-500-normal.woff2") format("woff2")}}
@font-face{{font-family:"JetBrains Mono";font-style:normal;font-weight:400;font-display:swap;src:url("guide/fonts/jetbrains-mono-latin-400-normal.woff2") format("woff2")}}
@font-face{{font-family:"JetBrains Mono";font-style:normal;font-weight:500;font-display:swap;src:url("guide/fonts/jetbrains-mono-latin-500-normal.woff2") format("woff2")}}
:root{{
  --paper:#f4ede1;--card:#fbf8f2;--sand:#ece4d5;--line:#dccfba;
  --ink:#211a16;--mute:#54493f;--muted:#54493f;--espresso:#3a2e26;--peach:#e3b98f;--rust:#9b4019;
  --face-top:#fbf8f2;--face-left:#ebe3d6;--face-right:#ddd3c4;
  --font-display:"Fraunces",Georgia,serif;--font-read:"Fraunces",Georgia,serif;
  --font-ui:"Inter Tight",system-ui,sans-serif;--font-mono:"JetBrains Mono",ui-monospace,monospace;
}}
</style>
</head>
<body>
  <header class="sd-nav">
    <div class="sd-nav-inner">
      <a class="sd-brand" href="earlier-index.html">MIT 6.5940 · Efficient AI Signal Desk</a>
      <nav class="sd-links">{nav_links}</nav>
      <button type="button" class="ck-theme sd-theme-btn" aria-label="Toggle theme" onclick="toggleTheme()">Theme</button>
    </div>
  </header>
  <main class="sd-main">
    {body_html}
  </main>
  <footer class="sd-footer">
    <div class="sd-footer-inner">
      <p>MIT 6.5940 (Fall 2026) TinyML &amp; Efficient AI Computing · Source-pinned slides, transcripts, 5-Rung Why-Ladders, and reproducible simulations.</p>
      <p>Review gate: all draft briefs carry <code>draft_awaiting_meaning_review</code> until human Meaning Review.</p>
    </div>
  </footer>
  <script>
    function toggleTheme() {{
      const root = document.documentElement;
      const cur = root.getAttribute("data-theme") || "light";
      const next = cur === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try {{ localStorage.setItem("sd-theme", next); }} catch (e) {{}}
    }}
    (function() {{
      try {{
        const saved = localStorage.getItem("sd-theme");
        if (saved) document.documentElement.setAttribute("data-theme", saved);
      }} catch (e) {{}}
    }})();
  </script>
</body>
</html>
"""


READER_CSS = """
:root { --sd-max: 1120px; }
body { margin: 0; font-family: var(--font-body, Georgia, serif); background: var(--bg, #f7f4ee); color: var(--fg, #1c1917); line-height: 1.6; }
[data-theme="dark"] body { background: #161412; color: #ece7df; }
.sd-nav { position: sticky; top: 0; z-index: 20; background: var(--surface, #fffdf9); border-bottom: 1px solid rgba(120,113,108,.22); }
[data-theme="dark"] .sd-nav { background: #1e1b18; border-color: rgba(255,255,255,.12); }
.sd-nav-inner { max-width: var(--sd-max); margin: 0 auto; padding: 0.75rem 1.25rem; display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
.sd-brand { font-weight: 700; text-decoration: none; color: inherit; letter-spacing: -.01em; }
.sd-links { display: flex; gap: 1rem; flex-wrap: wrap; }
.ck-nav-link { text-decoration: none; color: inherit; opacity: .78; font-size: .95rem; padding: .2rem .4rem; border-radius: 4px; }
.ck-nav-link.is-active, .ck-nav-link:hover { opacity: 1; background: rgba(180,83,9,.12); }
.sd-theme-btn { border: 1px solid rgba(120,113,108,.35); background: transparent; color: inherit; padding: .25rem .6rem; border-radius: 6px; cursor: pointer; font-size: .85rem; }
.sd-main { max-width: var(--sd-max); margin: 0 auto; padding: 1.5rem 1.25rem 3rem; }
.sd-hero { background: #231914; color: #f8f3eb; border-radius: 14px; padding: 2.25rem 2rem; margin-bottom: 2rem; }
.sd-hero h1 { margin: 0 0 .75rem; font-size: clamp(1.75rem, 3.2vw, 2.6rem); line-height: 1.15; }
.sd-hero .sd-sub { font-style: italic; opacity: .9; max-width: 70ch; margin: 0 0 1.4rem; }
.sd-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: .9rem; margin-top: 1.4rem; }
.sd-stat { background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.14); border-radius: 10px; padding: .9rem 1rem; }
.sd-stat strong { display: block; font-size: 1.55rem; color: #f59e0b; }
.sd-stat span { font-size: .85rem; opacity: .85; }
.sd-actions { display: flex; gap: .75rem; flex-wrap: wrap; }
.sd-btn { display: inline-block; padding: .55rem 1rem; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: .92rem; }
.sd-btn-primary { background: #c2410c; color: #fbf8f2; }
.sd-btn-ghost { border: 1px solid rgba(255,255,255,.35); color: #f8f3eb; }
.sd-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1.15rem; }
.sd-card { background: var(--surface, #fffdf9); border: 1px solid rgba(120,113,108,.22); border-radius: 12px; padding: 1.25rem; }
[data-theme="dark"] .sd-card { background: #211e1b; border-color: rgba(255,255,255,.12); }
.sd-card h3 { margin-top: .25rem; margin-bottom: .5rem; }
.sd-pill { display: inline-block; font-size: .75rem; font-weight: 600; padding: .15rem .5rem; border-radius: 999px; background: rgba(194,65,12,.14); color: #b45309; margin-right: .35rem; margin-bottom: .35rem; }
[data-theme="dark"] .sd-pill { color: #fbbf24; background: rgba(251,191,36,.15); }
.sd-table { width: 100%; border-collapse: collapse; margin: 1rem 0; font-size: .92rem; }
.sd-table th, .sd-table td { text-align: left; padding: .55rem .7rem; border-bottom: 1px solid rgba(120,113,108,.2); }
.sd-bar-wrap { margin: .4rem 0; }
.sd-bar-label { display: flex; justify-content: space-between; font-size: .86rem; }
.sd-bar-track { height: 10px; border-radius: 999px; background: rgba(120,113,108,.2); overflow: hidden; margin-top: .2rem; }
.sd-bar-fill { height: 100%; background: #c2410c; border-radius: 999px; }
details.sd-rubric { margin-top: .75rem; padding: .6rem .8rem; border-radius: 8px; background: rgba(120,113,108,.08); }
.sd-footer { border-top: 1px solid rgba(120,113,108,.2); padding: 1.5rem 1.25rem; font-size: .85rem; opacity: .8; }
.sd-footer-inner { max-width: var(--sd-max); margin: 0 auto; }
.sd-slider-row { display: flex; align-items: center; gap: 1rem; margin: .75rem 0; flex-wrap: wrap; }
"""


def build_index(packets: dict[str, dict]) -> str:
    theme_cards = []
    for t in ATLAS["themes"]:
        pills = "".join(f'<span class="sd-pill">{esc(lim)}</span>' for lim in t["primary_limits"])
        theme_cards.append(f"""
        <article class="sd-card">
          <div>{pills}</div>
          <h3>{esc(t["title"])}</h3>
          <p><em>{esc(t["plain_question"])}</em></p>
          <p><small>Lectures: {", ".join(str(x) for x in t["lectures"])} · Subthemes: {len(t["subtheme_ids"])}</small></p>
        </article>""")

    body = f"""
    <section class="sd-hero">
      <h1>Why do fast AI chips spend most of their time waiting on memory wires instead of doing math?</h1>
      <p class="sd-sub">MIT 6.5940 (Fall 2026) — TinyML &amp; Efficient AI Computing, distilled from official slide decks and transcripts into core themes, plain-language Why-Ladders, and reproducible hardware simulations.</p>
      <div class="sd-actions">
        <a class="sd-btn sd-btn-primary" href="concepts.html">Explore Why-Ladder Briefs</a>
        <a class="sd-btn sd-btn-ghost" href="themes.html">View Themes &amp; Subthemes</a>
        <a class="sd-btn sd-btn-ghost" href="labs.html">Run Hardware Simulations</a>
      </div>
      <div class="sd-stats">
        <div class="sd-stat"><strong>19</strong><span>Official Fall 2026 Slide Decks</span></div>
        <div class="sd-stat"><strong>5 / 15</strong><span>Themes &amp; Subthemes Mapped</span></div>
        <div class="sd-stat"><strong>{len(packets)}</strong><span>Plain-Language Concept Briefs</span></div>
        <div class="sd-stat"><strong>{len(EXP["labs"])}</strong><span>Reproducible Hardware Simulations</span></div>
      </div>
    </section>
    <h2>Five First-Principles Doors</h2>
    <div class="sd-grid">{"".join(theme_cards)}</div>
    """
    return page_shell("Start", "start", body)


def build_themes(packets: dict[str, dict]) -> str:
    sections = []
    sub_by_id = {s["id"]: s for s in ATLAS["subthemes"]}
    for t in ATLAS["themes"]:
        rows = []
        for sid in t["subtheme_ids"]:
            sub = sub_by_id[sid]
            pkt = packets.get(sid, {})
            q = pkt.get("mml", {}).get("question_and_purpose", "")
            rows.append(f"""
            <tr>
              <td><a href="concepts.html#{esc(sid)}"><strong>{esc(sub["title"])}</strong></a><br/><small>{esc(q)}</small></td>
              <td><span class="sd-pill">{esc(sub["fundamental_limit"])}</span></td>
              <td>Lec {", ".join(str(x) for x in sub["lectures"])}</td>
            </tr>""")
        sections.append(f"""
        <section class="sd-card" style="margin-bottom:1.25rem">
          <h2>{esc(t["title"])}</h2>
          <p><em>{esc(t["plain_question"])}</em></p>
          <table class="sd-table">
            <thead><tr><th>Subtheme &amp; Everyday Puzzle</th><th>Fundamental Limit</th><th>Lectures</th></tr></thead>
            <tbody>{"".join(rows)}</tbody>
          </table>
        </section>""")
    return page_shell("Themes & Subthemes", "themes", "<h1>Five Doors Into Efficient AI Computing</h1>" + "".join(sections))


def build_lectures() -> str:
    sub_titles = {s["id"]: s["title"] for s in ATLAS["subthemes"]}
    rows = []
    for lec in ATLAS["lectures"]:
        pills = "".join(f'<a class="sd-pill" href="concepts.html#{esc(s)}">{esc(sub_titles.get(s, s))}</a>' for s in lec["subthemes"])
        rows.append(f"""
        <tr>
          <td><strong>Lec {lec["lecture_number"]:02d}</strong></td>
          <td><strong>{esc(lec["title"])}</strong><br/><small>{esc(lec["summary"])}</small></td>
          <td>{lec["slide_count"]} slides<br/><small><code>{esc(lec["slide_text_sha256"][:10])}…</code></small></td>
          <td>{pills}</td>
        </tr>""")
    body = f"""
    <h1>Fall 2026 Lectures (Source-Pinned)</h1>
    <p>Every lecture below is pinned to its extracted official MIT 6.5940 Fall 2026 slide text SHA-256 hash and mapped to its Why-Ladder briefs.</p>
    <table class="sd-table">
      <thead><tr><th>#</th><th>Lecture &amp; First-Principles Takeaway</th><th>Slide Evidence</th><th>Why-Ladder Briefs</th></tr></thead>
      <tbody>{"".join(rows)}</tbody>
    </table>
    """
    return page_shell("Lectures", "lectures", body)


def build_concepts(packets: dict[str, dict]) -> str:
    cards = []
    for slug, p in packets.items():
        wl = p["why_ladder"]
        mml = p["mml"]
        words = ", ".join(mml["everyday_words"])
        terms_html = "".join(
            f"<li><strong>{esc(t['term'])}:</strong> {esc(t['plain_meaning'])}</li>"
            for t in mml["precise_terms"]
        )
        cards.append(f"""
        <article class="sd-card" id="{esc(slug)}" style="margin-bottom:1.25rem">
          <div>
            <span class="sd-pill">{esc(wl["fundamental_limit"])}</span>
            <span class="sd-pill">{esc(p["review_status"])}</span>
          </div>
          <h2>{esc(p["title"])}</h2>
          <p><strong>Everyday Puzzle:</strong> {esc(mml["question_and_purpose"])}</p>
          <p><strong>Plain Answer</strong> <small>(everyday words: {esc(words)})</small>: {esc(mml["layer_1_plain_answer"])}</p>
          <p><strong>Answer-Changing Condition:</strong> {esc(mml["answer_changing_condition"])}</p>
          <p><strong>Simple Picture:</strong> {esc(wl["simple_picture"])}</p>
          <p><strong>Analogy Limit:</strong> {esc(mml["what_analogy_does_not_preserve"])}</p>
          <p><strong>Disproof Test:</strong> {esc(wl["disproof_test"])}</p>
          <ul>{terms_html}</ul>
          <details class="sd-rubric">
            <summary><strong>Transfer Puzzle &amp; Hidden Rubric</strong></summary>
            <p><strong>Puzzle:</strong> {esc(mml["transfer"]["unfamiliar_puzzle"])}</p>
            <p><strong>Strong:</strong> {esc(mml["rubric"]["strong"])}</p>
            <p><strong>Partial:</strong> {esc(mml["rubric"]["partial"])}</p>
            <p><strong>Misconception:</strong> {esc(mml["rubric"]["misconception"])}</p>
          </details>
          <p><small>Source: <code>{esc(p["provenance"]["source"])}</code> · SHA-256: <code>{esc(p["provenance"]["sha256"][:16])}…</code></small></p>
        </article>""")
    return page_shell("Why-Ladder Briefs", "concepts", "<h1>15 Validated 5-Rung Why-Ladder + MML Briefs</h1>" + "".join(cards))


def build_labs() -> str:
    cards = []
    for key, lab in EXP["labs"].items():
        chart = lab["chart"]
        max_val = max(chart["values"]) or 1.0
        bars = []
        for lbl, val in zip(chart["labels"], chart["values"]):
            pct = min(100.0, max(2.0, 100.0 * val / max_val))
            bars.append(f"""
            <div class="sd-bar-wrap">
              <div class="sd-bar-label"><span>{esc(lbl)}</span><strong>{esc(val)} {esc(chart["unit"])}</strong></div>
              <div class="sd-bar-track"><div class="sd-bar-fill" style="width:{pct:.1f}%"></div></div>
            </div>""")
        cards.append(f"""
        <section class="sd-card" style="margin-bottom:1.25rem">
          <h2>{esc(lab["title"])}</h2>
          {"".join(bars)}
        </section>""")

    interactive = """
    <section class="sd-card" style="margin-bottom:1.5rem">
      <h2>Interactive Roofline &amp; Pipeline Bubble Explorer (deterministic)</h2>
      <div class="sd-slider-row">
        <label for="batchSlider"><strong>Decode/Prefill Batch Word pieces (B):</strong> <span id="batchVal">1</span></label>
        <input id="batchSlider" type="range" min="1" max="512" value="1" oninput="updateRoofline()" />
      </div>
      <p id="roofOut"></p>
      <div class="sd-slider-row">
        <label for="mbSlider"><strong>Pipeline Microbatches (m, p=8 stages):</strong> <span id="mbVal">8</span></label>
        <input id="mbSlider" type="range" min="4" max="64" value="8" oninput="updateBubble()" />
      </div>
      <p id="bubbleOut"></p>
    </section>
    <script>
      function updateRoofline() {
        const b = Number(document.getElementById("batchSlider").value);
        document.getElementById("batchVal").textContent = b;
        const h = 4096, peak = 989, bw = 3.35;
        const flops = 2 * b * h * h;
        const bytes = 2 * (b * h + h * h + b * h);
        const ai = flops / bytes;
        const tflops = Math.min(peak, ai * bw);
        const util = (100 * tflops / peak).toFixed(1);
        const regime = ai < (peak / bw) ? "Memory-Bandwidth Bound (waiting on main chip memory)" : "Compute Bound (hitting matrix-math units peak)";
        document.getElementById("roofOut").textContent =
          `Arithmetic Intensity: ${ai.toFixed(1)} FLOPs/byte | Achieved: ${tflops.toFixed(1)} trillion math steps per second (${util}% peak) | Regime: ${regime}`;
      }
      function updateBubble() {
        const m = Number(document.getElementById("mbSlider").value);
        document.getElementById("mbVal").textContent = m;
        const p = 8;
        const bubble = (100 * (p - 1) / (m + p - 1)).toFixed(1);
        document.getElementById("bubbleOut").textContent =
          `Pipeline Bubble: ${bubble}% idle GPU time | Active Compute: ${(100 - bubble).toFixed(1)}%`;
      }
      updateRoofline();
      updateBubble();
    </script>
    """
    return page_shell("Simulations", "labs", "<h1>Where Memory Wires and Storage Walls Cap AI Speed</h1>" + interactive + "".join(cards))


def build_papers() -> str:
    reg = json.loads((ROOT / "papers" / "paper-registry.json").read_text(encoding="utf-8"))
    papers = reg["papers"]
    limits = sorted({p["fundamental_limit"] for p in papers})
    filter_btns = '<button type="button" class="sd-theme-btn" onclick="filterPapers(\'all\')">All (' + str(len(papers)) + ')</button> ' + " ".join(
        f'<button type="button" class="sd-theme-btn" onclick="filterPapers(\'{esc(l)}\')">{esc(l)}</button>' for l in limits
    )
    cards = []
    for p in papers:
        prods = " ".join(f'<a class="sd-pill" href="vision.html#{esc(pr)}">{esc(pr)}</a>' for pr in p["north_star_products"])
        cards.append(f"""
        <article class="sd-card paper-card" data-limit="{esc(p["fundamental_limit"])}" style="margin-bottom:1rem">
          <div>
            <span class="sd-pill">{esc(p["fundamental_limit"])}</span>
            <span class="sd-pill">{esc(p["year"])}</span>
            <small>{esc(p["venue_or_source"])}</small>
          </div>
          <h3>{esc(p["title"])}</h3>
          <p><strong>Core Mechanism:</strong> {esc(p["core_mechanism"])}</p>
          <p><strong>Verified Gain:</strong> {esc(p["measured_or_structural_gain"])}</p>
          <p><strong>Honest Failure Mode:</strong> {esc(p["failure_mode"])}</p>
          <p><small>Hardware: {esc(p["hardware_target"])} · Lab: <code>{esc(p["lab_id"])}</code> · Feeds: {prods}</small></p>
        </article>""")
    body = f"""
    <h1>Landmark Papers &amp; Hardware Bottlenecks</h1>
    <p>Every landmark MIT 6.5940 paper and 2025–2026 frontier systems paper indexed by fundamental limit, measured gain, honest failure mode, and system design lesson.</p>
    <div style="margin:1rem 0;display:flex;gap:.5rem;flex-wrap:wrap">{filter_btns}</div>
    <div id="paperList">{"".join(cards)}</div>
    <script>
      function filterPapers(limit) {{
        document.querySelectorAll('.paper-card').forEach(el => {{
          el.style.display = (limit === 'all' || el.dataset.limit === limit) ? '' : 'none';
        }});
      }}
    </script>
    """
    return page_shell("Papers & Findings", "papers", body)


def build_vision() -> str:
    products_dir = ROOT / "vision" / "products"
    prod_cards = []
    for p in sorted(products_dir.glob("*.md")):
        lines = p.read_text(encoding="utf-8").splitlines()
        title = lines[0].lstrip("# ").strip() if lines else p.stem
        meta = [l.lstrip("- ").strip() for l in lines[1:6] if l.startswith("- ")]
        # Extract section paragraphs cleanly
        sections: dict[str, str] = {}
        cur = ""
        for l in lines:
            if l.startswith("## "):
                cur = l[3:].strip()
                sections[cur] = ""
            elif cur and l.strip():
                sections[cur] = (sections[cur] + " " + l.strip()).strip()
        meta_html = "".join(f"<p><small>{esc(m)}</small></p>" for m in meta)
        sec_html = "".join(f"<p><strong>{esc(k)}:</strong> {esc(v)}</p>" for k, v in sections.items())
        prod_cards.append(f"""
        <article class="sd-card" id="{esc(p.stem)}" style="margin-bottom:1.25rem">
          <h2>{esc(title)}</h2>
          {meta_html}
          {sec_html}
        </article>""")

    body = f"""
    <section class="sd-hero">
      <h1>Platform Visionary: Memory-First, Regime-Aware AI Computing</h1>
      <p class="sd-sub">Compute (FLOPs) is abundant; data movement, numeric information density, fixed fast on-chip scratchpad/main chip memory ceilings, and SLO goodput mismatch are the true walls. Five composable North-Star products built directly from verified first-principles papers.</p>
      <div class="sd-actions">
        <a class="sd-btn sd-btn-primary" href="#01-regime-aware-serving-plane">Flagship 1: Regime-Aware Serving</a>
        <a class="sd-btn sd-btn-ghost" href="#02-precision-outlier-compiler">Flagship 2: Precision Compiler</a>
        <a class="sd-btn sd-btn-ghost" href="papers.html">Inspect 21 Source Papers</a>
      </div>
    </section>
    <h2>Five North-Star Product Blueprints</h2>
    {"".join(prod_cards)}
    """
    return page_shell("Platform Vision", "vision", body)


def main() -> int:
    SITE.mkdir(parents=True, exist_ok=True)
    packets = load_packets()
    (SITE / "reader.css").write_text(READER_CSS.strip() + "\n", encoding="utf-8")
    pages = {
        "earlier-index.html": build_index(packets),
        "themes.html": build_themes(packets),
        "lectures.html": build_lectures(),
        "concepts.html": build_concepts(packets),
        "papers.html": build_papers(),
        "vision.html": build_vision(),
        "labs.html": build_labs(),
    }
    manifest_files = {}
    for name, content in pages.items():
        p = SITE / name
        p.write_text(content, encoding="utf-8")
        manifest_files[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    manifest_files["reader.css"] = hashlib.sha256((SITE / "reader.css").read_bytes()).hexdigest()
    manifest = {
        "course": "MIT 6.5940 (Fall 2026) Signal Desk",
        "files": manifest_files,
        "packet_count": len(packets),
        "lecture_count": len(ATLAS["lectures"]),
    }
    (SITE / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Built {len(pages)} Signal Desk pages + site/manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
