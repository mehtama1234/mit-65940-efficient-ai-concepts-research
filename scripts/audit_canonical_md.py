import re
import sys
from pathlib import Path

MD_PATH = Path(__file__).resolve().parent.parent / "content" / "first-principles-canonical.md"

BANNED = [
    r"\bnotebook\b", r"\bbucket brigade\b", r"\bblack box\b", r"\bmicroscope\b",
    r"\bwar room\b", r"\bdreaming\b", r"\blike a\b", r"\bthink of it as\b",
    r"\bimagine a\b", r"\brevolutionary\b", r"\bparadigm\b", r"\bstate-of-the-art\b",
    r"\bseamless\b", r"\bholistic\b", r"\bsynergy\b", r"\bepistemic\b",
    r"\brobust\b", r"\bscalable\b", r"\bscalability\b",
]

REQUIRED_FIELDS = [
    "**Why-Question:**",
    "**What happens:**",
    "**Why it works:**",
    "**Why it breaks:**",
    "**How to prove it wrong:**",
    "**Verified proof:**",
    "**Takeaway:**",
]

txt = MD_PATH.read_text(encoding="utf-8")
errors = []

for pat in BANNED:
    for m in re.finditer(pat, txt, flags=re.IGNORECASE):
        errors.append(f"BANNED WORD: '{m.group(0)}'")

sections = re.split(r"\n## ", txt)[1:]
all_sent_lens = []

for idx, sec in enumerate(sections, 1):
    lines = sec.splitlines()
    head = lines[0].strip()
    head_clean = re.sub(r"^\d+\s*·\s*", "", head)
    if len(head_clean.split()) < 6:
        errors.append(f"Sec {idx}: Header too short ({head})")
    sub_lines = [l[2:].strip() for l in lines if l.startswith("> ")]
    if not sub_lines or len(sub_lines[0].split()) < 8:
        errors.append(f"Sec {idx}: Missing or weak standalone subheader")
    for req in REQUIRED_FIELDS:
        if req not in sec:
            errors.append(f"Sec {idx}: Missing required field {req}")
    for l in lines[1:]:
        if l.startswith("> ") or l.startswith("- **"):
            clean = re.sub(r"^- \*\*[^*]+\*\*\s*", "", l).lstrip("> ").strip()
            clean = re.sub(r"`[^`]+`", "code", clean)
            for s in re.split(r"[.!?]+", clean):
                w = s.strip().split()
                if len(w) >= 4:
                    all_sent_lens.append(len(w))
                    if len(w) > 30:
                        errors.append(f"Sec {idx}: Sentence > 30 words ({len(w)}w): {s.strip()[:80]}")

avg_w = round(sum(all_sent_lens) / max(1, len(all_sent_lens)), 1)
max_w = max(all_sent_lens) if all_sent_lens else 0
print(f"[{MD_PATH.parent.parent.name}] Sections={len(sections)} | Sentences={len(all_sent_lens)} | Avg={avg_w}w | Max={max_w}w")
if avg_w > 18.5:
    errors.append(f"Average sentence length {avg_w} > 18.5")

if errors:
    print(f"AUDIT FAILED ({len(errors)} issues):")
    for e in errors[:15]:
        print("  -", e)
    sys.exit(1)

print("AUDIT PASSED 100%")
