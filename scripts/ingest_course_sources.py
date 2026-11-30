#!/usr/bin/env python3
"""Ingest MIT 6.5940 (Fall 2026) official slides, YouTube transcripts, and lab metadata with SHA-256 provenance."""
from __future__ import annotations

import hashlib
import html as html_lib
import json
import re
import subprocess
import urllib.request
import zipfile
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw-material"
COURSE_URL = "https://hanlab.mit.edu/courses/2026-fall-65940"
PLAYLIST_URL = "https://www.youtube.com/playlist?list=PLH7PIPKvCm38"

LECTURE_CATALOG = [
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


def fetch_course_links() -> tuple[dict[str, str], dict[str, str]]:
    req = urllib.request.Request(COURSE_URL, headers={"User-Agent": "Mozilla/5.0"})
    page = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
    raw_links = sorted(set(re.findall(r'href="(https?://[^"]+)"', page)))
    slide_urls: dict[str, str] = {}
    lab_urls: dict[str, str] = {}
    for link in raw_links:
        clean = html_lib.unescape(link)
        if "dropbox.com" in clean and ".pdf" in clean:
            m = re.search(r"/([^/?]+\.pdf)", clean)
            if m:
                dl_url = re.sub(r"dl=0", "dl=1", clean)
                slide_urls[m.group(1)] = dl_url
        elif "lab1_gpu_basics.zip" in clean:
            lab_urls["lab1_gpu_basics_zip"] = re.sub(r"dl=0", "dl=1", clean)
        elif "colab.research.google.com/drive/" in clean:
            lab_urls.setdefault("colab_links", [])
            lab_urls["colab_links"].append(clean)
        elif "drive.google.com/drive/folders/" in clean:
            lab_urls["project_ideas_folder"] = clean
    return slide_urls, lab_urls


def download_file(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 1000:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp, dest.open("wb") as out:
        out.write(resp.read())


import logging
logging.getLogger("pypdf").setLevel(logging.ERROR)


def extract_pdf_text(pdf_path: Path, txt_path: Path) -> int:
    reader = PdfReader(str(pdf_path))
    if txt_path.exists() and txt_path.stat().st_size > 1000:
        return len(reader.pages)
    parts = []
    for idx, page in enumerate(reader.pages, 1):
        txt = (page.extract_text() or "").strip()
        if txt:
            parts.append(f"--- Slide {idx} ---\n{txt}")
    txt_path.parent.mkdir(parents=True, exist_ok=True)
    txt_path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    return len(reader.pages)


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


def ingest_youtube_playlist() -> dict[str, dict]:
    yt_dir = RAW / "youtube"
    vtt_dir = yt_dir / "vtt"
    clean_dir = yt_dir / "clean"
    meta_dir = yt_dir / "metadata"
    for d in (vtt_dir, clean_dir, meta_dir):
        d.mkdir(parents=True, exist_ok=True)

    cmd = [
        "yt-dlp",
        "--ignore-errors",
        "--skip-download",
        "--write-auto-sub",
        "--write-sub",
        "--sub-lang", "en",
        "--sub-format", "vtt",
        "--write-info-json",
        "-o", str(vtt_dir / "%(id)s.%(ext)s"),
        PLAYLIST_URL,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        print("yt-dlp stderr (partial/warning):", proc.stderr[:800])

    by_id: dict[str, dict] = {}
    for info_path in sorted(vtt_dir.glob("*.info.json")):
        info = json.loads(info_path.read_text(encoding="utf-8"))
        vid = info.get("id", info_path.name.split(".")[0])
        compact_meta = {
            "id": vid,
            "title": info.get("title", ""),
            "upload_date": info.get("upload_date", ""),
            "duration": info.get("duration", 0),
            "webpage_url": info.get("webpage_url", f"https://www.youtube.com/watch?v={vid}"),
        }
        meta_out = meta_dir / f"{vid}.json"
        meta_out.write_text(json.dumps(compact_meta, indent=2) + "\n", encoding="utf-8")
        info_path.unlink()

        vtt_candidates = list(vtt_dir.glob(f"{vid}*.vtt"))
        vtt_rel = None
        clean_rel = None
        clean_sha = None
        word_count = 0
        if vtt_candidates:
            vtt_path = vtt_candidates[0]
            cleaned = clean_vtt(vtt_path.read_text(encoding="utf-8", errors="ignore"))
            clean_out = clean_dir / f"{vid}.txt"
            clean_out.write_text(cleaned, encoding="utf-8")
            vtt_rel = str(vtt_path.relative_to(ROOT))
            clean_rel = str(clean_out.relative_to(ROOT))
            clean_sha = sha256_file(clean_out)
            word_count = len(cleaned.split())
        by_id[vid] = {
            **compact_meta,
            "vtt_path": vtt_rel,
            "clean_transcript_path": clean_rel,
            "clean_transcript_sha256": clean_sha,
            "word_count": word_count,
        }
    return by_id


def main() -> int:
    print("1. Fetching official course links from", COURSE_URL)
    slide_urls, lab_urls = fetch_course_links()
    print(f"   Found {len(slide_urls)} slide PDFs and lab links.")

    print("2. Downloading and extracting 19 slide PDFs...")
    manifest_lectures = []
    for num, title, pdf_name, fallback_vid in LECTURE_CATALOG:
        url = slide_urls.get(pdf_name)
        pdf_path = RAW / "slides" / "pdfs" / pdf_name
        txt_path = RAW / "slides" / "text" / f"lec-{num:02d}.txt"
        slide_rec = {"pdf_name": pdf_name, "url": url, "pages": 0, "pdf_sha256": None, "text_path": None, "text_sha256": None}
        if url:
            try:
                download_file(url, pdf_path)
                pages = extract_pdf_text(pdf_path, txt_path)
                slide_rec.update({
                    "pages": pages,
                    "pdf_sha256": sha256_file(pdf_path),
                    "text_path": str(txt_path.relative_to(ROOT)),
                    "text_sha256": sha256_file(txt_path),
                })
                print(f"   Lec {num:02d}: {pdf_name} ({pages} pages)")
            except Exception as e:
                print(f"   WARN Lec {num:02d} slide failed: {e}")
        manifest_lectures.append({
            "lecture_number": num,
            "title": title,
            "slide": slide_rec,
            "fallback_video_id": fallback_vid,
        })

    print("3. Downloading Lab 1 zip and writing labs manifest...")
    lab1_zip = RAW / "labs" / "lab1_gpu_basics.zip"
    lab1_info = {"url": lab_urls.get("lab1_gpu_basics_zip"), "sha256": None, "readme_path": None}
    if lab1_info["url"]:
        try:
            download_file(lab1_info["url"], lab1_zip)
            lab1_info["sha256"] = sha256_file(lab1_zip)
            with zipfile.ZipFile(lab1_zip) as zf:
                for member in zf.namelist():
                    if member.lower().endswith("readme.md"):
                        out_readme = RAW / "labs" / "lab1_gpu_basics_README.md"
                        out_readme.write_bytes(zf.read(member))
                        lab1_info["readme_path"] = str(out_readme.relative_to(ROOT))
                        lab1_info["readme_sha256"] = sha256_file(out_readme)
                        break
            print("   Lab 1 zip downloaded & README extracted.")
        except Exception as e:
            print("   WARN Lab 1 zip failed:", e)

    labs_manifest = {
        "course_url": COURSE_URL,
        "labs": [
            {"lab": 0, "title": "PyTorch Tutorial (VGG-11 on CIFAR-10)", "type": "colab"},
            {"lab": 1, "title": "GPU Basics (Roofline, Profiling, CUDA Graphs, FlashAttention)", "artifact": lab1_info},
            {"lab": 2, "title": "Pruning", "type": "colab"},
            {"lab": 3, "title": "Neural Architecture Search (MCUNet / VWW)", "type": "colab"},
            {"lab": 4, "title": "Quantization (OPT-1.3B)", "type": "colab"},
            {"lab": 5, "title": "LLM Deployment on Laptop", "status": "handout_tba"},
        ],
        "official_colab_links": lab_urls.get("colab_links", []),
        "project_ideas_folder": lab_urls.get("project_ideas_folder"),
    }
    (RAW / "labs" / "labs-manifest.json").write_text(json.dumps(labs_manifest, indent=2) + "\n", encoding="utf-8")

    print("4. Ingesting YouTube playlist transcripts via yt-dlp...")
    yt_by_id = ingest_youtube_playlist()
    print(f"   Ingested {len(yt_by_id)} YouTube videos from playlist.")

    # Match videos to lectures by lecture number in title or fallback_video_id
    for lec in manifest_lectures:
        num = lec["lecture_number"]
        matched = None
        for vid, rec in yt_by_id.items():
            t = rec.get("title", "")
            if re.search(rf"\bLecture\s+{num}\b", t, re.I) or vid == lec["fallback_video_id"]:
                matched = rec
                break
        lec["video"] = matched

    manifest = {
        "course": "MIT 6.5940: TinyML and Efficient AI Computing (Fall 2026)",
        "course_url": COURSE_URL,
        "playlist_url": PLAYLIST_URL,
        "lecture_count": len(manifest_lectures),
        "lectures": manifest_lectures,
    }
    out_manifest = RAW / "source-manifest.json"
    out_manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Done! Wrote {out_manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
