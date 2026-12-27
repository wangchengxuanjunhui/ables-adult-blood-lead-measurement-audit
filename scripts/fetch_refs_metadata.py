# -*- coding: utf-8 -*-
"""Fetch exact Crossref metadata for all planned references and PubMed metadata for PMID refs."""
import json
import sys
import time
from pathlib import Path

import requests

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork")
S3 = ROOT / "论文流水线" / "阶段3-B-血铅监测测量审计"
CACHE = S3 / "_cache"
H = {"User-Agent": "research measurement audit (mailto:16263597@cumt.edu.cn)"}

DOIS = [
    "10.15585/mmwr.mm6355a5",
    "10.15585/mmwr.mm6254a4",
    "10.2105/AJPH.82.8.1113",
    "10.1002/ajim.23738",
    "10.1097/PHH.0000000000000872",
    "10.1186/s12995-024-00422-9",
    "10.1186/s12995-015-0046-9",
    "10.1186/1745-6673-9-28",
    "10.1186/s12995-025-00481-6",
    "10.1186/s12995-023-00386-2",
    "10.1186/s12995-021-00325-z",
    "10.1186/s12995-024-00423-8",
    "10.1053/j.ajkd.2013.12.005",
]
PMIDS = ["21716198", "24280917", "12528812"]

out = {"crossref": {}, "pubmed": {}}
for doi in DOIS:
    try:
        r = requests.get(f"https://api.crossref.org/works/{doi}", headers=H, timeout=40)
        if r.status_code == 200:
            m = r.json()["message"]
            auth = []
            for a in m.get("author", []):
                nm = (a.get("family", "") + " " + "".join(x[0] for x in a.get("given", "").replace("-", " ").split() if x)).strip()
                if a.get("family"):
                    auth.append(f"{a.get('family','')} {a.get('given','')}".strip())
            rec = {
                "doi": doi, "title": (m.get("title") or [""])[0],
                "container": (m.get("container-title") or [""])[0],
                "year": (m.get("issued", {}).get("date-parts") or [[None]])[0][0],
                "volume": m.get("volume"), "issue": m.get("issue"),
                "page": m.get("page") or m.get("article-number"),
                "article_number": m.get("article-number"),
                "authors": auth,
                "published_online": (m.get("published-online", {}).get("date-parts") or [[None]])[0],
                "url": m.get("URL"), "type": m.get("type"),
            }
            out["crossref"][doi] = rec
            print("OK", doi, rec["year"], rec["volume"], rec["issue"], rec["page"], "|", rec["title"][:80])
        else:
            out["crossref"][doi] = {"doi": doi, "status": r.status_code}
            print("HTTP", r.status_code, doi)
    except Exception as e:
        out["crossref"][doi] = {"doi": doi, "error": repr(e)[:200]}
        print("ERR", doi, repr(e)[:120])
    time.sleep(0.25)

for pmid in PMIDS:
    try:
        r = requests.get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi",
                         params={"db": "pubmed", "id": pmid, "retmode": "json"}, headers=H, timeout=40)
        j = r.json()
        rec = j.get("result", {}).get(pmid, {})
        out["pubmed"][pmid] = {
            "title": rec.get("title"), "pubdate": rec.get("pubdate"),
            "source": rec.get("source"), "volume": rec.get("volume"),
            "issue": rec.get("issue"), "pages": rec.get("pages"),
            "authors": [a.get("name") for a in rec.get("authors", [])][:6],
            "doi": next((x.get("value") for x in rec.get("articleids", []) if x.get("idtype") == "doi"), None),
        }
        print("PMID", pmid, out["pubmed"][pmid])
    except Exception as e:
        out["pubmed"][pmid] = {"error": repr(e)[:200]}
        print("ERR pmid", pmid, repr(e)[:120])
    time.sleep(0.4)

(CACHE / "refs_metadata.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("saved", CACHE / "refs_metadata.json")
