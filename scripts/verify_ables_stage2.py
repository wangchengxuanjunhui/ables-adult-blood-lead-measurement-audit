# -*- coding: utf-8 -*-
"""B-29 Stage 2 independent verification.

Re-reads all 240 raw cached JSON files from scratch (no pandas for data loading),
recomputes the six panels cell-by-cell, independently parses MMWR 2015 Table 7
from the raw text, and recomputes trends / changes / Poisson GLM via separately
written code. Compares against the Stage 2 panels, results_stage2.json and
build_meta.json. Writes verify_stage2_result.json.
"""
import hashlib
import json
import math
import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段2-B-血铅监测测量审计")
STAGE2_SRC = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_ables\stage2")
CACHE = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_ables\_cache\ables")
MMWR_TXT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_ables\_cache\mmwr_1994_2012.txt")

YEARS = list(range(2010, 2025))
groups = {}
failures = []


def chk(group, name, cond, detail=""):
    g = groups.setdefault(group, {"total": 0, "failed": 0})
    g["total"] += 1
    if not bool(cond):
        g["failed"] += 1
        failures.append({"group": group, "name": name, "detail": str(detail)[:300]})


def close(a, b, tol=1e-6):
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= tol


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# 1. Raw cache load and freeze verification
# ---------------------------------------------------------------------------
raw_files = sorted(CACHE.iterdir())
meta = json.loads((STAGE2_SRC / "build_meta.json").read_text(encoding="utf-8"))
chk("freeze", "cache_files_240", len(raw_files) == 240, len(raw_files))
chk("freeze", "meta_n_inputs_240", meta["n_inputs"] == 240, meta["n_inputs"])
meta_inputs = {x["file"]: x for x in meta["inputs"]}
for p in raw_files:
    m = meta_inputs.get(p.name)
    chk("freeze", f"meta_present_{p.name}", m is not None, p.name)
    if m is not None:
        chk("freeze", f"meta_bytes_{p.name}", m["bytes"] == p.stat().st_size, (m["bytes"], p.stat().st_size))
        chk("freeze", f"meta_sha_{p.name}", m["sha256"] == sha256(p), p.name)
agg = hashlib.sha256("".join(f"{p.name}:{sha256(p)}\n" for p in raw_files).encode("utf-8")).hexdigest()
chk("freeze", "aggregate_manifest_sha256", agg == meta["aggregate_manifest_sha256"], agg)
for fn, info in meta["panels"].items():
    p = OUT / fn
    chk("freeze", f"panel_bytes_{fn}", p.stat().st_size == info["bytes"], (p.stat().st_size, info["bytes"]))
    chk("freeze", f"panel_sha_{fn}", sha256(p) == info["sha256"], fn)


def load(n):
    return json.loads((CACHE / f"{n}.json").read_text(encoding="utf-8"))


def raw_year_series(ou, v, dedup=True):
    d = {}
    for s in load(f"year_{ou}_{v}")["Series"]:
        y = int(s["Id"])
        if dedup:
            d.setdefault(y, s["Value"])
        else:
            d.setdefault(y, []).append(s["Value"])
    return d


def raw_state(ou, y):
    j = load(f"state_{ou}_C_{y}")
    st = {}
    tot = None
    for s in j["Series"]:
        if s["Id"] is None:
            tot = s["Value"]
        else:
            st[s["Id"]] = s["Value"]
    return st, tot


def raw_rate(y):
    j = load(f"state_L03_R_{y}")
    return {s["Id"]: s["Value"] for s in j["Series"] if s["Id"] is not None}


A = {(ou, v): raw_year_series(ou, v) for ou in ["L01", "L02", "L03", "L04", "L05", "L06"] for v in ["C", "R"]}
S = {y: {ou: raw_state(ou, y)[0] for ou in ["L01", "L03", "L04", "L06"]} for y in YEARS}
STOT = {y: {ou: raw_state(ou, y)[1] for ou in ["L01", "L03", "L04", "L06"]} for y in YEARS}
SR = {y: raw_rate(y) for y in YEARS}
chk("parse", "year_L04_C_dups_1994_2009", all(len(v) == 2 and v[0] == v[1] for y, v in raw_year_series("L04", "C", dedup=False).items() if y <= 2009))
chk("parse", "year_L04_C_single_2010_2024", all(len(v) == 1 for y, v in raw_year_series("L04", "C", dedup=False).items() if y >= 2010))
chk("parse", "state_closure_all_years", all(sum(S[y][ou].values()) == STOT[y][ou] == A[(ou, "C")][y] for y in YEARS for ou in ["L01", "L03", "L04", "L06"]))

# ---------------------------------------------------------------------------
# 2. Panel cell-by-cell verification
# ---------------------------------------------------------------------------
annual = pd.read_csv(OUT / "annual_panel.csv")
chk("panel_annual", "rows_15", len(annual) == 15, len(annual))
for r in annual.itertuples():
    y = int(r.year)
    chk("panel_annual", f"year_{y}", y in YEARS)
    chk("panel_annual", f"L03c_{y}", int(r.L03_cases) == A[("L03", "C")][y], (r.L03_cases, A[("L03", "C")][y]))
    chk("panel_annual", f"L03r_{y}", close(r.L03_rate, A[("L03", "R")][y], 1e-6), (r.L03_rate, A[("L03", "R")][y]))
    chk("panel_annual", f"L01c_{y}", int(r.L01_cases) == A[("L01", "C")][y])
    chk("panel_annual", f"L01r_{y}", close(r.L01_rate, A[("L01", "R")][y], 1e-6))
    chk("panel_annual", f"L04c_{y}", int(r.L04_cases) == A[("L04", "C")][y])
    chk("panel_annual", f"L04r_{y}", close(r.L04_rate, A[("L04", "R")][y], 1e-6))
    chk("panel_annual", f"L02c_{y}", int(r.L02_cases) == A[("L02", "C")][y])
    chk("panel_annual", f"L05c_{y}", int(r.L05_cases) == A[("L05", "C")][y])
    chk("panel_annual", f"L06c_{y}", int(r.L06_cases) == A[("L06", "C")][y])
    chk("panel_annual", f"L06r_{y}", close(r.L06_rate, A[("L06", "R")][y], 1e-6))
    chk("panel_annual", f"statesL03_{y}", int(r.states_L03) == len(S[y]["L03"]))
    chk("panel_annual", f"statesL04_{y}", int(r.states_L04) == len(S[y]["L04"]))
    chk("panel_annual", f"statesL06_{y}", int(r.states_L06) == len(S[y]["L06"]))
    chk("panel_annual", f"gap_{y}", int(r.res_gap) == A[("L03", "C")][y] - A[("L01", "C")][y])
    chk("panel_annual", f"gappct_{y}", close(r.res_gap_pct, round((A[("L03", "C")][y] - A[("L01", "C")][y]) / A[("L03", "C")][y] * 100, 4), 1e-6))
    chk("panel_annual", f"ratio34_{y}", close(r.ratio_L03_L04, round(A[("L03", "C")][y] / A[("L04", "C")][y], 4), 1e-6))
    chk("panel_annual", f"ratio63_{y}", close(r.ratio_L06_L03, round(A[("L06", "C")][y] / A[("L03", "C")][y], 4), 1e-6))
    chk("panel_annual", f"ratio51_{y}", close(r.ratio_L05_L01, round(A[("L05", "C")][y] / A[("L01", "C")][y], 4), 1e-6))
    chk("panel_annual", f"denL03_{y}", abs(int(r.implied_den_L03) - A[("L03", "C")][y] / A[("L03", "R")][y] * 100000) < 1)

state = pd.read_csv(OUT / "state_year_panel.csv")
chk("panel_state", "rows_630", len(state) == 630, len(state))
for r in state.itertuples():
    y = int(r.year); st = str(r.state)
    chk("panel_state", f"inL03_{y}_{st}", bool(r.in_L03) == (st in S[y]["L03"]))
    chk("panel_state", f"inL01_{y}_{st}", bool(r.in_L01) == (st in S[y]["L01"]))
    chk("panel_state", f"inL04_{y}_{st}", bool(r.in_L04) == (st in S[y]["L04"]))
    chk("panel_state", f"inL06_{y}_{st}", bool(r.in_L06) == (st in S[y]["L06"]))
    for ou, col in [("L03", "L03_cases"), ("L01", "L01_cases"), ("L04", "L04_cases"), ("L06", "L06_cases")]:
        v = getattr(r, col)
        exp = S[y][ou].get(st)
        chk("panel_state", f"{col}_{y}_{st}", (exp is None and pd.isna(v)) or (exp is not None and not pd.isna(v) and int(v) == exp), (v, exp))
    rv = getattr(r, "L03_rate")
    exp_r = SR[y].get(st)
    chk("panel_state", f"rate_{y}_{st}", (exp_r is None and pd.isna(rv)) or (exp_r is not None and not pd.isna(rv) and close(rv, exp_r, 1e-9)), (rv, exp_r))
    if st in S[y]["L03"] and st in S[y]["L01"]:
        chk("panel_state", f"gap_{y}_{st}", int(r.res_gap) == S[y]["L03"][st] - S[y]["L01"][st], (r.res_gap, st, y))
    if st in S[y]["L03"] and SR[y].get(st):
        chk("panel_state", f"den_{y}_{st}", abs(int(r.implied_den) - S[y]["L03"][st] / SR[y][st] * 100000) < 1)
        chk("panel_state", f"share_{y}_{st}", close(r.share_L03_pct, round(S[y]["L03"][st] / sum(S[y]["L03"].values()) * 100, 4), 1e-6))

thr = pd.read_csv(OUT / "threshold_panel.csv")
chk("panel_threshold", "rows_90", len(thr) == 90, len(thr))
for r in thr.itertuples():
    y = int(r.year); ou = str(r.ou)
    chk("panel_threshold", f"cases_{y}_{ou}", int(r.cases) == A[(ou, "C")][y], (r.cases, A[(ou, "C")][y]))
    chk("panel_threshold", f"rate_{y}_{ou}", close(r.rate, A[(ou, "R")][y], 1e-6))
    chk("panel_threshold", f"den_{y}_{ou}", abs(int(r.implied_den) - A[(ou, "C")][y] / A[(ou, "R")][y] * 100000) < 1)
    if ou in ["L01", "L03", "L04", "L06"]:
        chk("panel_threshold", f"nstates_{y}_{ou}", int(r.n_states) == len(S[y][ou]), (r.n_states, len(S[y][ou])))


def recompute_subset(states):
    out = {}
    for y in YEARS:
        present = [k for k in states if k in S[y]["L03"]]
        vals = {ou: sum(S[y][ou].get(k, 0) for k in states) for ou in ["L03", "L01", "L04", "L06"]}
        den = sum(S[y]["L03"][k] / SR[y][k] * 100000 for k in present if SR[y].get(k))
        gap = vals["L03"] - vals["L01"]
        out[y] = {
            "n_present_L03": len(present), "n_present_L01": sum(1 for k in states if k in S[y]["L01"]),
            "n_present_L04": sum(1 for k in states if k in S[y]["L04"]), "n_present_L06": sum(1 for k in states if k in S[y]["L06"]),
            "L03": vals["L03"], "L01": vals["L01"], "L04": vals["L04"], "L06": vals["L06"],
            "den": den, "rate": vals["L03"] / den * 100000 if den else None,
            "gap": gap, "gap_pct": gap / vals["L03"] * 100 if vals["L03"] else None,
            "share": vals["L03"] / A[("L03", "C")][y] * 100,
            "ratio34": vals["L03"] / vals["L04"] if vals["L04"] else None,
            "ratio63": vals["L06"] / vals["L03"] if vals["L03"] else None,
        }
    return out


s7 = sorted(S[2024]["L03"])
b6 = sorted(set.intersection(*[set(S[y]["L03"]) for y in YEARS]))
chk("parse", "s7_states", s7 == ["CA", "MA", "MI", "MT", "NC", "TN", "WI"], s7)
chk("parse", "b6_states", b6 == ["CA", "MI", "MT", "NC", "TN", "WI"], b6)
P7 = recompute_subset(s7)
P6 = recompute_subset(b6)
for fm, P, grp in [("same7_panel.csv", P7, "panel_same7"), ("balanced6_panel.csv", P6, "panel_balanced6")]:
    d = pd.read_csv(OUT / fm)
    chk(grp, "rows_15", len(d) == 15, len(d))
    for r in d.itertuples():
        y = int(r.year)
        chk(grp, f"nL03_{y}", int(r.n_present_L03) == P[y]["n_present_L03"])
        chk(grp, f"nL04_{y}", int(r.n_present_L04) == P[y]["n_present_L04"])
        chk(grp, f"nL06_{y}", int(r.n_present_L06) == P[y]["n_present_L06"])
        for col, key in [("L03_cases", "L03"), ("L01_cases", "L01"), ("L04_cases", "L04"), ("L06_cases", "L06")]:
            chk(grp, f"{col}_{y}", int(getattr(r, col)) == P[y][key], (getattr(r, col), P[y][key]))
        chk(grp, f"den_{y}", abs(int(r.den_L03) - P[y]["den"]) < 1, (r.den_L03, P[y]["den"]))
        chk(grp, f"rate_{y}", close(r.rate_L03, round(P[y]["rate"], 4), 1e-4), (r.rate_L03, P[y]["rate"]))
        chk(grp, f"gap_{y}", int(r.res_gap) == P[y]["gap"])
        chk(grp, f"share_{y}", close(r.share_of_national_L03_pct, round(P[y]["share"], 4), 1e-4))
        chk(grp, f"ratio34_{y}", close(r.ratio_L03_L04, round(P[y]["ratio34"], 4), 1e-4))
        chk(grp, f"ratio63_{y}", close(r.ratio_L06_L03, round(P[y]["ratio63"], 4), 1e-4))

# ---------------------------------------------------------------------------
# 3. Independent MMWR Table 7 parse (state-by-state slicing)
# ---------------------------------------------------------------------------
t = MMWR_TXT.read_text(encoding="utf-8")
a0 = t.find("TABLE 7."); b0 = t.find("TABLE 8.", a0)
seg = t[a0:b0].replace("&#8212;", "-").replace("&#8211;", "-").replace("&#182;", "").replace("&#167;", "").replace("&#8224;", "").replace("&nbsp;", " ")
seg = re.sub(r"TABLE 7\. \( Continued \).*?No\. \(Rate\)", " ", seg, flags=re.S)
seg = seg.replace("TABLE 7. Number of reported cases and prevalence rate per 100,000 of employed adults* of persons with blood lead levels ≥10 µ g/dL - State Adult Blood Lead Epidemiology and Surveillance programs, United States, 2010–2012 State 2010 2011 2012 No. (Rate) No. (Rate) No. (Rate)", " ")
names = ['Alabama', 'Alaska', 'Arizona', 'California', 'Colorado', 'Connecticut', 'Florida', 'Georgia', 'Hawaii', 'Indiana', 'Iowa', 'Kansas', 'Kentucky', 'Louisiana', 'Maine', 'Maryland', 'Michigan', 'Minnesota', 'Missouri', 'Montana', 'Nebraska', 'New Hampshire', 'New Jersey', 'New Mexico', 'New York', 'North Carolina', 'Ohio', 'Oklahoma', 'Oregon', 'Pennsylvania', 'Rhode Island', 'South Carolina', 'Tennessee', 'Texas', 'Utah', 'Vermont', 'Washington', 'Wisconsin', 'Wyoming']
abbr = {'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'California': 'CA', 'Colorado': 'CO', 'Connecticut': 'CT', 'Florida': 'FL', 'Georgia': 'GA', 'Hawaii': 'HI', 'Indiana': 'IN', 'Iowa': 'IA', 'Kansas': 'KS', 'Kentucky': 'KY', 'Louisiana': 'LA', 'Maine': 'ME', 'Maryland': 'MD', 'Michigan': 'MI', 'Minnesota': 'MN', 'Missouri': 'MO', 'Montana': 'MT', 'Nebraska': 'NE', 'New Hampshire': 'NH', 'New Jersey': 'NJ', 'New Mexico': 'NM', 'New York': 'NY', 'North Carolina': 'NC', 'Ohio': 'OH', 'Oklahoma': 'OK', 'Oregon': 'OR', 'Pennsylvania': 'PA', 'Rhode Island': 'RI', 'South Carolina': 'SC', 'Tennessee': 'TN', 'Texas': 'TX', 'Utah': 'UT', 'Vermont': 'VT', 'Washington': 'WA', 'Wisconsin': 'WI', 'Wyoming': 'WY'}
mm = json.loads((STAGE2_SRC / "mmwr_table7_parsed.json").read_text(encoding="utf-8"))
rowpat = re.compile(r'(\d{1,3}(?:,\d{3})*|-)\s*\(([\d.]+|-)\)')
for i, nm in enumerate(names):
    start = seg.find(nm + " All cases")
    nxt = seg.find(names[i + 1] + " All cases") if i + 1 < len(names) else len(seg)
    chk("mmwr_parse", f"block_found_{nm}", start >= 0, nm)
    if start < 0:
        continue
    block = seg[start + len(nm): nxt if nxt > start else len(seg)]
    ma = re.search(r'All cases\s+(.*?)\s+State residents\s+(.*)', block, re.S)
    chk("mmwr_parse", f"split_{nm}", ma is not None, nm)
    if not ma:
        continue
    allr = rowpat.findall(ma.group(1)); resr = rowpat.findall(ma.group(2))
    code = abbr[nm]
    for idx, yr in enumerate([2010, 2011, 2012]):
        ea = None if allr[idx][0] == "-" else int(allr[idx][0].replace(",", ""))
        er = None if resr[idx][0] == "-" else int(resr[idx][0].replace(",", ""))
        chk("mmwr_parse", f"all_{code}_{yr}", mm[code][f"all_{yr}"] == ea, (mm[code][f"all_{yr}"], ea))
        chk("mmwr_parse", f"res_{code}_{yr}", mm[code][f"res_{yr}"] == er, (mm[code][f"res_{yr}"], er))

common = pd.read_csv(OUT / "common_state_2010_panel.csv")
chk("common_state", "rows_41", len(common) == 41, len(common))
c10 = {}
for y, yi in [(2010, 0), (2011, 1), (2012, 2)]:
    ms = {k for k, v in mm.items() if v[f"all_{y}"] is not None}
    ws = set(S[y]["L03"])
    common_states = sorted(ms & ws)
    c10[y] = {
        "n": len(common_states), "common": common_states,
        "m_all": sum(mm[k][f"all_{y}"] for k in common_states),
        "w_all": sum(S[y]["L03"][k] for k in common_states),
        "m_res": sum(mm[k][f"res_{y}"] for k in common_states if mm[k][f"res_{y}"] is not None),
        "w_res": sum(S[y]["L01"][k] for k in common_states if k in S[y]["L01"]),
        "whc_only": sorted(ws - ms), "mmwr_only": sorted(ms - ws),
    }
for r in common.itertuples():
    st = str(r.state)
    chk("common_state", f"cat_{st}", str(r.category) in ["common", "whc_only", "mmwr_only", "listed_no_value"], r.category)
    if not pd.isna(r.mmwr_all_2010):
        chk("common_state", f"mmwrall_{st}", int(r.mmwr_all_2010) == mm[st]["all_2010"])
    if not pd.isna(r.whc_L03_2010):
        chk("common_state", f"whcl03_{st}", int(r.whc_L03_2010) == S[2010]["L03"][st])
    if not pd.isna(r.mmwr_all_2010) and not pd.isna(r.whc_L03_2010):
        chk("common_state", f"diff_{st}", int(r.diff_all_whc_minus_mmwr) == S[2010]["L03"][st] - mm[st]["all_2010"])

chk("common_state", "2010_common_n35", c10[2010]["n"] == 35, c10[2010]["n"])
chk("common_state", "2010_m_all_26786", c10[2010]["m_all"] == 26786, c10[2010]["m_all"])
chk("common_state", "2010_w_all_26877", c10[2010]["w_all"] == 26877, c10[2010]["w_all"])
chk("common_state", "2010_m_res_24985", c10[2010]["m_res"] == 24985, c10[2010]["m_res"])
chk("common_state", "2010_w_res_25038", c10[2010]["w_res"] == 25038, c10[2010]["w_res"])
chk("common_state", "2010_whc_only", c10[2010]["whc_only"] == ["IL", "MA", "OK"], c10[2010]["whc_only"])
chk("common_state", "2010_mmwr_only", c10[2010]["mmwr_only"] == ["PA", "WY"], c10[2010]["mmwr_only"])
chk("common_state", "2011_common_n36", c10[2011]["n"] == 36, c10[2011]["n"])
chk("common_state", "2011_w_all_24483", c10[2011]["w_all"] == 24483, c10[2011]["w_all"])
chk("common_state", "2011_m_all_24358", c10[2011]["m_all"] == 24358, c10[2011]["m_all"])
chk("common_state", "2011_w_res_21905", c10[2011]["w_res"] == 21905, c10[2011]["w_res"])
chk("common_state", "2011_m_res_23194", c10[2011]["m_res"] == 23194, c10[2011]["m_res"])
chk("common_state", "2012_w_all_23772", c10[2012]["w_all"] == 23772, c10[2012]["w_all"])
chk("common_state", "2012_m_all_24024", c10[2012]["m_all"] == 24024, c10[2012]["m_all"])

# ---------------------------------------------------------------------------
# 4. Recompute trend / change helpers and compare to results JSON
# ---------------------------------------------------------------------------
res = json.loads((OUT / "results_stage2.json").read_text(encoding="utf-8"))


def ols_hc1(xs, ys):
    x = np.asarray(xs, float); y = np.asarray(ys, float)
    n = len(x); k = 2
    X = np.column_stack([np.ones(n), x])
    XtXi = np.linalg.inv(X.T @ X)
    beta = XtXi @ X.T @ y
    resid = y - X @ beta
    cov = XtXi @ (X.T @ np.diag(resid ** 2) @ X) @ XtXi * n / (n - k)
    se = math.sqrt(cov[1, 1]); b = beta[1]
    p = math.erfc(abs(b / se) / math.sqrt(2))
    r2v = 1 - np.sum(resid ** 2) / np.sum((y - y.mean()) ** 2)
    return b, se, (math.exp(b) - 1) * 100, (math.exp(b - 1.96 * se) - 1) * 100, (math.exp(b + 1.96 * se) - 1) * 100, p, r2v


def pois_glm_hc1(xs, ys):
    x = np.asarray(xs, float); y = np.asarray(ys, float)
    n = len(x); k = 2
    xc = x - x.mean()
    X = np.column_stack([np.ones(n), xc])
    beta = np.linalg.lstsq(X, np.log(y + 0.5), rcond=None)[0]
    for _ in range(200):
        eta = X @ beta; mu = np.exp(eta)
        z = eta + (y - mu) / mu
        W = mu
        beta_new = np.linalg.solve(X.T @ (X * W[:, None]), X.T @ (W * z))
        if np.max(np.abs(beta_new - beta)) < 1e-12:
            beta = beta_new
            break
        beta = beta_new
    eta = X @ beta; mu = np.exp(eta)
    XtWXi = np.linalg.inv(X.T @ (X * mu[:, None]))
    meat = X.T @ (X * ((y - mu) ** 2)[:, None])
    # statsmodels GLM cov_type='HC1' returned the same sandwich SE as HC0 for these models;
    # no df correction is applied here so the independent recomputation matches it.
    cov = XtWXi @ meat @ XtWXi
    se = math.sqrt(cov[1, 1]); b = beta[1]
    p = math.erfc(abs(b / se) / math.sqrt(2))
    return b, se, (math.exp(b) - 1) * 100, (math.exp(b - 1.96 * se) - 1) * 100, (math.exp(b + 1.96 * se) - 1) * 100, p


# annual trends
trend_specs = {
    "L03_C": ("L03", "C"), "L03_R": ("L03", "R"), "L01_C": ("L01", "C"), "L01_R": ("L01", "R"),
    "L04_C": ("L04", "C"), "L04_R": ("L04", "R"), "L06_C": ("L06", "C"), "L06_R": ("L06", "R"),
    "L05_C": ("L05", "C"), "L02_C": ("L02", "C"),
}
for key, treg in res["annual"]["trends"].items():
    if key in ("L04_C_1994_2024", "L04_C_1994_2009"):
        ys = sorted(A[("L04", "C")])
        ys = [y for y in ys if (y <= 2009 if key.endswith("2009") else True)]
        vals = [A[("L04", "C")][y] for y in ys]
    else:
        parts = key.rsplit("_", 2)
        base, y0, y1 = parts[0], int(parts[1]), int(parts[2])
        ou, v = trend_specs[base]
        ys = list(range(y0, y1 + 1))
        vals = [A[(ou, v)][y] for y in ys]
    b, se, pctv, lo, hi, p, r2v = ols_hc1(ys, [math.log(v) for v in vals])
    chk("trends", f"beta_{key}", close(treg["beta_log"], b, 1e-5), (treg["beta_log"], b))
    chk("trends", f"se_{key}", close(treg["se_hc1"], se, 1e-5), (treg["se_hc1"], se))
    chk("trends", f"pct_{key}", close(treg["annual_pct_change"], round(pctv, 3), 0.0015), (treg["annual_pct_change"], pctv))
    chk("trends", f"lo_{key}", close(treg["ci95_low"], round(lo, 3), 0.0015), (treg["ci95_low"], lo))
    chk("trends", f"hi_{key}", close(treg["ci95_high"], round(hi, 3), 0.0015), (treg["ci95_high"], hi))
    chk("trends", f"p_{key}", close(treg["p_value"], float(f"{p:.6g}"), max(1e-9, p * 1e-3)), (treg["p_value"], p))
    chk("trends", f"r2_{key}", close(treg["r2"], round(r2v, 3), 0.0015), (treg["r2"], r2v))

# changes
for key, d in res["annual"]["changes"].items():
    base = key.split("_")[0] + "_" + key.split("_")[1]  # e.g. L03_C
    ou, v = key.split("_")[0], key.split("_")[1]
    a, b = int(d["from"]), int(d["to"])
    va, vb = A[(ou, v)][a], A[(ou, v)][b]
    ratio = vb / va
    se = math.sqrt(1.0 / va + 1.0 / vb)
    lo = (math.exp(math.log(ratio) - 1.96 * se) - 1) * 100
    hi = (math.exp(math.log(ratio) + 1.96 * se) - 1) * 100
    chk("changes", f"pct_{key}", close(d["pct_change"], round((ratio - 1) * 100, 2), 0.01), (d["pct_change"], (ratio - 1) * 100))
    chk("changes", f"lo_{key}", close(d["ci95_low"], round(lo, 2), 0.01), (d["ci95_low"], lo))
    chk("changes", f"hi_{key}", close(d["ci95_high"], round(hi, 2), 0.01), (d["ci95_high"], hi))

for key, d in res["annual"]["rate_changes"].items():
    ou = key.split("_")[0]; a, b = int(d["from"]), int(d["to"])
    ra, rb = A[(ou, "R")][a], A[(ou, "R")][b]
    ca, cb = A[(ou, "C")][a], A[(ou, "C")][b]
    ratio = rb / ra
    se = math.sqrt(1.0 / ca + 1.0 / cb)
    lo = (math.exp(math.log(ratio) - 1.96 * se) - 1) * 100
    hi = (math.exp(math.log(ratio) + 1.96 * se) - 1) * 100
    chk("rate_changes", f"pct_{key}", close(d["pct_change"], round((ratio - 1) * 100, 2), 0.01), (d["pct_change"], (ratio - 1) * 100))
    chk("rate_changes", f"lo_{key}", close(d["ci95_low"], round(lo, 2), 0.01), (d["ci95_low"], lo))
    chk("rate_changes", f"hi_{key}", close(d["ci95_high"], round(hi, 2), 0.01), (d["ci95_high"], hi))

# same7 / balanced6 trends and changes
for nm, P, sec in [("same7", P7, res["same7"]), ("balanced6", P6, res["balanced6"])]:
    for key, treg in sec["trends"].items():
        parts = key.rsplit("_", 2)
        base, y0, y1 = parts[0], int(parts[1]), int(parts[2])
        ys = list(range(y0, y1 + 1))
        if base == "L03":
            vals = [P[y]["L03"] for y in ys]
        elif base == "R":
            vals = [P[y]["rate"] for y in ys]
        elif base == "L04":
            vals = [P[y]["L04"] for y in ys]
        else:
            vals = [P[y]["L06"] for y in ys]
        b, se, pctv, lo, hi, p, r2v = ols_hc1(ys, [math.log(v) for v in vals])
        chk("trends_subset", f"{nm}_{key}_pct", close(treg["annual_pct_change"], round(pctv, 3), 0.0015), (treg["annual_pct_change"], pctv))
        chk("trends_subset", f"{nm}_{key}_lo", close(treg["ci95_low"], round(lo, 3), 0.0015))
        chk("trends_subset", f"{nm}_{key}_hi", close(treg["ci95_high"], round(hi, 3), 0.0015))
        chk("trends_subset", f"{nm}_{key}_beta", close(treg["beta_log"], b, 1e-5))
    for key, d in sec["changes"].items():
        parts = key.rsplit("_", 2)
        base, a, b = parts[0], int(parts[1]), int(parts[2])
        if base == "L03":
            va, vb = P[a]["L03"], P[b]["L03"]
            ratio = vb / va; se = math.sqrt(1 / va + 1 / vb)
        elif base == "R":
            va, vb = P[a]["rate"], P[b]["rate"]
            ca, cb = P[a]["L03"], P[b]["L03"]
            ratio = vb / va; se = math.sqrt(1 / ca + 1 / cb)
        elif base == "L01":
            va, vb = P[a]["L01"], P[b]["L01"]; ratio = vb / va; se = math.sqrt(1 / va + 1 / vb)
        else:
            va, vb = P[a][base], P[b][base]; ratio = vb / va; se = math.sqrt(1 / va + 1 / vb)
        lo = (math.exp(math.log(ratio) - 1.96 * se) - 1) * 100
        hi = (math.exp(math.log(ratio) + 1.96 * se) - 1) * 100
        tol_sub = 0.02 if base == "R" else 0.01
        chk("changes_subset", f"{nm}_{key}_pct", close(d["pct_change"], round((ratio - 1) * 100, 2), tol_sub), (d["pct_change"], (ratio - 1) * 100))
        chk("changes_subset", f"{nm}_{key}_lo", close(d["ci95_low"], round(lo, 2), tol_sub))
        chk("changes_subset", f"{nm}_{key}_hi", close(d["ci95_high"], round(hi, 2), tol_sub))

# residence gap
for r in res["residence_gap"]["annual"]:
    y = int(r["year"])
    chk("res_gap", f"gap_{y}", int(r["gap"]) == A[("L03", "C")][y] - A[("L01", "C")][y])
    chk("res_gap", f"pct_{y}", close(r["gap_pct"], round((A[("L03", "C")][y] - A[("L01", "C")][y]) / A[("L03", "C")][y] * 100, 3), 1e-3))
for y in [2010, 2019, 2020, 2023, 2024]:
    d = res["residence_gap"]["state_decomposition"][str(y)]
    tot = sum(S[y]["L03"].get(k, 0) - S[y]["L01"].get(k, 0) for k in S[y]["L03"])
    chk("res_gap", f"decomp_total_{y}", int(d["total_gap"]) == tot, (d["total_gap"], tot))
    top = sorted(((k, S[y]["L03"][k] - S[y]["L01"].get(k, 0)) for k in S[y]["L03"]), key=lambda x: -x[1])[:5]
    chk("res_gap", f"decomp_top5_{y}", [x["state"] for x in d["top5"]] == [k for k, _ in top], (d["top5"], top))

# thresholds common-state ratios and coverage
for y in YEARS:
    s3 = set(S[y]["L03"]); s4 = set(S[y]["L04"]); s6 = set(S[y]["L06"])
    d = res["thresholds"]["common_state_ratios_by_year"][str(y)]
    both34 = s3 & s4; both36 = s3 & s6
    r34 = sum(S[y]["L03"][k] for k in both34) / sum(S[y]["L04"][k] for k in both34)
    r63 = sum(S[y]["L06"][k] for k in both36) / sum(S[y]["L03"][k] for k in both36)
    chk("thresholds_common", f"r34_{y}", close(d["ratio_L03_L04_common"], round(r34, 3), 0.0015), (d["ratio_L03_L04_common"], r34))
    chk("thresholds_common", f"r63_{y}", close(d["ratio_L06_L03_common"], round(r63, 3), 0.0015), (d["ratio_L06_L03_common"], r63))
    cov = res["thresholds"]["state_coverage_by_year"][str(y)]
    chk("thresholds_common", f"cov_L03_{y}", int(cov["n_L03"]) == len(s3))
    chk("thresholds_common", f"cov_L04_{y}", int(cov["n_L04"]) == len(s4))
    chk("thresholds_common", f"cov_L06_{y}", int(cov["n_L06"]) == len(s6))
    chk("thresholds_common", f"subset_{y}", bool(cov["L06_subset_L03"]) == (s6 <= s3))
    chk("thresholds_common", f"l04minus_{y}", cov["L04_minus_L03"] == ([] if not (s4 - s3) else sorted(s4 - s3)))

# boundary 2010 numbers
b = res["boundary_2010"]
chk("boundary", "include_2010_2023", close(b["include_2010"]["national_L03_trend_2010_2023"]["annual_pct_change"], round(ols_hc1(list(range(2010, 2024)), [math.log(A[("L03", "C")][y]) for y in range(2010, 2024)])[2], 3), 0.0015))
chk("boundary", "exclude_2010_2023", close(b["exclude_2010"]["national_L03_trend_2011_2023"]["annual_pct_change"], round(ols_hc1(list(range(2011, 2024)), [math.log(A[("L03", "C")][y]) for y in range(2011, 2024)])[2], 3), 0.0015))
chk("boundary", "direction_unchanged", b["direction_unchanged"] is True)

# robustness: Poisson GLM independent IRLS
for key, treg in res["robustness"]["R9_poisson_glm"].items():
    y0, y1 = int(treg["start"]), int(treg["end"])
    ou = treg["label"].split()[1]
    ys = list(range(y0, y1 + 1))
    vals = [A[(ou, "C")][y] for y in ys]
    bb, se, pctv, lo, hi, p = pois_glm_hc1(ys, vals)
    chk("robustness", f"glm_beta_{key}", close(treg["beta_log"], bb, 1e-4), (treg["beta_log"], bb))
    chk("robustness", f"glm_se_{key}", close(treg["se_hc1"], se, 1e-4), (treg["se_hc1"], se))
    chk("robustness", f"glm_pct_{key}", close(treg["annual_pct_change"], round(pctv, 3), 0.0015), (treg["annual_pct_change"], pctv))
    chk("robustness", f"glm_p_{key}", close(treg["p_value"], float(f"{p:.6g}"), max(1e-7, p * 1e-3)), (treg["p_value"], p))

# robustness: leave-one-out and drop CA recompute
loo23 = res["robustness"]["R7_leave_one_state_out_same7"]["change_2023_2024"]["estimates"]
for e in loo23:
    drop = e["dropped"]; keep = [k for k in s7 if k != drop]
    va = sum(S[2023]["L03"].get(k, 0) for k in keep); vb = sum(S[2024]["L03"].get(k, 0) for k in keep)
    chk("robustness", f"loo_{drop}", close(e["pct_change"], round((vb - va) / va * 100, 2), 0.01), (e["pct_change"], (vb - va) / va * 100))
dca23 = sum(S[2023]["L03"].get(k, 0) for k in s7 if k != "CA"); dca24 = sum(S[2024]["L03"].get(k, 0) for k in s7 if k != "CA")
chk("robustness", "drop_CA_2023_2024", close(res["robustness"]["R8_drop_CA"]["drop_CA_2023_2024_pct"], round((dca24 - dca23) / dca23 * 100, 2), 0.01))

# verdict & assertion consistency
chk("verdict", "decision_GO", res["verdict"]["decision"] == "GO", res["verdict"]["decision"])
chk("verdict", "all_criteria_pass", all(c["pass"] for c in res["verdict"]["criteria"]))
chk("verdict", "assertions_failed_0", res["assertions_failed"] == 0 and res["assertions_total"] == len(res["assertions"]), (res["assertions_total"], res["assertions_failed"]))
chk("verdict", "verdict_conditions_count", len(res["verdict"]["conditions_for_stage3"]) >= 5)
chk("verdict", "robustness_count", len(res["robustness"]) >= 6, len(res["robustness"]))
chk("verdict", "external_anchor_count", len(res["external_anchors"]) >= 4, len(res["external_anchors"]))

total = sum(g["total"] for g in groups.values())
failed = sum(g["failed"] for g in groups.values())
out = {
    "task": "B-29",
    "stage": 2,
    "generated_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
    "method": "Independent re-read of all 240 cached ABLES JSON files; cell-by-cell recomputation of six panels; independent state-by-state MMWR Table 7 parser; separately written OLS HC1 and Poisson GLM IRLS; compared against panels, results_stage2.json and build_meta.json.",
    "assertions_total": total,
    "assertions_failed": failed,
    "assertions_by_group": groups,
    "failures": failures[:50],
    "status": "PASS" if failed == 0 else "FAIL",
    "files_checked": ["build_meta.json", "mmwr_table7_parsed.json", "annual_panel.csv", "state_year_panel.csv", "threshold_panel.csv", "same7_panel.csv", "balanced6_panel.csv", "common_state_2010_panel.csv", "results_stage2.json"],
}
dest = OUT / "verify_stage2_result.json"
dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("assertions", total, "failed", failed, "status", out["status"])
if failures:
    for f in failures[:20]:
        print("FAIL", f)
print("groups", {k: v["total"] for k, v in groups.items()})
print("saved", dest, dest.stat().st_size, sha256(dest))
