# -*- coding: utf-8 -*-
"""B-29 Stage 2: freeze the 240 cached ABLES JSON files with per-file SHA-256 and
build the six derived panels for the ABLES 2010-2024 measurement audit.

Reads only the cached raw JSON under _src/round022_ables/_cache/ables/ plus the
cached MMWR 2015 HTML-derived text for the Table 7 common-state panel.
Writes to 论文流水线/阶段2-B-血铅监测测量审计/ and _src/round022_ables/stage2/.
"""
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

SRC = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_ables")
CACHE = SRC / "_cache" / "ables"
STAGE2_SRC = SRC / "stage2"
OUT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段2-B-血铅监测测量审计")
STAGE2_SRC.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

YEARS = list(range(2010, 2025))
OUS = ["L01", "L02", "L03", "L04", "L05", "L06"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name: str):
    return json.loads((CACHE / f"{name}.json").read_text(encoding="utf-8"))


def annual_series(ou: str, v: str):
    d = {}
    for s in load(f"year_{ou}_{v}")["Series"]:
        d.setdefault(int(s["Id"]), s["Value"])
    return d


def state_counts(ou: str, y: int):
    j = load(f"state_{ou}_C_{y}")
    st = {s["Id"]: s["Value"] for s in j["Series"] if s["Id"] is not None}
    tot = [s["Value"] for s in j["Series"] if s["Id"] is None]
    return st, (tot[0] if tot else None)


def state_rates(y: int):
    j = load(f"state_L03_R_{y}")
    return {s["Id"]: s["Value"] for s in j["Series"] if s["Id"] is not None}


# ---------------------------------------------------------------------------
# 1. Freeze the 240 cache files (per-file SHA-256)
# ---------------------------------------------------------------------------
cache_files = sorted(CACHE.iterdir())
assert len(cache_files) == 240, len(cache_files)
inputs = []
for p in cache_files:
    inputs.append({"file": p.name, "bytes": p.stat().st_size, "sha256": sha256(p)})
total_bytes = sum(x["bytes"] for x in inputs)
agg = hashlib.sha256("".join(f"{x['file']}:{x['sha256']}\n" for x in inputs).encode("utf-8")).hexdigest()
assert total_bytes == 1089598, total_bytes

# ---------------------------------------------------------------------------
# 2. Load raw series
# ---------------------------------------------------------------------------
A = {(ou, v): annual_series(ou, v) for ou in OUS for v in ["C", "R"]}
S = {y: {ou: state_counts(ou, y)[0] for ou in ["L01", "L03", "L04", "L06"]} for y in YEARS}
STOT = {y: {ou: state_counts(ou, y)[1] for ou in ["L01", "L03", "L04", "L06"]} for y in YEARS}
SR = {y: state_rates(y) for y in YEARS}

# closure check: state sums equal annual totals
for y in YEARS:
    for ou in ["L01", "L03", "L04", "L06"]:
        assert sum(S[y][ou].values()) == STOT[y][ou] == A[(ou, "C")][y], (y, ou)
    assert set(SR[y]) == set(S[y]["L03"]), y
    assert set(S[y]["L01"]) == set(S[y]["L03"]), y

# ---------------------------------------------------------------------------
# 3. Panel 1: annual_panel.csv (15 rows)
# ---------------------------------------------------------------------------
rows = []
for y in YEARS:
    c3, r3 = A[("L03", "C")][y], A[("L03", "R")][y]
    c1, r1 = A[("L01", "C")][y], A[("L01", "R")][y]
    c4, r4 = A[("L04", "C")][y], A[("L04", "R")][y]
    c2, r2 = A[("L02", "C")][y], A[("L02", "R")][y]
    c5, r5 = A[("L05", "C")][y], A[("L05", "R")][y]
    c6, r6 = A[("L06", "C")][y], A[("L06", "R")][y]
    rows.append({
        "year": y,
        "states_L03": len(S[y]["L03"]),
        "states_L04": len(S[y]["L04"]),
        "states_L06": len(S[y]["L06"]),
        "states_L01": len(S[y]["L01"]),
        "L03_cases": c3, "L03_rate": r3,
        "L01_cases": c1, "L01_rate": r1,
        "L04_cases": c4, "L04_rate": r4,
        "L02_cases": c2, "L02_rate": r2,
        "L05_cases": c5, "L05_rate": r5,
        "L06_cases": c6, "L06_rate": r6,
        "res_gap": c3 - c1,
        "res_gap_pct": round((c3 - c1) / c3 * 100, 4),
        "ratio_L03_L04": round(c3 / c4, 4),
        "ratio_L06_L03": round(c6 / c3, 4),
        "ratio_L05_L01": round(c5 / c1, 4),
        "implied_den_L03": round(c3 / r3 * 100000),
        "implied_den_L01": round(c1 / r1 * 100000),
        "implied_den_L04": round(c4 / r4 * 100000),
        "implied_den_L06": round(c6 / r6 * 100000),
        "boundary_2010": y == 2010,
        "partial_2024": y == 2024,
    })
annual_df = pd.DataFrame(rows)
annual_df.to_csv(OUT / "annual_panel.csv", index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------------------
# 4. Panel 2: state_year_panel.csv (630 rows = 42 states x 15 years)
# ---------------------------------------------------------------------------
all_states = sorted(set().union(*[set(S[y][ou]) for y in YEARS for ou in ["L01", "L03", "L04", "L06"]]))
assert len(all_states) == 42, len(all_states)
srows = []
for y in YEARS:
    tot3 = sum(S[y]["L03"].values())
    for st in all_states:
        c3 = S[y]["L03"].get(st)
        c1 = S[y]["L01"].get(st)
        c4 = S[y]["L04"].get(st)
        c6 = S[y]["L06"].get(st)
        r3 = SR[y].get(st)
        srows.append({
            "year": y, "state": st,
            "L03_cases": c3, "L03_rate": r3,
            "L01_cases": c1, "L04_cases": c4, "L06_cases": c6,
            "in_L03": st in S[y]["L03"], "in_L01": st in S[y]["L01"],
            "in_L04": st in S[y]["L04"], "in_L06": st in S[y]["L06"],
            "res_gap": (c3 - c1) if (c3 is not None and c1 is not None) else None,
            "implied_den": round(c3 / r3 * 100000) if (c3 is not None and r3) else None,
            "share_L03_pct": round(c3 / tot3 * 100, 4) if c3 is not None else None,
        })
state_df = pd.DataFrame(srows)
state_df.to_csv(OUT / "state_year_panel.csv", index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------------------
# 5. Panel 3: threshold_panel.csv (90 rows = 15 years x 6 OU)
# ---------------------------------------------------------------------------
ou_meta = {
    "L01": {"threshold": "BLL>=10", "population": "state_residents", "state_file_available": True},
    "L02": {"threshold": "BLL>=25", "population": "state_residents", "state_file_available": False},
    "L03": {"threshold": "BLL>=10", "population": "all_cases", "state_file_available": True},
    "L04": {"threshold": "BLL>=25", "population": "all_cases", "state_file_available": True},
    "L05": {"threshold": "BLL>=5", "population": "state_residents", "state_file_available": False},
    "L06": {"threshold": "BLL>=5", "population": "all_cases", "state_file_available": True},
}
trows = []
for y in YEARS:
    for ou in OUS:
        m = ou_meta[ou]
        c = A[(ou, "C")][y]
        r = A[(ou, "R")][y]
        if m["state_file_available"]:
            n_states = len(S[y][ou])
        else:
            n_states = None
        trows.append({
            "year": y, "ou": ou, "threshold": m["threshold"], "population": m["population"],
            "cases": c, "rate": r, "implied_den": round(c / r * 100000),
            "n_states": n_states,
        })
threshold_df = pd.DataFrame(trows)
assert len(threshold_df) == 90
threshold_df.to_csv(OUT / "threshold_panel.csv", index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------------------
# 6. Panel 4: same7_panel.csv (15 rows) and Panel 5: balanced6_panel.csv (15 rows)
# ---------------------------------------------------------------------------
s7 = sorted(S[2024]["L03"])
assert s7 == ["CA", "MA", "MI", "MT", "NC", "TN", "WI"], s7
b6 = sorted(set.intersection(*[set(S[y]["L03"]) for y in YEARS]))
assert b6 == ["CA", "MI", "MT", "NC", "TN", "WI"], b6


def build_state_subset_panel(states, name):
    out = []
    for y in YEARS:
        present = [k for k in states if k in S[y]["L03"]]
        # all-case counts from each OU's state file; sum over the fixed state list (absent -> 0)
        vals = {ou: sum(S[y][ou].get(k, 0) for k in states) for ou in ["L03", "L01", "L04", "L06"]}
        den = sum(S[y]["L03"][k] / SR[y][k] * 100000 for k in present if SR[y].get(k))
        gap = vals["L03"] - vals["L01"]
        out.append({
            "year": y,
            "n_of_n_present": len(present),
            "n_present_L03": sum(1 for k in states if k in S[y]["L03"]),
            "n_present_L01": sum(1 for k in states if k in S[y]["L01"]),
            "n_present_L04": sum(1 for k in states if k in S[y]["L04"]),
            "n_present_L06": sum(1 for k in states if k in S[y]["L06"]),
            "present_states": ";".join(present),
            "missing_states": ";".join([k for k in states if k not in present]),
            "L03_cases": vals["L03"],
            "L01_cases": vals["L01"],
            "L04_cases": vals["L04"],
            "L06_cases": vals["L06"],
            "den_L03": round(den),
            "rate_L03": round(vals["L03"] / den * 100000, 4) if den else None,
            "res_gap": gap,
            "res_gap_pct": round(gap / vals["L03"] * 100, 4) if vals["L03"] else None,
            "share_of_national_L03_pct": round(vals["L03"] / A[("L03", "C")][y] * 100, 4),
            "ratio_L03_L04": round(vals["L03"] / vals["L04"], 4) if vals["L04"] else None,
            "ratio_L06_L03": round(vals["L06"] / vals["L03"], 4) if vals["L03"] else None,
        })
    return pd.DataFrame(out)


same7_df = build_state_subset_panel(s7, "same7")
same7_df.to_csv(OUT / "same7_panel.csv", index=False, encoding="utf-8-sig")
balanced6_df = build_state_subset_panel(b6, "balanced6")
balanced6_df.to_csv(OUT / "balanced6_panel.csv", index=False, encoding="utf-8-sig")
assert len(same7_df) == 15 and len(balanced6_df) == 15

# ---------------------------------------------------------------------------
# 7. MMWR 2015 Table 7 (2010-2012 state counts) and common_state_2010_panel.csv
# ---------------------------------------------------------------------------
MMWR_TXT = SRC / "_cache" / "mmwr_1994_2012.txt"
t = MMWR_TXT.read_text(encoding="utf-8")
a = t.find("TABLE 7.")
b = t.find("TABLE 8.", a)
seg = (t[a:b].replace("&#8212;", "-").replace("&#8211;", "-").replace("&#182;", "")
       .replace("&#167;", "").replace("&#8224;", "").replace("&nbsp;", " "))
seg = re.sub(r"TABLE 7\. \( Continued \).*?No\. \(Rate\)", " ", seg, flags=re.S)
seg = seg.replace(
    "TABLE 7. Number of reported cases and prevalence rate per 100,000 of employed adults* "
    "of persons with blood lead levels ≥10 µ g/dL - State Adult Blood Lead Epidemiology and "
    "Surveillance programs, United States, 2010–2012 State 2010 2011 2012 No. (Rate) No. (Rate) No. (Rate)",
    " ",
)
names = ['Alabama', 'Alaska', 'Arizona', 'California', 'Colorado', 'Connecticut', 'Florida',
         'Georgia', 'Hawaii', 'Indiana', 'Iowa', 'Kansas', 'Kentucky', 'Louisiana', 'Maine',
         'Maryland', 'Michigan', 'Minnesota', 'Missouri', 'Montana', 'Nebraska', 'New Hampshire',
         'New Jersey', 'New Mexico', 'New York', 'North Carolina', 'Ohio', 'Oklahoma', 'Oregon',
         'Pennsylvania', 'Rhode Island', 'South Carolina', 'Tennessee', 'Texas', 'Utah', 'Vermont',
         'Washington', 'Wisconsin', 'Wyoming']
abbr = {'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'California': 'CA', 'Colorado': 'CO',
        'Connecticut': 'CT', 'Florida': 'FL', 'Georgia': 'GA', 'Hawaii': 'HI', 'Indiana': 'IN',
        'Iowa': 'IA', 'Kansas': 'KS', 'Kentucky': 'KY', 'Louisiana': 'LA', 'Maine': 'ME',
        'Maryland': 'MD', 'Michigan': 'MI', 'Minnesota': 'MN', 'Missouri': 'MO', 'Montana': 'MT',
        'Nebraska': 'NE', 'New Hampshire': 'NH', 'New Jersey': 'NJ', 'New Mexico': 'NM',
        'New York': 'NY', 'North Carolina': 'NC', 'Ohio': 'OH', 'Oklahoma': 'OK', 'Oregon': 'OR',
        'Pennsylvania': 'PA', 'Rhode Island': 'RI', 'South Carolina': 'SC', 'Tennessee': 'TN',
        'Texas': 'TX', 'Utah': 'UT', 'Vermont': 'VT', 'Washington': 'WA', 'Wisconsin': 'WI',
        'Wyoming': 'WY'}
pat = re.compile(r'(' + '|'.join(re.escape(n) for n in names) + r')\s+All cases\s+(.*?)\s+State residents\s+(.*?)(?=(?:' + '|'.join(re.escape(n) for n in names) + r')\s+All cases|\*|$)', re.S)
rowpat = re.compile(r'(\d{1,3}(?:,\d{3})*|-)\s*\(([\d.]+|-)\)')
t7 = {}
for m in pat.finditer(seg):
    code = abbr[m.group(1)]
    if code in t7:
        continue
    allr = rowpat.findall(m.group(2))
    resr = rowpat.findall(m.group(3))
    if len(allr) < 3 or len(resr) < 3:
        continue

    def cv(rs):
        return [None if c == "-" else int(c.replace(",", "")) for c, _ in rs[:3]]

    def rv(rs):
        return [None if r == "-" else float(r) for _, r in rs[:3]]

    t7[code] = {
        "state": code,
        "all_2010": cv(allr)[0], "all_2011": cv(allr)[1], "all_2012": cv(allr)[2],
        "res_2010": cv(resr)[0], "res_2011": cv(resr)[1], "res_2012": cv(resr)[2],
        "all_rate_2010": rv(allr)[0], "all_rate_2011": rv(allr)[1], "all_rate_2012": rv(allr)[2],
    }
assert len(t7) == 39, len(t7)
assert sum(v["all_2010"] for v in t7.values() if v["all_2010"] is not None) == 30738
assert sum(v["res_2010"] for v in t7.values() if v["res_2010"] is not None) == 28928
assert sum(v["all_2011"] for v in t7.values() if v["all_2011"] is not None) == 28456
assert sum(v["all_2012"] for v in t7.values() if v["all_2012"] is not None) == 27218

(STAGE2_SRC / "mmwr_table7_parsed.json").write_text(json.dumps(t7, ensure_ascii=False, indent=1), encoding="utf-8")

union_states = sorted(set(t7) | set(S[2010]["L03"]))
mmwr10_states = {k for k, v in t7.items() if v["all_2010"] is not None}
whc10_states = set(S[2010]["L03"])
common10 = sorted(mmwr10_states & whc10_states)
crows = []
for st in union_states:
    v = t7.get(st, {})
    m_all = v.get("all_2010")
    m_res = v.get("res_2010")
    w3 = S[2010]["L03"].get(st)
    w1 = S[2010]["L01"].get(st)
    if st in common10:
        cat = "common"
    elif st in whc10_states:
        cat = "whc_only"
    elif st in mmwr10_states:
        cat = "mmwr_only"
    else:
        cat = "listed_no_value"
    crows.append({
        "state": st,
        "in_mmwr_table7": st in t7,
        "in_mmwr_value_2010": st in mmwr10_states,
        "in_whc_L03_2010": st in whc10_states,
        "mmwr_all_2010": m_all, "mmwr_res_2010": m_res,
        "whc_L03_2010": w3, "whc_L01_2010": w1,
        "diff_all_whc_minus_mmwr": (w3 - m_all) if (w3 is not None and m_all is not None) else None,
        "diff_res_whc_minus_mmwr": (w1 - m_res) if (w1 is not None and m_res is not None) else None,
        "category": cat,
    })
common_df = pd.DataFrame(crows)
assert len(common_df) == 41, len(common_df)
common_df.to_csv(OUT / "common_state_2010_panel.csv", index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------------------
# 8. build_meta.json
# ---------------------------------------------------------------------------
panels = {}
for fn, dfi in [
    ("annual_panel.csv", annual_df),
    ("state_year_panel.csv", state_df),
    ("threshold_panel.csv", threshold_df),
    ("same7_panel.csv", same7_df),
    ("balanced6_panel.csv", balanced6_df),
    ("common_state_2010_panel.csv", common_df),
]:
    p = OUT / fn
    panels[fn] = {"rows": int(len(dfi)), "columns": list(dfi.columns),
                  "bytes": p.stat().st_size, "sha256": sha256(p)}

stage1_files = [
    "stage1_ables_check.json", "stage1_ables_analysis.json", "stage1_ables_validation.json",
    "stage1_ables_doc_check.json", "ables_annual_series.csv", "ables_state_year.csv",
]
stage1_dir = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-血铅监测测量审计")
stage1_inputs = {f: {"exists": (stage1_dir / f).exists(), "bytes": (stage1_dir / f).stat().st_size if (stage1_dir / f).exists() else None} for f in stage1_files}

# Official text snapshots: copy into the stage 2 cache folder and record hashes
out_cache = OUT / "_cache"
out_cache.mkdir(parents=True, exist_ok=True)
snap_sources = {
    "whc_chart_page.html": STAGE2_SRC / "whc_chart_page.html",
    "cdc_trends_excerpt.txt": stage1_dir / "_cache" / "cdc_trends_excerpt.txt",
    "cdc_programs_excerpt.txt": stage1_dir / "_cache" / "cdc_programs_excerpt.txt",
    "mmwr_2016_2013_excerpt.txt": stage1_dir / "_cache" / "mmwr_2016_2013_excerpt.txt",
    "mmwr_1994_2012.txt": SRC / "_cache" / "mmwr_1994_2012.txt",
    "ables_data_submission_2024.txt": SRC / "_cache" / "ables_data_submission_2024.txt",
    "ables_federal_register_2024.txt": SRC / "_cache" / "ables_federal_register_2024.txt",
}
official_snapshots = {}
for name, sp in snap_sources.items():
    assert sp.exists(), sp
    dst = out_cache / name
    if sp.resolve() != dst.resolve():
        dst.write_bytes(sp.read_bytes())
    official_snapshots[name] = {"bytes": dst.stat().st_size, "sha256": sha256(dst), "source_path": str(sp)}

meta = {
    "task": "B-29",
    "generated_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
    "source": "NIOSH Worker Health Charts ABLES-aB chart API; Data Updated: March 2025",
    "source_url": "https://wwwn.cdc.gov/NIOSH-WHC/chart/ables-ab/exposure",
    "year_windows": {"main": "2010-2024", "main_trend": "2010-2023", "long_L04_background": "1994-2024"},
    "n_inputs": len(inputs),
    "total_bytes": total_bytes,
    "aggregate_manifest_sha256": agg,
    "inputs": inputs,
    "panels": panels,
    "stage1_inputs": stage1_inputs,
    "official_snapshots": official_snapshots,
    "panel_notes": {
        "annual_panel.csv": "15 rows, 2010-2024 one row per year, six OU (L01-L06) case counts and rates",
        "state_year_panel.csv": "630 rows = 42 states/jurisdictions x 15 years; blank where a state did not report that OU-year",
        "threshold_panel.csv": "90 rows = 15 years x 6 OU; n_states only where state-level count files exist (L01/L03/L04/L06)",
        "same7_panel.csv": "15 rows, fixed 7 states = 2024 L03 states (CA MA MI MT NC TN WI); n_present_* flags per-OU state presence, L03 MA absent 2011-2014 and L06 MA only from 2017",
        "balanced6_panel.csv": "15 rows, fixed 6 states present in L03 in all 15 years (CA MI MT NC TN WI)",
        "common_state_2010_panel.csv": "41 rows = union of MMWR 2015 Table 7 states (39) and WHC 2010 L03 states (38); common=35",
    },
}
(STAGE2_SRC / "build_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
(OUT / "build_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")

print("cache files", len(inputs), "total bytes", total_bytes, "aggregate", agg)
for k, v in panels.items():
    print(k, v["rows"], v["bytes"], v["sha256"])
print("s7", s7, "b6", b6, "common10", len(common10))
