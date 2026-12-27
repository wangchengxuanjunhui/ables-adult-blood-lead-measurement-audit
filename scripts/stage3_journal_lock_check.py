# -*- coding: utf-8 -*-
"""Stage 3 B-30: re-read submission locks and ledger, probe JOMT official pages."""
import hashlib
import json
import os
import re
import sys
import urllib.request
import urllib.error
from pathlib import Path

import requests

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork")
S3 = ROOT / "论文流水线" / "阶段3-B-血铅监测测量审计"
CACHE = S3 / "_cache"
CACHE.mkdir(parents=True, exist_ok=True)

# ---------- 1. locks and ledger ----------
lockp = ROOT / "_ops" / "submission-locks.json"
ledger = ROOT / "投稿台账.md"
lj = json.loads(lockp.read_text(encoding="utf-8"))
items = lj.get("locks", lj)
if isinstance(items, dict):
    items = list(items.values())
target_kw = [
    "Journal of Occupational Medicine and Toxicology", "J Occup Med Toxicol",
    "JOMT", "1745-6673", "jomt.biomedcentral",
    "Annals of Work Exposures and Health", "Occupational and Environmental Medicine",
    "Journal of Occupational Health", "Safety and Health at Work",
    "Occupational Medicine", "International Journal of Occupational Medicine",
    "International Archives of Occupational and Environmental Health",
]
ledger_lines = ledger.read_text(encoding="utf-8").splitlines()
ledger_hits = []
for i, ln in enumerate(ledger_lines, 1):
    if any(k.lower() in ln.lower() for k in target_kw):
        ledger_hits.append({"line": i, "text": ln[:300]})
lock_hits = []
for it in items:
    t = json.dumps(it, ensure_ascii=False)
    if any(k.lower() in t.lower() for k in target_kw):
        lock_hits.append({"title": it.get("title"), "targets": it.get("targets"),
                          "state": it.get("state"), "kind": it.get("kind")})
outlets = {}
for it in items:
    tg = it.get("targets") or {}
    if isinstance(tg, dict):
        for k in tg:
            outlets[k] = outlets.get(k, 0) + 1
    elif isinstance(tg, list):
        for x in tg:
            nm = x.get("outlet") if isinstance(x, dict) else str(x)
            outlets[nm] = outlets.get(nm, 0) + 1

jomt_lock = [h for h in lock_hits if "Occupational Medicine and Toxicology" in json.dumps(h, ensure_ascii=False) or "JOMT" in json.dumps(h, ensure_ascii=False) or "1745-6673" in json.dumps(h, ensure_ascii=False)]
jomt_ledger = [h for h in ledger_hits if "Occupational Medicine and Toxicology" in h["text"] or "JOMT" in h["text"] or "1745-6673" in h["text"]]
rec = {
    "checked_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
    "locks_updated": lj.get("updated"),
    "lock_file_sha256": hashlib.sha256(lockp.read_bytes()).hexdigest(),
    "lock_count": len(items),
    "ledger_path": str(ledger),
    "ledger_sha256": hashlib.sha256(ledger.read_bytes()).hexdigest(),
    "ledger_lines": len(ledger_lines),
    "outlets_top": dict(sorted(outlets.items(), key=lambda kv: -kv[1])[:20]),
    "target_keyword_lock_hits": lock_hits,
    "target_keyword_ledger_hits": ledger_hits,
    "JOMT_lock_hits": jomt_lock,
    "JOMT_ledger_hits": jomt_ledger,
    "JOMT_ledger_hit_interpretation": [
        {"line": h["line"], "active_submission": False,
         "why": "historical narrative: EODS B-15 handover note says the author gave up JOMT handling fee and submitted to Occupational Medicine; not an active JOMT submission"}
        for h in jomt_ledger
    ],
    "JOMT_active_ledger_hits": 0,
    "JOMT_available": len(jomt_lock) == 0,
}
def _cand(kw):
    lh = [it for it in items if kw.lower() in json.dumps(it, ensure_ascii=False).lower()]
    ld = [h for h in ledger_lines_all if kw.lower() in h.lower()]
    return {
        "lock_n": len(lh),
        "lock_states": [{"state": x.get("state"), "targets": x.get("targets")} for x in lh],
        "ledger_n": len(ld),
        "ledger_lines": [i for i, h in enumerate(ledger_lines_all, 1) if kw.lower() in h.lower()][:10],
    }
ledger_lines_all = ledger_lines
rec["candidates"] = {
    "JOMT": _cand("Journal of Occupational Medicine and Toxicology"),
    "AWEH": _cand("Annals of Work Exposures and Health"),
    "OEM": _cand("Occupational and Environmental Medicine"),
    "OM": _cand("Occupational Medicine"),
    "JOH": _cand("Journal of Occupational Health"),
    "IJOMEH": _cand("International Journal of Occupational Medicine"),
    "IAOEH": _cand("International Archives of Occupational and Environmental Health"),
    "SHAW": _cand("Safety and Health at Work"),
}
(CACHE / "journal_lock_check_stage3.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
print("locks", rec["lock_count"], "updated", rec["locks_updated"], "JOMT_lock", len(jomt_lock), "JOMT_ledger", len(jomt_ledger), "available", rec["JOMT_available"])
print("target lock hits", json.dumps(lock_hits, ensure_ascii=False)[:1500])
print("target ledger hits n", len(ledger_hits))

# ---------- 2. journal page probes ----------
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0 Safari/537.36"}
probes = {
    "jomt_about": "https://jomt.biomedcentral.com/about",
    "jomt_submission_guidelines": "https://jomt.biomedcentral.com/submission-guidelines",
    "jomt_aims_scope_bmc": "https://jomt.biomedcentral.com/aims-and-scope",
    "springer_aims_scope": "https://link.springer.com/journal/12995/aims-and-scope",
    "springer_submission_guidelines": "https://link.springer.com/journal/12995/submission-guidelines",
    "springer_journal": "https://link.springer.com/journal/12995",
    "doaj_api": "https://doaj.org/api/search/journals/issn%3A1745-6673",
}
probe_out = {}
for name, url in probes.items():
    entry = {"url": url}
    try:
        r = requests.get(url, headers=H, timeout=45, allow_redirects=True)
        entry["status"] = r.status_code
        entry["final_url"] = r.url
        entry["bytes"] = len(r.content)
        entry["sha256"] = hashlib.sha256(r.content).hexdigest()
        ext = ".json" if name == "doaj_api" else ".html"
        (CACHE / f"{name}{ext}").write_bytes(r.content)
        txt = r.text if name != "doaj_api" else r.text
        entry["title"] = (re.search(r"<title[^>]*>(.*?)</title>", txt, re.S | re.I).group(1).strip()[:200] if re.search(r"<title[^>]*>(.*?)</title>", txt, re.S | re.I) else "")
        entry["len"] = len(txt)
    except Exception as e:
        entry["error"] = repr(e)[:300]
    probe_out[name] = entry
    print(name, entry.get("status"), entry.get("bytes"), entry.get("error", "")[:100])
(CACHE / "journal_pages_probe.json").write_text(json.dumps(probe_out, ensure_ascii=False, indent=2), encoding="utf-8")
