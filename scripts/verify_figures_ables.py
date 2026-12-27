# -*- coding: utf-8 -*-
"""Verify the three 600-dpi figures, source CSVs and figure_sources.json for B-30."""
import hashlib
import json
import os
import sys
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
S3 = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段3-B-血铅监测测量审计")
FIG = S3 / "figures"
checks = []


def chk(cond, msg):
    checks.append({"ok": bool(cond), "item": msg})
    if not cond:
        print("FAIL", msg)


fs = json.loads((FIG / "figure_sources.json").read_text(encoding="utf-8"))
chk(fs["dpi"] == 600, "figure_sources.json dpi == 600")
for stem in ["Figure1", "Figure2", "Figure3"]:
    e = fs["figures"][stem]
    for ext in ["png", "tif"]:
        p = Path(e[ext]["path"])
        chk(p.exists(), f"{stem}.{ext} exists")
        im = Image.open(p)
        dpi = im.info.get("dpi", (None, None))
        chk(round(dpi[0]) == 600 and round(dpi[1]) == 600, f"{stem}.{ext} dpi == 600 (got {dpi})")
        chk(max(im.size) >= 3000, f"{stem}.{ext} max dimension >= 3000 px (got {im.size})")
        chk(hashlib.sha256(p.read_bytes()).hexdigest() == e[ext]["sha256"], f"{stem}.{ext} sha256 matches manifest")
    sc = e["source_csv"]
    scs = sc if isinstance(sc, list) else [sc]
    for s in scs:
        p = Path(s["path"])
        chk(p.exists() and p.stat().st_size > 100, f"{stem} source CSV exists non-empty: {p.name}")
        chk(hashlib.sha256(p.read_bytes()).hexdigest() == s["sha256"], f"{stem} source CSV sha256 matches")
chk(len(fs["figures"]) == 3, "3 figures in manifest")

# captions in manuscript (if present)
manu = S3 / "Manuscript_en_v1_JOMT.md"
if manu.exists():
    t = manu.read_text(encoding="utf-8")
    for stem in ["Figure 1", "Figure 2", "Figure 3"]:
        chk(stem in t, f"manuscript mentions {stem}")

out = {"task": "B-30", "stage": 3, "n_checks": len(checks), "n_failed": sum(1 for c in checks if not c["ok"]),
       "checks": checks}
(S3 / "figures" / "verify_figures_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("checks", out["n_checks"], "failed", out["n_failed"])
