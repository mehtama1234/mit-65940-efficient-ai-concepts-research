import glob
import html
import json
import os
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from s2s_visuals import (
    S2S_VISUAL_CSS,
    build_lab_scorecard_figure,
    dark_espresso_act_band,
    hero_isometric_svg,
    icon_for_section,
    mechanism_flow_html,
)

REPO_DIR = SCRIPT_DIR.parent
MD_PATH = REPO_DIR / "content" / "first-principles-canonical.md"
SITE_DIR = REPO_DIR / "site"
LABS_PATH = REPO_DIR / "data" / "exports" / "lab-verification-results.json"
SLUG = "mit-65940-efficient-ai"


def parse_canonical_md(path: Path):
    txt = path.read_text(encoding="utf-8")
    doc_title, doc_meta = "", ""
    for line in txt.splitlines():
        if line.startswith("# ") and not doc_title:
            doc_title = line[2:].strip()
        elif line.startswith("> ") and not doc_meta:
            doc_meta = line[2:].strip()
    sections = []
    for raw in re.split(r"\n## ", txt)[1:]:
        lines = raw.splitlines()
        head_full = lines[0].strip()
        m = re.match(r"^(\d+)\s*·\s*(.+)$", head_full)
        num = m.group(1) if m else str(len(sections) + 1).zfill(2)
        head = m.group(2).strip() if m else head_full
        sub, fields, paragraphs, in_expl = "", {}, [], False
        for l in lines[1:]:
            sl = l.strip()
            if sl.startswith("> ") and not sub:
                sub = sl[2:].strip()
                continue
            if sl == "### Explanation":
                in_expl = True
                continue
            fm = re.match(r"^- \*\*([^*]+):\*\*\s*(.+)$", sl)
            if fm:
                in_expl = False
                fields[fm.group(1).strip()] = fm.group(2).strip()
                continue
            if in_expl and sl:
                paragraphs.append(sl)
        sections.append({"num": num, "head": head, "sub": sub, "paragraphs": paragraphs, "fields": fields})
    return doc_title, doc_meta, sections


def find_plates():
    plates = []
    for pat in ("assets/*.jpg", "assets/*.png", "assets/*.svg"):
        for f in sorted(glob.glob(str(SITE_DIR / pat))):
            rel = os.path.relpath(f, SITE_DIR).replace("\\", "/")
            if any(k in rel.lower() for k in ("25d", "plate", "roofline", "overview")):
                plates.append(rel)
    return plates[:3]


def render_landing_page(doc_title, doc_meta, sections, plates, labs):
    primer = sections[0] if sections else {"head": "", "sub": "", "paragraphs": [], "fields": {}}
    primer_prose = "".join(f"<p>{html.escape(p)}</p>" for p in primer.get("paragraphs", []))
    plate_cards = [
        f'<figure class="s2s-plate"><img src="{html.escape(p)}" alt="Architectural Plate {idx}" loading="eager"/>'
        f'<figcaption>Plate 0{idx} · Text-free 2.5D architectural schematic</figcaption></figure>'
        for idx, p in enumerate(plates, 1)
    ]
    plates_block = f'<section class="s2s-plates-grid">{"".join(plate_cards)}</section>' if plate_cards else ""

    chapter_cards = []
    for s in sections:
        f = s["fields"]
        ico = icon_for_section(s)
        chapter_cards.append(
            f'<a class="s2s-mod-card" href="whitepaper.html#sec-{s["num"]}">'
            f'<div class="s2s-ch-head"><div class="s2s-ch-icon">{ico}</div><div>'
            f'<div class="s2s-kicker">CHAPTER {s["num"]}</div>'
            f'<h3>{html.escape(s["head"])}</h3></div></div>'
            f'<p class="s2s-mod-why">{html.escape(f.get("Why-Question", ""))}</p>'
            f'<p class="s2s-mod-take"><strong>Takeaway:</strong> {html.escape(f.get("Takeaway", ""))}</p>'
            f'</a>'
        )

    out = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{html.escape(doc_title)} — Sense-to-Silicon Portal</title>
<link rel="stylesheet" href="s2s/kit/s2s-tokens.css"/>
<style>
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--p2c-page,#f4ede1); color:var(--p2c-ink,#211a16); font-family:"Inter Tight",system-ui,sans-serif; line-height:1.58; overflow-x:hidden; }}
  .s2s-wrap {{ max-width:1100px; margin:0 auto; padding:30px 24px 64px; }}
  .s2s-nav {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; padding-bottom:14px; border-bottom:1px solid var(--p2c-line,#dccfba); font-family:"JetBrains Mono",monospace; font-size:12px; color:var(--p2c-mute,#54493f); }}
  .s2s-nav a {{ color:var(--p2c-rust,#9b4019); text-decoration:none; font-weight:500; margin-left:14px; }}
  .s2s-hero {{ padding:28px 0 24px; border-bottom:2px solid var(--p2c-esp,#3a2e26); }}
  .s2s-kicker {{ font-family:"JetBrains Mono",monospace; font-size:11px; letter-spacing:0.08em; text-transform:uppercase; color:var(--p2c-rust,#9b4019); font-weight:500; }}
  .s2s-hero h1 {{ font-family:"Fraunces",Georgia,serif; font-weight:400; font-size:clamp(28px,4.2vw,44px); line-height:1.1; margin:10px 0 12px; color:var(--p2c-esp,#3a2e26); }}
  .s2s-sub {{ font-family:"Fraunces",Georgia,serif; font-size:18px; color:var(--p2c-mute,#54493f); margin:0 0 18px; }}
  .s2s-actions {{ display:flex; flex-wrap:wrap; gap:10px; margin-bottom:14px; }}
  .s2s-btn {{ display:inline-block; padding:10px 18px; border-radius:6px; font-family:"JetBrains Mono",monospace; font-size:12px; text-decoration:none; font-weight:500; }}
  .s2s-btn-primary {{ background:var(--p2c-rust,#9b4019); color:#fbf8f2; }}
  .s2s-btn-dark {{ background:var(--p2c-esp,#3a2e26); color:#fbf8f2; }}
  .s2s-btn-soft {{ background:var(--p2c-sand,#ece4d5); color:var(--p2c-esp,#3a2e26); border:1px solid var(--p2c-line,#dccfba); }}
  .s2s-primer {{ background:var(--p2c-paper,#fbf8f2); border:1px solid var(--p2c-line,#dccfba); border-left:4px solid var(--p2c-rust,#9b4019); border-radius:8px; padding:22px 26px; margin:24px 0; }}
  .s2s-primer h2 {{ font-family:"Fraunces",Georgia,serif; font-weight:400; font-size:23px; margin:6px 0 10px; color:var(--p2c-esp,#3a2e26); }}
  .s2s-primer p {{ margin:0 0 10px; font-size:15.5px; }}
  .s2s-plates-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:16px; margin:22px 0; }}
  .s2s-plate {{ margin:0; background:var(--p2c-paper,#fbf8f2); border:1px solid var(--p2c-line,#dccfba); border-radius:8px; padding:10px; }}
  .s2s-plate img {{ width:100%; height:180px; object-fit:cover; border-radius:4px; display:block; }}
  .s2s-plate figcaption {{ font-size:12px; color:var(--p2c-mute,#54493f); margin-top:8px; }}
  .s2s-mod-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(310px,1fr)); gap:14px; margin:18px 0; }}
  .s2s-mod-card {{ display:block; text-decoration:none; color:inherit; background:var(--p2c-paper,#fbf8f2); border:1px solid var(--p2c-line,#dccfba); border-radius:10px; padding:18px 20px; transition:border-color 0.15s ease; }}
  .s2s-mod-card:hover {{ border-color:var(--p2c-rust,#9b4019); }}
  .s2s-mod-card h3 {{ font-family:"Fraunces",Georgia,serif; font-weight:400; font-size:17.5px; line-height:1.25; margin:4px 0 6px; color:var(--p2c-esp,#3a2e26); }}
  .s2s-mod-why {{ font-size:13.5px; color:var(--p2c-mute,#54493f); margin:8px 0; }}
  .s2s-mod-take {{ font-size:13px; color:var(--p2c-ink,#211a16); margin:0; padding-top:8px; border-top:1px solid var(--p2c-line,#dccfba); }}
  footer {{ margin-top:40px; padding-top:16px; border-top:1px solid var(--p2c-line,#dccfba); font-family:"JetBrains Mono",monospace; font-size:11px; color:var(--p2c-mute,#54493f); }}
  {S2S_VISUAL_CSS}
</style>
</head>
<body>
<div class="s2s-wrap">
  <nav class="s2s-nav">
    <span>SENSE-TO-SILICON · HAND-WRITTEN FIRST-PRINCIPLES PORTAL</span>
    <div><a href="whitepaper.html">Whitepaper</a><a href="deck.html">Keynote Deck</a></div>
  </nav>
  <header class="s2s-hero">
    <div class="s2s-hero-grid">
      <div>
        <div class="s2s-kicker">SINGLE SOURCE OF TRUTH · CONTENT/FIRST-PRINCIPLES-CANONICAL.MD</div>
        <h1>{html.escape(doc_title)}</h1>
        <p class="s2s-sub"><em>{html.escape(primer.get("sub", ""))}</em></p>
        <div class="s2s-actions">
          <a class="s2s-btn s2s-btn-primary" href="whitepaper.html">Read Full Whitepaper</a>
          <a class="s2s-btn s2s-btn-dark" href="deck.html">Open Keynote Deck (N = Notes)</a>
          <a class="s2s-btn s2s-btn-soft" href="../content/first-principles-canonical.md">Canonical .md</a>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:12px;">
          <span class="vz-res vz-res-meets"><i></i>Audited Plain English</span>
          <span class="vz-res vz-res-unknown"><i></i>draft_awaiting_meaning_review</span>
        </div>
      </div>
      {hero_isometric_svg(doc_title, len(sections), len(labs))}
    </div>
  </header>
  {dark_espresso_act_band(sections, labs)}
  <section class="s2s-primer">
    <div class="s2s-kicker">START HERE · ZERO-BACKGROUND ORIENTATION</div>
    <h2>{html.escape(primer.get("head", ""))}</h2>
    {primer_prose}
    {mechanism_flow_html(sections)}
  </section>
  {plates_block}
  {build_lab_scorecard_figure(labs)}
  <section style="margin-top:28px;">
    <div class="s2s-kicker">ALL HAND-WRITTEN CHAPTERS · 2.5D LIMIT ICONS &amp; DEEP WHY-QUESTIONS</div>
    <div class="s2s-mod-grid">{"".join(chapter_cards)}</div>
  </section>
  <footer>Rendered directly from hand-written content/first-principles-canonical.md using official Sense-to-Silicon (s2s) tokens, 2.5D isometric icons, flow diagrams, and self-hosted Fraunces, Inter Tight, and JetBrains Mono fonts.</footer>
</div>
</body>
</html>"""
    (SITE_DIR / "index.html").write_text(out, encoding="utf-8")


def render_whitepaper(doc_title, doc_meta, sections, plates, labs):
    plate_cards = [
        f'<figure class="s2s-plate"><img src="{html.escape(p)}" alt="Architectural Plate {idx}" loading="eager"/>'
        f'<figcaption>Plate 0{idx} · Architectural mechanism overview (text-free 2.5D schematic)</figcaption></figure>'
        for idx, p in enumerate(plates, 1)
    ]
    plate_html = f'<section class="s2s-plates-grid">{"".join(plate_cards)}</section>' if plate_cards else ""

    sec_blocks = []
    for s in sections:
        f = s["fields"]
        ico = icon_for_section(s)
        prose = "".join(f"<p class='s2s-prose'>{html.escape(p)}</p>" for p in s["paragraphs"])
        sec_blocks.append(
            f'<article class="s2s-chapter" id="sec-{s["num"]}">'
            f'<div class="s2s-ch-head"><div class="s2s-ch-icon">{ico}</div><div>'
            f'<div class="s2s-kicker">CHAPTER {s["num"]} · HAND-WRITTEN FIRST PRINCIPLES</div>'
            f'<h2>{html.escape(s["head"])}</h2></div></div>'
            f'<p class="s2s-sub"><em>{html.escape(s["sub"])}</em></p>'
            f'<div class="s2s-why-box"><span class="s2s-why-label">DEEP WHY-QUESTION</span><p>{html.escape(f.get("Why-Question", ""))}</p></div>'
            f'<div class="s2s-essay">{prose}</div>'
            f'<div class="s2s-grid-2">'
            f'<div class="s2s-card"><h3>What Happens</h3><p>{html.escape(f.get("What happens", ""))}</p></div>'
            f'<div class="s2s-card"><h3>Why It Works</h3><p>{html.escape(f.get("Why it works", ""))}</p></div>'
            f'<div class="s2s-card s2s-card-rust"><h3>Why It Breaks</h3><p>{html.escape(f.get("Why it breaks", ""))}</p></div>'
            f'<div class="s2s-card"><h3>How To Prove It Wrong</h3><p>{html.escape(f.get("How to prove it wrong", ""))}</p></div>'
            f'</div>'
            f'<div class="s2s-proof"><strong>Verified Proof:</strong> {html.escape(f.get("Verified proof", ""))}</div>'
            f'<div class="s2s-takeaway"><strong>Takeaway:</strong> {html.escape(f.get("Takeaway", ""))}</div>'
            f'</article>'
        )

    out = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{html.escape(doc_title)} — Sense-to-Silicon Whitepaper</title>
<link rel="stylesheet" href="s2s/kit/s2s-tokens.css"/>
<style>
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--p2c-page,#f4ede1); color:var(--p2c-ink,#211a16); font-family:"Inter Tight",system-ui,sans-serif; line-height:1.62; overflow-x:hidden; }}
  .s2s-wrap {{ max-width:980px; margin:0 auto; padding:36px 24px 64px; }}
  .s2s-topbar {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; padding-bottom:16px; border-bottom:1px solid var(--p2c-line,#dccfba); font-family:"JetBrains Mono",monospace; font-size:12px; color:var(--p2c-mute,#54493f); }}
  .s2s-topbar a {{ color:var(--p2c-rust,#9b4019); text-decoration:none; font-weight:500; }}
  .s2s-hero {{ padding:28px 0 22px; border-bottom:2px solid var(--p2c-esp,#3a2e26); }}
  .s2s-hero h1 {{ font-family:"Fraunces",Georgia,serif; font-weight:400; font-size:clamp(28px,4.2vw,42px); line-height:1.12; margin:10px 0 12px; color:var(--p2c-esp,#3a2e26); }}
  .s2s-kicker {{ font-family:"JetBrains Mono",monospace; font-size:11px; letter-spacing:0.08em; text-transform:uppercase; color:var(--p2c-rust,#9b4019); font-weight:500; }}
  .s2s-sub {{ font-family:"Fraunces",Georgia,serif; font-size:18px; color:var(--p2c-mute,#54493f); margin:8px 0 16px; line-height:1.42; }}
  .s2s-plates-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:16px; margin:24px 0; }}
  .s2s-plate {{ margin:0; background:var(--p2c-paper,#fbf8f2); border:1px solid var(--p2c-line,#dccfba); border-radius:8px; padding:10px; }}
  .s2s-plate img {{ width:100%; height:170px; object-fit:cover; border-radius:4px; display:block; }}
  .s2s-plate figcaption {{ font-size:12px; color:var(--p2c-mute,#54493f); margin-top:8px; }}
  .s2s-chapter {{ background:var(--p2c-paper,#fbf8f2); border:1px solid var(--p2c-line,#dccfba); border-radius:10px; padding:26px 28px; margin:24px 0; }}
  .s2s-chapter h2 {{ font-family:"Fraunces",Georgia,serif; font-weight:400; font-size:24px; line-height:1.2; margin:4px 0 6px; color:var(--p2c-esp,#3a2e26); }}
  .s2s-why-box {{ background:var(--p2c-sand,#ece4d5); border-left:4px solid var(--p2c-rust,#9b4019); padding:12px 16px; border-radius:0 6px 6px 0; margin:14px 0 16px; }}
  .s2s-why-label {{ display:block; font-family:"JetBrains Mono",monospace; font-size:10px; color:var(--p2c-rust,#9b4019); letter-spacing:0.08em; margin-bottom:4px; }}
  .s2s-why-box p {{ margin:0; font-family:"Fraunces",Georgia,serif; font-size:17px; color:var(--p2c-esp,#3a2e26); }}
  .s2s-essay {{ margin:0 0 18px; }}
  .s2s-prose {{ font-size:16px; line-height:1.68; color:var(--p2c-ink,#211a16); margin:0 0 12px; }}
  .s2s-grid-2 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:12px; }}
  .s2s-card {{ background:var(--p2c-page,#f4ede1); border:1px solid var(--p2c-line,#dccfba); border-radius:8px; padding:13px 15px; }}
  .s2s-card-rust {{ border-left:3px solid var(--p2c-rust,#9b4019); background:var(--p2c-tint,#f5e6d3); }}
  .s2s-card h3 {{ margin:0 0 6px; font-family:"JetBrains Mono",monospace; font-size:11px; text-transform:uppercase; letter-spacing:0.06em; color:var(--p2c-esp,#3a2e26); }}
  .s2s-card p {{ margin:0; font-size:14px; color:var(--p2c-ink,#211a16); }}
  .s2s-proof {{ margin-top:14px; padding:10px 14px; background:var(--p2c-sand,#ece4d5); border-radius:6px; font-size:13.5px; color:var(--p2c-esp,#3a2e26); }}
  .s2s-takeaway {{ margin-top:10px; padding:11px 14px; background:var(--p2c-esp,#3a2e26); color:var(--p2c-paper,#fbf8f2); border-radius:6px; font-size:14px; }}
  .s2s-takeaway strong {{ color:var(--p2c-peach,#e3b98f); }}
  footer {{ margin-top:40px; padding-top:16px; border-top:1px solid var(--p2c-line,#dccfba); font-family:"JetBrains Mono",monospace; font-size:11px; color:var(--p2c-mute,#54493f); }}
  @media print {{ body {{ background:#ffffff; }} .s2s-chapter {{ break-inside:avoid; }} }}
  {S2S_VISUAL_CSS}
</style>
</head>
<body>
<div class="s2s-wrap">
  <nav class="s2s-topbar">
    <span>SENSE-TO-SILICON · HAND-WRITTEN FIRST-PRINCIPLES WHITEPAPER</span>
    <span><a href="index.html">Course Home</a> · <a href="deck.html">Keynote Deck</a></span>
  </nav>
  <header class="s2s-hero">
    <div class="s2s-hero-grid">
      <div>
        <div class="s2s-kicker">SINGLE SOURCE OF TRUTH · CONTENT/FIRST-PRINCIPLES-CANONICAL.MD</div>
        <h1>{html.escape(doc_title)}</h1>
        <p class="s2s-sub"><em>Plain-English first-principles narrative written for zero prior background, grounded in verified measurements.</em></p>
        <div style="display:flex;flex-wrap:wrap;gap:12px;">
          <span class="vz-res vz-res-meets"><i></i>{len(sections)} Chapters</span>
          <span class="vz-res vz-res-unknown"><i></i>claims_allowed: false</span>
        </div>
      </div>
      {hero_isometric_svg(doc_title, len(sections), len(labs))}
    </div>
  </header>
  {dark_espresso_act_band(sections, labs)}
  {mechanism_flow_html(sections)}
  {plate_html}
  {build_lab_scorecard_figure(labs)}
  {"".join(sec_blocks)}
  <footer>Rendered directly from hand-written content/first-principles-canonical.md using official Sense-to-Silicon (s2s) tokens, 2.5D isometric icons, flow diagrams, and self-hosted Fraunces, Inter Tight, and JetBrains Mono fonts.</footer>
</div>
</body>
</html>"""
    (SITE_DIR / "whitepaper.html").write_text(out, encoding="utf-8")


def render_deck(doc_title, doc_meta, sections, plates, labs):
    slides = []
    cover_vis = f'<img src="{html.escape(plates[0])}" alt="Cover Plate" class="s2s-cover-img"/>' if plates else hero_isometric_svg(doc_title, len(sections), len(labs))
    slides.append(
        f'<section class="slide active" data-title="Cover">'
        f'<div class="slide-kicker">SENSE-TO-SILICON CONFERENCE DECK · HAND-WRITTEN CANONICAL SOURCE</div>'
        f'<div class="s2s-hero-grid"><div>'
        f'<h1 class="cover-title">{html.escape(doc_title)}</h1>'
        f'<p class="slide-sub"><em>{html.escape(sections[0]["sub"] if sections else "")}</em></p>'
        f'<div style="display:flex;flex-wrap:wrap;gap:12px;margin-bottom:12px;">'
        f'<span class="vz-res vz-res-meets"><i></i>{len(sections)} Chapters</span>'
        f'<span class="vz-res vz-res-unknown"><i></i>draft_awaiting_meaning_review</span></div>'
        f'</div><div>{hero_isometric_svg(doc_title, len(sections), len(labs))}</div></div>'
        f'{cover_vis if plates else ""}'
        f'<div class="slide-footer-bar">Sense-to-Silicon Design Kit · Zero Green · Press Arrow Keys to Navigate · Press N for Presenter Notes</div>'
        f'</section>'
    )
    for s in sections:
        f = s["fields"]
        ico = icon_for_section(s)
        note = f.get("Speaker note", "")
        slides.append(
            f'<section class="slide" data-title="{html.escape(s["head"])}">'
            f'<div class="s2s-ch-head"><div class="s2s-ch-icon">{ico}</div><div>'
            f'<div class="slide-kicker">MODULE {s["num"]} OF {len(sections):02d} · DEEP FIRST PRINCIPLES</div>'
            f'<h2>{html.escape(s["head"])}</h2></div></div>'
            f'<p class="slide-sub"><em>{html.escape(s["sub"])}</em></p>'
            f'<div class="why-strip"><span class="why-tag">WHY-QUESTION</span> {html.escape(f.get("Why-Question", ""))}</div>'
            f'<div class="slide-grid">'
            f'<div class="s-box"><h3>What Happens</h3><p>{html.escape(f.get("What happens", ""))}</p></div>'
            f'<div class="s-box"><h3>Why It Works</h3><p>{html.escape(f.get("Why it works", ""))}</p></div>'
            f'<div class="s-box s-box-rust"><h3>Why It Breaks</h3><p>{html.escape(f.get("Why it breaks", ""))}</p></div>'
            f'<div class="s-box"><h3>Disproof Test</h3><p>{html.escape(f.get("How to prove it wrong", ""))}</p></div>'
            f'</div>'
            f'<div class="slide-proof"><strong>Verified Proof:</strong> {html.escape(f.get("Verified proof", ""))}</div>'
            f'<div class="slide-takeaway"><strong>Takeaway:</strong> {html.escape(f.get("Takeaway", ""))}</div>'
            f'<div class="speaker-note"><strong>Presenter Note:</strong> {html.escape(note)}</div>'
            f'</section>'
        )
    slides.append(
        f'<section class="slide" data-title="Quantitative Verification Summary">'
        f'<div class="slide-kicker">SENSE-TO-SILICON QUANTITATIVE EVIDENCE · FLOW &amp; SCORECARD</div>'
        f'<h2>Every Claim Connects to One Physical Limit and One Repeatable Check</h2>'
        f'{mechanism_flow_html(sections)}'
        f'{build_lab_scorecard_figure(labs)}'
        f'<div class="slide-takeaway"><strong>Takeaway:</strong> Measure the limiting physical bottleneck first—then verify every gain on unseen tests.</div>'
        f'</section>'
    )
    out = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{html.escape(doc_title)} — Sense-to-Silicon Keynote Deck</title>
<link rel="stylesheet" href="s2s/kit/s2s-tokens.css"/>
<style>
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--p2c-page,#f4ede1); color:var(--p2c-ink,#211a16); font-family:"Inter Tight",system-ui,sans-serif; overflow-x:hidden; }}
  .deck-bar {{ display:flex; justify-content:space-between; align-items:center; gap:12px; padding:12px 24px; background:var(--p2c-esp,#3a2e26); color:var(--p2c-paper,#fbf8f2); font-family:"JetBrains Mono",monospace; font-size:12px; }}
  .deck-bar a, .deck-bar button {{ background:var(--p2c-rust,#9b4019); color:#fbf8f2; border:none; border-radius:4px; padding:6px 12px; font-family:"JetBrains Mono",monospace; font-size:11px; cursor:pointer; text-decoration:none; }}
  .deck-stage {{ max-width:1120px; margin:20px auto; padding:0 20px 40px; }}
  .slide {{ display:none; background:var(--p2c-paper,#fbf8f2); border:1px solid var(--p2c-line,#dccfba); border-radius:10px; padding:28px 32px; min-height:610px; box-shadow:0 10px 28px rgba(58,46,38,0.08); }}
  .slide.active {{ display:block; }}
  .slide-kicker {{ font-family:"JetBrains Mono",monospace; font-size:11px; letter-spacing:0.08em; color:var(--p2c-rust,#9b4019); margin-bottom:6px; }}
  .cover-title {{ font-family:"Fraunces",Georgia,serif; font-weight:400; font-size:clamp(28px,3.8vw,44px); line-height:1.12; margin:8px 0 12px; color:var(--p2c-esp,#3a2e26); }}
  .slide h2 {{ font-family:"Fraunces",Georgia,serif; font-weight:400; font-size:clamp(21px,2.6vw,30px); line-height:1.18; margin:4px 0 6px; color:var(--p2c-esp,#3a2e26); }}
  .slide-sub {{ font-family:"Fraunces",Georgia,serif; font-size:16.5px; color:var(--p2c-mute,#54493f); margin:6px 0 14px; }}
  .s2s-cover-img {{ width:100%; max-height:240px; object-fit:cover; border-radius:8px; border:1px solid var(--p2c-line,#dccfba); margin:12px 0; }}
  .why-strip {{ background:var(--p2c-sand,#ece4d5); border-left:4px solid var(--p2c-rust,#9b4019); padding:10px 14px; border-radius:0 6px 6px 0; margin-bottom:14px; font-family:"Fraunces",Georgia,serif; font-size:16px; color:var(--p2c-esp,#3a2e26); }}
  .why-tag {{ font-family:"JetBrains Mono",monospace; font-size:10px; color:var(--p2c-rust,#9b4019); margin-right:8px; font-weight:500; }}
  .slide-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:12px; }}
  .s-box {{ background:var(--p2c-page,#f4ede1); border:1px solid var(--p2c-line,#dccfba); border-radius:8px; padding:12px 14px; }}
  .s-box-rust {{ border-left:3px solid var(--p2c-rust,#9b4019); background:var(--p2c-tint,#f5e6d3); }}
  .s-box h3 {{ margin:0 0 5px; font-family:"JetBrains Mono",monospace; font-size:11px; text-transform:uppercase; color:var(--p2c-esp,#3a2e26); }}
  .s-box p {{ margin:0; font-size:14px; line-height:1.45; }}
  .slide-proof {{ margin-top:12px; padding:9px 14px; background:var(--p2c-sand,#ece4d5); border-radius:6px; font-size:13px; color:var(--p2c-esp,#3a2e26); }}
  .slide-takeaway, .slide-footer-bar {{ margin-top:10px; padding:10px 14px; background:var(--p2c-esp,#3a2e26); color:var(--p2c-paper,#fbf8f2); border-radius:6px; font-size:13.5px; }}
  .slide-takeaway strong {{ color:var(--p2c-peach,#e3b98f); }}
  .speaker-note {{ display:none; margin-top:10px; padding:10px 14px; border:1px dashed var(--p2c-rust,#9b4019); border-radius:6px; font-size:13px; color:var(--p2c-mute,#54493f); background:var(--p2c-page,#f4ede1); }}
  body.show-notes .speaker-note {{ display:block; }}
  @media print {{ .deck-bar {{ display:none; }} .slide {{ display:block !important; page-break-after:always; box-shadow:none; margin-bottom:16px; }} }}
  {S2S_VISUAL_CSS}
</style>
</head>
<body>
<div class="deck-bar">
  <span id="counter">Slide 1 / {len(slides)}</span>
  <div style="display:flex;gap:8px;flex-wrap:wrap;">
    <button onclick="go(-1)">Prev</button>
    <button onclick="go(1)">Next</button>
    <button onclick="document.body.classList.toggle('show-notes')">Notes (N)</button>
    <a href="whitepaper.html">Whitepaper</a>
    <a href="index.html">Home</a>
  </div>
</div>
<main class="deck-stage">{"".join(slides)}</main>
<script>
  const slides = Array.from(document.querySelectorAll('.slide'));
  let cur = 0;
  function show(i) {{
    cur = Math.max(0, Math.min(slides.length - 1, i));
    slides.forEach((s, idx) => s.classList.toggle('active', idx === cur));
    document.getElementById('counter').textContent = 'Slide ' + (cur + 1) + ' / ' + slides.length;
  }}
  function go(d) {{ show(cur + d); }}
  document.addEventListener('keydown', e => {{
    if (e.key === 'ArrowRight' || e.key === ' ') {{ e.preventDefault(); go(1); }}
    if (e.key === 'ArrowLeft') {{ e.preventDefault(); go(-1); }}
    if (e.key === 'n' || e.key === 'N') {{ document.body.classList.toggle('show-notes'); }}
  }});
</script>
</body>
</html>"""
    (SITE_DIR / "deck.html").write_text(out, encoding="utf-8")


def render_derived_markdown(doc_title, doc_meta, sections):
    wp_dir = REPO_DIR / "whitepaper"
    sl_dir = REPO_DIR / "slides"
    wp_dir.mkdir(parents=True, exist_ok=True)
    sl_dir.mkdir(parents=True, exist_ok=True)
    notice = "<!-- FORMATTED DIRECTLY FROM HAND-WRITTEN content/first-principles-canonical.md -->"
    wp_lines = [notice, f"# {doc_title} — Whitepaper", "", f"> {doc_meta}", "", "---", ""]
    for s in sections:
        f = s["fields"]
        wp_lines.extend([f"## {s['num']} · {s['head']}", "", f"*{s['sub']}*", "", f"**Deep Why-Question:** {f.get('Why-Question', '')}", ""])
        for p in s["paragraphs"]:
            wp_lines.extend([p, ""])
        wp_lines.extend([
            f"- **What happens:** {f.get('What happens', '')}",
            f"- **Why it works:** {f.get('Why it works', '')}",
            f"- **Why it breaks:** {f.get('Why it breaks', '')}",
            f"- **How to prove it wrong:** {f.get('How to prove it wrong', '')}",
            f"- **Verified proof:** {f.get('Verified proof', '')}",
            f"- **Takeaway:** {f.get('Takeaway', '')}",
            "",
        ])
    (wp_dir / f"{SLUG}-whitepaper.md").write_text("\n".join(wp_lines), encoding="utf-8")

    sl_lines = [notice, f"# {doc_title} — Keynote Slide Deck", "", f"> {doc_meta}", "", "---", "", f"## Slide 01 · {doc_title}", "", f"*{sections[0]['sub'] if sections else ''}*", "", f"<!-- Speaker Notes: {sections[0]['fields'].get('Speaker note', '') if sections else ''} -->", ""]
    for idx, s in enumerate(sections, 2):
        f = s["fields"]
        sl_lines.extend([
            "---", "", f"## Slide {idx:02d} · {s['head']}", "", f"*{s['sub']}*", "", f"**Why-Question:** {f.get('Why-Question', '')}", "",
            f"- **What happens:** {f.get('What happens', '')}", f"- **Why it works:** {f.get('Why it works', '')}",
            f"- **Why it breaks:** {f.get('Why it breaks', '')}", f"- **Disproof test:** {f.get('How to prove it wrong', '')}",
            f"- **Verified proof:** {f.get('Verified proof', '')}", f"- **Takeaway:** {f.get('Takeaway', '')}", "",
            f"<!-- Speaker Notes: {f.get('Speaker note', '')} -->", "",
        ])
    (sl_dir / f"{SLUG}-keynote-deck.md").write_text("\n".join(sl_lines), encoding="utf-8")


def main():
    doc_title, doc_meta, sections = parse_canonical_md(MD_PATH)
    labs = []
    if LABS_PATH.exists():
        ld = json.load(open(LABS_PATH, encoding="utf-8"))
        labs = ld.get("labs", []) if isinstance(ld, dict) else (ld if isinstance(ld, list) else [])
    plates = find_plates()
    render_landing_page(doc_title, doc_meta, sections, plates, labs)
    render_whitepaper(doc_title, doc_meta, sections, plates, labs)
    render_deck(doc_title, doc_meta, sections, plates, labs)
    render_derived_markdown(doc_title, doc_meta, sections)
    print(f"[{REPO_DIR.name}] Rendered S2S visual kit (2.5D icons, flows, charts, dark act band) across index, whitepaper, and deck")


if __name__ == "__main__":
    main()
