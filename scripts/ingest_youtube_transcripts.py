#!/usr/bin/env python3
"""Ingest all 19 Fall 2026 MIT 6.5940 YouTube transcripts & write complete raw-material/source-manifest.json."""
from __future__ import annotations

import hashlib
import html as html_lib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw-material"
PLAYLIST_URL = "https://www.youtube.com/playlist?list=PLH7PIPKvCm38"
COURSE_URL = "https://hanlab.mit.edu/courses/2026-fall-65940"

LECTURES = [
    (1, "Introduction", "Lec01-Introduction.pdf", "tY75czj43_4"),
    (2, "Basics of Neural Networks", "Lec02-Basics-of-Neural-Networks.pdf", "CzGTQseaM38"),
    (3, "Pruning and Sparsity (Part I)", "Lec03-Pruning-I.pdf", "IlPSXPrchrM"),
    (4, "Pruning and Sparsity (Part II)", "Lec04-Pruning-II.pdf", "y-WU7PVj0cg"),
    (5, "Quantization (Part I)", "Lec05-Quantization-I.pdf", "Qg_3N8pdK9s"),
    (6, "Quantization (Part II)", "Lec06-Quantization-II.pdf", "lPKZZyQxQXY"),
    (7, "Neural Architecture Search (Part I)", "Lec07-Neural-Architecture-Search-I.pdf", "47nNIPj3B98"),
    (8, "Neural Architecture Search (Part II)", "Lec08-Neural-Architecture-Search-II.pdf", "vQ6YFJ2FlM4"),
    (9, "Knowledge Distillation", "Lec09-Knowledge-Distillation.pdf", "JIPaWplqj_A"),
    (10, "MCUNet: TinyML on Microcontrollers", "Lec10-MCUNet.pdf", "vyd1bFxPjL8"),
    (11, "TinyEngine and Parallel Processing", "Lec11-TinyEngine.pdf", "EHsWS2OYk0g"),
    (12, "Transformer and LLM", "Lec12-Transformers-and-LLM.pdf", "q0WQyW1inqk"),
    (13, "LLM Quantization and Deployment", "Lec13-LLM-Deployment.pdf", "8TbTEyeQd8I"),
    (14, "LLM Post-Training", "Lec14-LLM-Post-training.pdf", "hd2vvVN4EO8"),
    (15, "Long-Context LLM", "Lec15-Long-Context-LLM.pdf", "_sHTMuOQY5A"),
    (16, "Vision Transformer", "Lec16-Vision-Transformers.pdf", "6nVaH8cZDqU"),
    (17, "Diffusion Model (Part I)", "Lec17-Diffusion-Models-I.pdf", "Vpztdp3O0cg"),
    (18, "Diffusion Model (Part II)", "Lec18-Diffusion-Models-II.pdf", "211AhMi_Yds"),
    (19, "Distributed Training (Part I)", "Lec19-Distributed-Training-I.pdf", "pU6l6sDQ_SA"),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_vtt(vtt_text: str) -> str:
    lines = []
    prev = ""
    for raw in vtt_text.splitlines():
        s = raw.strip()
        if not s or s.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")):
            continue
        if "-->" in s or re.fullmatch(r"\d+", s):
            continue
        s = re.sub(r"<[^>]+>", "", s)
        s = html_lib.unescape(s).strip()
        if not s or s == prev:
            continue
        lines.append(s)
        prev = s
    return "\n".join(lines) + "\n"


def main() -> int:
    vtt_dir = RAW / "youtube" / "vtt"
    clean_dir = RAW / "youtube" / "clean"
    meta_dir = RAW / "youtube" / "metadata"
    for d in (vtt_dir, clean_dir, meta_dir):
        d.mkdir(parents=True, exist_ok=True)

    cmd = [
        "yt-dlp",
        "--ignore-errors",
        "--no-warnings",
        "--skip-download",
        "--write-auto-sub",
        "--write-sub",
        "--sub-lang", "en",
        "--sub-format", "vtt",
        "--write-info-json",
        "--socket-timeout", "15",
        "-o", str(vtt_dir / "%(id)s.%(ext)s"),
        PLAYLIST_URL,
    ]
    print("Running yt-dlp on", PLAYLIST_URL)
    subprocess.run(cmd, check=False, timeout=240)

    yt_by_id: dict[str, dict] = {}
    for info_path in sorted(vtt_dir.glob("*.info.json")):
        info = json.loads(info_path.read_text(encoding="utf-8"))
        vid = info.get("id", info_path.name.split(".")[0])
        compact = {
            "id": vid,
            "title": info.get("title", ""),
            "upload_date": info.get("upload_date", ""),
            "duration": info.get("duration", 0),
            "webpage_url": info.get("webpage_url", f"https://www.youtube.com/watch?v={vid}"),
        }
        (meta_dir / f"{vid}.json").write_text(json.dumps(compact, indent=2) + "\n", encoding="utf-8")
        info_path.unlink()

        vtts = list(vtt_dir.glob(f"{vid}*.vtt"))
        if vtts:
            cleaned = clean_vtt(vtts[0].read_text(encoding="utf-8", errors="ignore"))
            clean_out = clean_dir / f"{vid}.txt"
            clean_out.write_text(cleaned, encoding="utf-8")
            compact["vtt_path"] = str(vtts[0].relative_to(ROOT))
            compact["clean_transcript_path"] = str(clean_out.relative_to(ROOT))
            compact["clean_transcript_sha256"] = sha256_file(clean_out)
            compact["word_count"] = len(cleaned.split())
        yt_by_id[vid] = compact

    manifest_lectures = []
    for num, title, pdf_name, vid in LECTURES:
        txt_path = RAW / "slides" / "text" / f"lec-{num:02d}.txt"
        pdf_path = RAW / "slides" / "pdfs" / pdf_name
        slide_info = {
            "pdf_name": pdf_name,
            "pdf_sha256": sha256_file(pdf_path) if pdf_path.exists() else None,
            "text_path": str(txt_path.relative_to(ROOT)) if txt_path.exists() else None,
            "text_sha256": sha256_file(txt_path) if txt_path.exists() else None,
        }
        # Match YouTube record by title lecture number or fallback vid
        matched = yt_by_id.get(vid)
        if not matched:
            for rec in yt_by_id.values():
                if re.search(rf"\bLecture\s+{num}\b", rec.get("title", ""), re.I):
                    matched = rec
                    break
        manifest_lectures.append({
            "lecture_number": num,
            "title": title,
            "slide": slide_info,
            "video": matched or {"id": vid, "webpage_url": f"https://www.youtube.com/watch?v={vid}", "status": "metadata_pending"},
        })

    manifest = {
        "course": "MIT 6.5940: TinyML and Efficient AI Computing (Fall 2026)",
        "course_url": COURSE_URL,
        "playlist_url": PLAYLIST_URL,
        "lecture_count": len(manifest_lectures),
        "transcripts_ingested": sum(1 for r in yt_by_id.values() if r.get("clean_transcript_path")),
        "slides_ingested": sum(1 for l in manifest_lectures if l["slide"]["text_path"]),
        "lectures": manifest_lectures,
    }
    out = RAW / "source-manifest.json"
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out}: {manifest['slides_ingested']}/19 slides, {manifest['transcripts_ingested']}/19 transcripts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
