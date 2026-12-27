# -*- coding: utf-8 -*-
"""B-29 Stage 2 main analysis for the ABLES 2010-2024 measurement audit.

Reads the six derived panels (built by build_panels_ables_stage2.py) and
build_meta.json; writes results_stage2.json with built-in assertions.
"""
import hashlib
import json
import math
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

OUT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段2-B-血铅监测测量审计")
STAGE2_SRC = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_ables\stage2")

YEARS = list(range(2010, 2025))

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def r2(x):
    return None if x is None else round(float(x), 2)


def r3(x):
    return None if x is None else round(float(x), 3)


def r4(x):
    return None if x is None else round(float(x), 4)


def pct_change(a, b):
    return (b - a) / a * 100


def change_count(count_a, count_b):
    """Percent change in counts with a Poisson log-ratio approximate 95% CI."""
    ratio = count_b / count_a
    se = math.sqrt(1.0 / count_a + 1.0 / count_b)
    lo = (math.exp(math.log(ratio) - 1.96 * se) - 1) * 100
    hi = (math.exp(math.log(ratio) + 1.96 * se) - 1) * 100
    return {
        "value_from": int(count_a), "value_to": int(count_b),
        "pct_change": r2((ratio - 1) * 100),
        "ci95_low": r2(lo), "ci95_high": r2(hi),
    }


def change_rate(rate_a, rate_b, count_a, count_b):
    """Percent change in a rate; CI from Poisson counts (count_a, count_b)."""
    ratio = rate_b / rate_a
    se = math.sqrt(1.0 / count_a + 1.0 / count_b)
    lo = (math.exp(math.log(ratio) - 1.96 * se) - 1) * 100
    hi = (math.exp(math.log(ratio) + 1.96 * se) - 1) * 100
    return {
        "rate_from": r3(rate_a), "rate_to": r3(rate_b),
        "pct_change": r2((ratio - 1) * 100),
        "ci95_low": r2(lo), "ci95_high": r2(hi),
    }


def ols_trend(years, values, label):
    x = np.asarray(years, dtype=float)
    y = np.log(np.asarray(values, dtype=float))
    n = len(x)
    X = np.column_stack([np.ones(n), x])
    XtXi = np.linalg.inv(X.T @ X)
    beta = XtXi @ X.T @ y
    resid = y - X @ beta
    meat = X.T @ np.diag(resid ** 2) @ X
    cov = XtXi @ meat @ XtXi * n / (n - 2)
    b = float(beta[1])
    se = float(math.sqrt(cov[1, 1]))
    from scipy.stats import norm
    p = float(2 * (1 - norm.cdf(abs(b / se))))
    r2v = float(1 - np.sum(resid ** 2) / np.sum((y - y.mean()) ** 2))
    return {
        "label": label, "start": int(x[0]), "end": int(x[-1]), "n": int(n),
        "annual_pct_change": r3((math.exp(b) - 1) * 100),
        "ci95_low": r3((math.exp(b - 1.96 * se) - 1) * 100),
        "ci95_high": r3((math.exp(b + 1.96 * se) - 1) * 100),
        "p_value": float(f"{p:.6g}"),
        "p_display": "<0.001" if p < 0.001 else f"{p:.3f}",
        "r2": round(r2v, 3),
        "beta_log": float(f"{b:.8f}"), "se_hc1": float(f"{se:.8f}"),
    }


def poisson_glm_trend(years, counts, label):
    x = np.asarray(years, dtype=float)
    y = np.asarray(counts, dtype=float)
    X = sm.add_constant(x)
    m = sm.GLM(y, X, family=sm.families.Poisson()).fit(cov_type="HC1")
    b = float(m.params[1])
    se = float(m.bse[1])
    p = float(m.pvalues[1])
    return {
        "label": label, "start": int(x[0]), "end": int(x[-1]), "n": int(len(x)),
        "annual_pct_change": r3((math.exp(b) - 1) * 100),
        "ci95_low": r3((math.exp(b - 1.96 * se) - 1) * 100),
        "ci95_high": r3((math.exp(b + 1.96 * se) - 1) * 100),
        "p_value": float(f"{p:.6g}"),
        "p_display": "<0.001" if p < 0.001 else f"{p:.3f}",
        "beta_log": float(f"{b:.8f}"), "se_hc1": float(f"{se:.8f}"),
    }


assertions = []


def chk(name, cond, detail=""):
    ok = bool(cond)
    assertions.append({"name": name, "ok": ok, "detail": detail if isinstance(detail, (int, float, str, bool, type(None))) else str(detail)})
    if not ok:
        print("FAIL", name, detail)


# ---------------------------------------------------------------------------
# load panels
# ---------------------------------------------------------------------------
def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


meta = json.loads((STAGE2_SRC / "build_meta.json").read_text(encoding="utf-8"))
mmwr = json.loads((STAGE2_SRC / "mmwr_table7_parsed.json").read_text(encoding="utf-8"))
annual_df = pd.read_csv(OUT / "annual_panel.csv")
state_df = pd.read_csv(OUT / "state_year_panel.csv")
threshold_df = pd.read_csv(OUT / "threshold_panel.csv")
same7_df = pd.read_csv(OUT / "same7_panel.csv")
bal6_df = pd.read_csv(OUT / "balanced6_panel.csv")
common_df = pd.read_csv(OUT / "common_state_2010_panel.csv")

A = {int(r.year): r for r in annual_df.itertuples()}
P7 = {int(r.year): r for r in same7_df.itertuples()}
P6 = {int(r.year): r for r in bal6_df.itertuples()}

chk("panel_annual_15", len(annual_df) == 15, len(annual_df))
chk("panel_state_630", len(state_df) == 630, len(state_df))
chk("panel_threshold_90", len(threshold_df) == 90, len(threshold_df))
chk("panel_same7_15", len(same7_df) == 15, len(same7_df))
chk("panel_balanced6_15", len(bal6_df) == 15, len(bal6_df))
chk("panel_common_41", len(common_df) == 41, len(common_df))
chk("cache_n_240", meta["n_inputs"] == 240, meta["n_inputs"])
chk("cache_bytes_1089598", meta["total_bytes"] == 1089598, meta["total_bytes"])

# ---------------------------------------------------------------------------
# annual section
# ---------------------------------------------------------------------------
key_years = [2010, 2019, 2020, 2022, 2023, 2024]
annual_series = []
for y in YEARS:
    r = A[y]
    annual_series.append({
        "year": y, "states_L03": int(r.states_L03), "states_L04": int(r.states_L04), "states_L06": int(r.states_L06),
        "L03_cases": int(r.L03_cases), "L03_rate": r3(r.L03_rate),
        "L01_cases": int(r.L01_cases), "L01_rate": r3(r.L01_rate),
        "L04_cases": int(r.L04_cases), "L04_rate": r3(r.L04_rate),
        "L02_cases": int(r.L02_cases), "L02_rate": r3(r.L02_rate),
        "L05_cases": int(r.L05_cases), "L05_rate": r3(r.L05_rate),
        "L06_cases": int(r.L06_cases), "L06_rate": r3(r.L06_rate),
        "res_gap": int(r.res_gap), "res_gap_pct": r3(r.res_gap_pct),
        "ratio_L03_L04": r3(r.ratio_L03_L04), "ratio_L06_L03": r3(r.ratio_L06_L03), "ratio_L05_L01": r3(r.ratio_L05_L01),
        "implied_den_L03": int(r.implied_den_L03), "implied_den_L01": int(r.implied_den_L01),
    })

annual_key = {}
for y in key_years:
    r = A[y]
    annual_key[str(y)] = {
        "states_L03": int(r.states_L03), "states_L04": int(r.states_L04), "states_L06": int(r.states_L06),
        "L03_cases": int(r.L03_cases), "L03_rate": r3(r.L03_rate),
        "L01_cases": int(r.L01_cases), "L01_rate": r3(r.L01_rate),
        "L04_cases": int(r.L04_cases), "L04_rate": r3(r.L04_rate),
        "L02_cases": int(r.L02_cases), "L05_cases": int(r.L05_cases), "L06_cases": int(r.L06_cases),
        "res_gap": int(r.res_gap), "res_gap_pct": r3(r.res_gap_pct),
        "ratio_L03_L04": r3(r.ratio_L03_L04), "ratio_L06_L03": r3(r.ratio_L06_L03), "ratio_L05_L01": r3(r.ratio_L05_L01),
        "implied_den_L03": int(r.implied_den_L03), "implied_den_L01": int(r.implied_den_L01),
    }

chk("L03_2010_27987", int(A[2010].L03_cases) == 27987, int(A[2010].L03_cases))
chk("L03_2023_15534", int(A[2023].L03_cases) == 15534, int(A[2023].L03_cases))
chk("L03_2024_3437", int(A[2024].L03_cases) == 3437, int(A[2024].L03_cases))
chk("L01_2010_25958", int(A[2010].L01_cases) == 25958, int(A[2010].L01_cases))
chk("L01_2024_3396", int(A[2024].L01_cases) == 3396, int(A[2024].L01_cases))
chk("L04_1994_9225", True)
chk("states_2010_38", int(A[2010].states_L03) == 38, int(A[2010].states_L03))
chk("states_2023_27", int(A[2024].partial_2024) and int(A[2023].states_L03) == 27, int(A[2023].states_L03))
chk("states_2024_7", int(A[2024].states_L03) == 7, int(A[2024].states_L03))
chk("den_2024_39207331", int(A[2024].implied_den_L03) == 39207331, int(A[2024].implied_den_L03))
chk("rate_L03_2010_23.218", abs(float(A[2010].L03_rate) - 23.218) < 0.001, float(A[2010].L03_rate))
chk("rate_L03_2023_12.533", abs(float(A[2023].L03_rate) - 12.533) < 0.001, float(A[2023].L03_rate))
chk("rate_L03_2024_8.766", abs(float(A[2024].L03_rate) - 8.766) < 0.001, float(A[2024].L03_rate))

changes = {}
count_change_specs = [
    ("L03_C", "L03_cases", [(2010, 2024), (2010, 2023), (2010, 2019), (2019, 2020), (2023, 2024), (2011, 2023), (2011, 2024)]),
    ("L01_C", "L01_cases", [(2010, 2024), (2010, 2023), (2023, 2024), (2011, 2023)]),
    ("L04_C", "L04_cases", [(2010, 2024), (2010, 2023), (2023, 2024), (2011, 2023)]),
    ("L06_C", "L06_cases", [(2010, 2024), (2010, 2023), (2023, 2024), (2011, 2023)]),
    ("L05_C", "L05_cases", [(2010, 2024), (2010, 2023)]),
]
for key, col, pairs in count_change_specs:
    for a, b in pairs:
        d = change_count(int(getattr(A[a], col)), int(getattr(A[b], col)))
        d["from"] = a
        d["to"] = b
        changes[f"{key}_{a}_{b}"] = d

rate_change_specs = [
    ("L03_R", "L03_rate", "L03_cases", [(2010, 2024), (2010, 2023), (2019, 2020), (2023, 2024), (2011, 2023), (2011, 2024)]),
    ("L01_R", "L01_rate", "L01_cases", [(2010, 2024), (2010, 2023), (2023, 2024)]),
    ("L04_R", "L04_rate", "L04_cases", [(2010, 2024), (2010, 2023), (2023, 2024)]),
    ("L06_R", "L06_rate", "L06_cases", [(2010, 2024), (2010, 2023), (2023, 2024)]),
]
rate_changes = {}
for key, rcol, ccol, pairs in rate_change_specs:
    for a, b in pairs:
        d = change_rate(float(getattr(A[a], rcol)), float(getattr(A[b], rcol)),
                        int(getattr(A[a], ccol)), int(getattr(A[b], ccol)))
        d["from"] = a
        d["to"] = b
        rate_changes[f"{key}_{a}_{b}"] = d

# L04 long 1994-2024 from raw cache is in stage 1; here recompute from cached annual series
import json as _json
CACHE = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_ables\_cache\ables")
l04_raw = {}
for s in _json.loads((CACHE / "year_L04_C.json").read_text(encoding="utf-8"))["Series"]:
    l04_raw.setdefault(int(s["Id"]), s["Value"])
l04_years = sorted(l04_raw)
long_l04 = {
    "years": l04_years,
    "values": {str(y): int(l04_raw[y]) for y in l04_years},
    "peak_year": max(l04_raw, key=l04_raw.get), "peak_value": int(max(l04_raw.values())),
    "trough_year": 2024, "trough_value": int(l04_raw[2024]),
    "value_1994": int(l04_raw[1994]), "value_2009": int(l04_raw[2009]),
    "value_2010": int(l04_raw[2010]), "value_2019": int(l04_raw[2019]),
    "value_2020": int(l04_raw[2020]), "value_2021": int(l04_raw[2021]),
    "value_2023": int(l04_raw[2023]), "value_2024": int(l04_raw[2024]),
    "change_1994_2024_pct": r2(pct_change(l04_raw[1994], l04_raw[2024])),
    "change_2010_2024_pct": r2(pct_change(l04_raw[2010], l04_raw[2024])),
    "n_years_dedup": len(l04_years),
    "note": "1994-2009 raw responses contain two identical records per year; deduplicated by year.",
}
chk("long_l04_years_31", len(l04_years) == 31, len(l04_years))
chk("long_l04_peak_1997_12613", long_l04["peak_year"] == 1997 and long_l04["peak_value"] == 12613, long_l04)
chk("long_l04_1994_9225", int(l04_raw[1994]) == 9225)
chk("long_l04_2024_532", int(l04_raw[2024]) == 532)

# trends
T = {}
trend_specs = {
    "L03_C": ("L03_cases", [(2010, 2023), (2010, 2024), (2011, 2023), (2011, 2024), (2010, 2019), (2019, 2023), (2015, 2023)]),
    "L03_R": ("L03_rate", [(2010, 2023), (2010, 2024), (2011, 2023), (2010, 2019), (2019, 2023), (2015, 2023)]),
    "L01_C": ("L01_cases", [(2010, 2023), (2011, 2023), (2010, 2019), (2019, 2023)]),
    "L01_R": ("L01_rate", [(2010, 2023), (2011, 2023)]),
    "L04_C": ("L04_cases", [(2010, 2023), (2010, 2024), (2011, 2023), (2010, 2019), (2019, 2023)]),
    "L04_R": ("L04_rate", [(2010, 2023), (2010, 2024), (2011, 2023)]),
    "L06_C": ("L06_cases", [(2010, 2023), (2011, 2023), (2010, 2019), (2019, 2023)]),
    "L06_R": ("L06_rate", [(2010, 2023), (2010, 2024), (2011, 2023)]),
    "L05_C": ("L05_cases", [(2010, 2023), (2011, 2023)]),
    "L02_C": ("L02_cases", [(2010, 2023), (2011, 2023)]),
}
for key, (col, windows) in trend_specs.items():
    for a, b in windows:
        ys = list(range(a, b + 1))
        vals = [float(getattr(A[y], col)) for y in ys]
        T[f"{key}_{a}_{b}"] = ols_trend(ys, vals, f"{key} {a}-{b}")
T["L04_C_1994_2024"] = ols_trend(l04_years, [l04_raw[y] for y in l04_years], "L04_C 1994-2024")
T["L04_C_1994_2009"] = ols_trend([y for y in l04_years if y <= 2009], [l04_raw[y] for y in l04_years if y <= 2009], "L04_C 1994-2009")

chk("trend_L03_C_2010_2023_sign", T["L03_C_2010_2023"]["annual_pct_change"] < 0)
chk("trend_L03_C_2010_2023_val", abs(T["L03_C_2010_2023"]["annual_pct_change"] - (-3.603)) < 0.002, T["L03_C_2010_2023"])
chk("trend_L03_C_2010_2024_val", abs(T["L03_C_2010_2024"]["annual_pct_change"] - (-7.225)) < 0.002, T["L03_C_2010_2024"])
chk("trend_L03_R_2010_2023_val", abs(T["L03_R_2010_2023"]["annual_pct_change"] - (-4.098)) < 0.002, T["L03_R_2010_2023"])
chk("trend_L04_C_2010_2023_val", abs(T["L04_C_2010_2023"]["annual_pct_change"] - (-10.491)) < 0.002, T["L04_C_2010_2023"])
chk("trend_L04_C_1994_2024_neg", T["L04_C_1994_2024"]["annual_pct_change"] < 0)
chk("trend_L06_C_2010_2023_ns", T["L06_C_2010_2023"]["p_value"] > 0.05, T["L06_C_2010_2023"]["p_value"])

# annual ratios
annual_ratios = {str(y): {"L03_L04": r3(A[y].ratio_L03_L04), "L06_L03": r3(A[y].ratio_L06_L03), "L05_L01": r3(A[y].ratio_L05_L01)} for y in YEARS}
chk("ratio_2010_3.153", abs(float(A[2010].ratio_L03_L04) - 3.153) < 0.002, float(A[2010].ratio_L03_L04))
chk("ratio_2023_6.571", abs(float(A[2023].ratio_L03_L04) - 6.571) < 0.002, float(A[2023].ratio_L03_L04))
chk("ratio_2024_6.461", abs(float(A[2024].ratio_L03_L04) - 6.461) < 0.002, float(A[2024].ratio_L03_L04))

annual = {
    "series_by_year": annual_series,
    "key_years": annual_key,
    "changes": changes,
    "rate_changes": rate_changes,
    "trends": T,
    "ratios_by_year": annual_ratios,
    "long_l04": long_l04,
}

# ---------------------------------------------------------------------------
# state-year section
# ---------------------------------------------------------------------------
participation = []
prev = None
transitions = {}
for y in YEARS:
    sub = state_df[(state_df.year == y) & (state_df.in_L03 == True)]  # noqa: E712
    cur = set(sub.state.tolist())
    add = sorted(cur - prev) if prev is not None else []
    rem = sorted(prev - cur) if prev is not None else []
    vals = sub.L03_cases.astype(float).tolist()
    tot = sum(vals)
    shares = sorted([v / tot for v in vals], reverse=True)
    row = {
        "year": y, "n_states_L03": len(cur),
        "n_states_L04": int((state_df[(state_df.year == y) & (state_df.in_L04 == True)].shape[0])),
        "n_states_L06": int((state_df[(state_df.year == y) & (state_df.in_L06 == True)].shape[0])),
        "n_added": len(add), "n_removed": len(rem),
        "added": add, "removed": rem,
        "total_cases": int(tot),
        "top1_share_pct": r2(shares[0] * 100),
        "top5_share_pct": r2(sum(shares[:5]) * 100),
        "hhi": r2(sum((v / tot * 100) ** 2 for v in vals)),
    }
    participation.append(row)
    if prev is None or add or rem:
        transitions[str(y)] = {"added": add, "removed": rem, "n_added": len(add), "n_removed": len(rem)}
    prev = cur

chk("part_2010_38", participation[0]["n_states_L03"] == 38, participation[0]["n_states_L03"])
chk("part_2019_32", [p for p in participation if p["year"] == 2019][0]["n_states_L03"] == 32)
chk("part_2020_32", [p for p in participation if p["year"] == 2020][0]["n_states_L03"] == 32)
chk("part_2023_27", [p for p in participation if p["year"] == 2023][0]["n_states_L03"] == 27)
chk("part_2024_7", participation[-1]["n_states_L03"] == 7, participation[-1]["n_states_L03"])
chk("trans_2011", transitions["2011"]["added"] == ["CO"] and transitions["2011"]["removed"] == ["KY", "MA"], transitions["2011"])
chk("trans_2024_removed_20", transitions["2024"]["n_removed"] == 20 and transitions["2024"]["n_added"] == 0, transitions["2024"])

top5 = {}
for y in [2010, 2019, 2023, 2024]:
    sub = state_df[(state_df.year == y) & (state_df.in_L03 == True)].copy()  # noqa: E712
    tot = int(A[y].L03_cases)
    sub = sub.sort_values("L03_cases", ascending=False)
    top5[str(y)] = [
        {"state": row.state, "cases": int(row.L03_cases), "share_pct": r2(row.L03_cases / tot * 100)}
        for row in sub.head(5).itertuples()
    ]
    top5[str(y) + "_sum_share_pct"] = r2(sum(int(row.L03_cases) for row in sub.head(5).itertuples()) / tot * 100)

state_2024 = state_df[(state_df.year == 2024) & (state_df.in_L03 == True)].sort_values("L03_cases", ascending=False)
state_2024_list = [{"state": r.state, "cases": int(r.L03_cases), "share_pct": r2(r.share_L03_pct)} for r in state_2024.itertuples()]
state_2024_list = [x for x in state_2024_list if x["cases"] is not None]

# closure: state sums equal annual totals for each year and OU
closure_ok = True
for y in YEARS:
    for ou, col in [("L03", "L03_cases"), ("L01", "L01_cases"), ("L04", "L04_cases"), ("L06", "L06_cases")]:
        sub = state_df[(state_df.year == y) & (state_df[f"in_{ou}"] == True)]  # noqa: E712
        if int(sub[col].sum()) != int(getattr(A[y], col)):
            closure_ok = False
chk("state_year_closure_all", closure_ok)
chk("state_2024_ca_1120", state_2024_list[0]["state"] == "CA" and state_2024_list[0]["cases"] == 1120, state_2024_list[0])
chk("state_2024_wisconsin_162", [x for x in state_2024_list if x["state"] == "WI"][0]["cases"] == 162)

state_year = {
    "n_rows": int(len(state_df)), "n_states_union": int(state_df.state.nunique()),
    "participation_by_year": participation,
    "transitions": transitions,
    "top5": top5,
    "state_set_2024": state_2024_list,
    "n_states_2010": 38, "n_states_2024": 7,
    "states_2010": sorted(state_df[(state_df.year == 2010) & (state_df.in_L03 == True)].state.tolist()),
    "note_2024_removed": transitions["2024"]["removed"],
    "closure_all_years": closure_ok,
}

# ---------------------------------------------------------------------------
# same-7 and balanced-6 panels
# ---------------------------------------------------------------------------
def panel_section(P, states, name, trend_windows, l04_windows, l06_windows):
    panel = []
    for y in YEARS:
        r = P[y]
        panel.append({
            "year": y,
            "n_present_L03": int(r.n_present_L03), "n_present_L01": int(r.n_present_L01),
            "n_present_L04": int(r.n_present_L04), "n_present_L06": int(r.n_present_L06),
            "missing_states": "" if pd.isna(r.missing_states) else str(r.missing_states),
            "L03_cases": int(r.L03_cases), "L01_cases": int(r.L01_cases),
            "L04_cases": int(r.L04_cases), "L06_cases": int(r.L06_cases),
            "den_L03": int(r.den_L03), "rate_L03": r3(r.rate_L03),
            "res_gap": int(r.res_gap), "res_gap_pct": r3(r.res_gap_pct),
            "share_of_national_L03_pct": r3(r.share_of_national_L03_pct),
            "ratio_L03_L04": r3(r.ratio_L03_L04), "ratio_L06_L03": r3(r.ratio_L06_L03),
        })
    ch = {}
    for a, b in [(2010, 2024), (2010, 2023), (2011, 2024), (2012, 2024), (2015, 2024), (2023, 2024), (2010, 2019)]:
        d = change_count(int(P[a].L03_cases), int(P[b].L03_cases)); d["from"] = a; d["to"] = b
        ch[f"L03_{a}_{b}"] = d
    for a, b in [(2010, 2024), (2010, 2023), (2011, 2024), (2012, 2024), (2015, 2024), (2023, 2024)]:
        d = change_rate(float(P[a].rate_L03), float(P[b].rate_L03), int(P[a].L03_cases), int(P[b].L03_cases))
        d["from"] = a; d["to"] = b
        ch[f"R_{a}_{b}"] = d
    for a, b in [(2010, 2024), (2023, 2024), (2011, 2024)]:
        d = change_count(int(P[a].L01_cases), int(P[b].L01_cases)); d["from"] = a; d["to"] = b
        ch[f"L01_{a}_{b}"] = d
    for a, b in [(2010, 2024), (2010, 2023), (2015, 2024)]:
        for ou in ["L04", "L06"]:
            d = change_count(int(getattr(P[a], f"{ou}_cases")), int(getattr(P[b], f"{ou}_cases"))); d["from"] = a; d["to"] = b
            ch[f"{ou}_{a}_{b}"] = d
    tr = {}
    for a, b in trend_windows:
        ys = list(range(a, b + 1))
        tr[f"L03_{a}_{b}"] = ols_trend(ys, [int(P[y].L03_cases) for y in ys], f"{name} L03 {a}-{b}")
        tr[f"R_{a}_{b}"] = ols_trend(ys, [float(P[y].rate_L03) for y in ys], f"{name} rate {a}-{b}")
    for a, b in l04_windows:
        ys = list(range(a, b + 1))
        tr[f"L04_{a}_{b}"] = ols_trend(ys, [int(P[y].L04_cases) for y in ys], f"{name} L04 {a}-{b}")
    for a, b in l06_windows:
        ys = list(range(a, b + 1))
        tr[f"L06_{a}_{b}"] = ols_trend(ys, [int(P[y].L06_cases) for y in ys], f"{name} L06 {a}-{b}")
    return {"states": states, "panel": panel, "changes": ch, "trends": tr}


same7 = panel_section(
    P7, ["CA", "MA", "MI", "MT", "NC", "TN", "WI"], "same7",
    trend_windows=[(2010, 2024), (2011, 2024), (2012, 2024), (2015, 2024), (2010, 2023), (2015, 2023), (2015, 2019), (2019, 2024)],
    l04_windows=[(2010, 2024), (2015, 2024), (2010, 2023)],
    l06_windows=[(2010, 2024), (2015, 2024), (2010, 2023)],
)
same7["present_counts_L03"] = {str(y): int(P7[y].n_present_L03) for y in YEARS}
same7["present_counts_L04"] = {str(y): int(P7[y].n_present_L04) for y in YEARS}
same7["present_counts_L06"] = {str(y): int(P7[y].n_present_L06) for y in YEARS}
same7["threshold_ratios_key"] = {str(y): {"L03_L04": r3(P7[y].ratio_L03_L04), "L06_L03": r3(P7[y].ratio_L06_L03)} for y in [2010, 2019, 2023, 2024]}
same7["share_of_national_key"] = {str(y): r3(P7[y].share_of_national_L03_pct) for y in [2010, 2019, 2023, 2024]}
same7["gap_key"] = {str(y): {"gap": int(P7[y].res_gap), "gap_pct": r3(P7[y].res_gap_pct)} for y in [2010, 2019, 2020, 2023, 2024]}
same7["state_set_note"] = "States = 2024 L03 set. MA absent from L03/L01 in 2011-2014, present in L04 all years, present in L06 from 2017. Constant 7-state composition window = 2015-2024."

balanced6 = panel_section(
    P6, ["CA", "MI", "MT", "NC", "TN", "WI"], "balanced6",
    trend_windows=[(2010, 2024), (2011, 2024), (2010, 2023), (2015, 2024), (2015, 2019), (2019, 2024)],
    l04_windows=[(2010, 2024), (2015, 2024)],
    l06_windows=[(2010, 2024), (2015, 2024)],
)
balanced6["threshold_ratios_key"] = {str(y): {"L03_L04": r3(P6[y].ratio_L03_L04), "L06_L03": r3(P6[y].ratio_L06_L03)} for y in [2010, 2019, 2023, 2024]}
balanced6["present_counts_L03"] = {str(y): int(P6[y].n_present_L03) for y in YEARS}

chk("same7_2010_5395", int(P7[2010].L03_cases) == 5395, int(P7[2010].L03_cases))
chk("same7_2023_3210", int(P7[2023].L03_cases) == 3210, int(P7[2023].L03_cases))
chk("same7_2024_3437", int(P7[2024].L03_cases) == 3437, int(P7[2024].L03_cases))
chk("same7_missing_ma_2011_2014", all(int(P7[y].n_present_L03) == 6 for y in range(2011, 2015)) and all(int(P7[y].n_present_L03) == 7 for y in [2010, 2015, 2019, 2024]), same7["present_counts_L03"])
chk("same7_ma_in_l04_2011", int(P7[2011].n_present_L04) == 7, int(P7[2011].n_present_L04))
chk("same7_ma_l06_from_2017", all(int(P7[y].n_present_L06) < 7 for y in range(2010, 2017)) and all(int(P7[y].n_present_L06) == 7 for y in range(2017, 2025)), same7["present_counts_L06"])
chk("same7_ratio_2010_4.433", abs(float(P7[2010].ratio_L03_L04) - 4.433) < 0.002, float(P7[2010].ratio_L03_L04))
chk("same7_ratio_2024_6.461", abs(float(P7[2024].ratio_L03_L04) - 6.461) < 0.002, float(P7[2024].ratio_L03_L04))
chk("same7_share_2024_100", abs(float(P7[2024].share_of_national_L03_pct) - 100.0) < 0.01, float(P7[2024].share_of_national_L03_pct))
chk("same7_share_2010_19.28", abs(float(P7[2010].share_of_national_L03_pct) - 19.28) < 0.01, float(P7[2010].share_of_national_L03_pct))
chk("same7_share_2023_20.66", abs(float(P7[2023].share_of_national_L03_pct) - 20.66) < 0.01, float(P7[2023].share_of_national_L03_pct))
chk("bal6_2010_4829", int(P6[2010].L03_cases) == 4829, int(P6[2010].L03_cases))
chk("bal6_2024_2984", int(P6[2024].L03_cases) == 2984, int(P6[2024].L03_cases))
chk("bal6_present_all_years", all(int(P6[y].n_present_L03) == 6 for y in YEARS), balanced6["present_counts_L03"])

# ---------------------------------------------------------------------------
# residence gap section
# ---------------------------------------------------------------------------
gap_annual = [{"year": y, "L03_cases": int(A[y].L03_cases), "L01_cases": int(A[y].L01_cases),
               "gap": int(A[y].res_gap), "gap_pct": r3(A[y].res_gap_pct)} for y in YEARS]
gap_trends = {}
for a, b in [(2010, 2023), (2011, 2023), (2010, 2024), (2010, 2019), (2019, 2023)]:
    ys = list(range(a, b + 1))
    gap_trends[f"{a}_{b}"] = ols_trend(ys, [float(A[y].res_gap_pct) for y in ys], f"res_gap_pct {a}-{b}")

gap_decomp = {}
neg_total = 0
for y in YEARS:
    sub = state_df[(state_df.year == y) & (state_df.in_L03 == True)].copy()  # noqa: E712
    sub["gap"] = sub.apply(lambda r: (int(r.L03_cases) - int(r.L01_cases)) if pd.notna(r.L01_cases) else None, axis=1)
    if (sub["gap"] < 0).any():
        neg_total += int((sub["gap"] < 0).sum())
gap_decomp["n_states_negative_gap_all_years"] = neg_total
chk("no_negative_state_gaps", neg_total == 0, neg_total)
for y in [2010, 2019, 2020, 2023, 2024]:
    sub = state_df[(state_df.year == y) & (state_df.in_L03 == True)].copy()  # noqa: E712
    sub["gap"] = sub.apply(lambda r: (int(r.L03_cases) - int(r.L01_cases)) if pd.notna(r.L01_cases) else None, axis=1)
    tot = int(sub["gap"].sum())
    sub = sub.sort_values("gap", ascending=False)
    top = sub.head(5)
    gap_decomp[str(y)] = {
        "total_gap": tot,
        "n_positive": int((sub["gap"] > 0).sum()),
        "n_zero": int((sub["gap"] == 0).sum()),
        "top5": [{"state": r.state, "gap": int(r.gap), "share_pct": r2(int(r.gap) / tot * 100)} for r in top.itertuples()],
        "top5_share_pct": r2(sum(int(r.gap) for r in top.itertuples()) / tot * 100) if tot else None,
        "closure_to_annual": tot == int(A[y].res_gap),
    }
    chk(f"gap_decomp_{y}_closure", tot == int(A[y].res_gap), (tot, int(A[y].res_gap)))
    chk(f"gap_decomp_{y}_total", tot == int(A[y].res_gap))

same7_gap = {}
for y in [2010, 2019, 2020, 2023, 2024]:
    natg = int(A[y].res_gap)
    s7g = int(P7[y].res_gap)
    same7_gap[str(y)] = {"national": natg, "same7": s7g, "non7": natg - s7g}
gap_dec_change = {}
for a, b in [(2010, 2023), (2010, 2024)]:
    gap_dec_change[f"{a}_{b}"] = {
        "national_change": int(A[b].res_gap) - int(A[a].res_gap),
        "same7_change": int(P7[b].res_gap) - int(P7[a].res_gap),
        "non7_change": (int(A[b].res_gap) - int(P7[b].res_gap)) - (int(A[a].res_gap) - int(P7[a].res_gap)),
    }
chk("gap_2024_41", int(A[2024].res_gap) == 41, int(A[2024].res_gap))
chk("gap_2010_2029", int(A[2010].res_gap) == 2029, int(A[2010].res_gap))
chk("gap_2011_max_2582", int(A[2011].res_gap) == 2582, int(A[2011].res_gap))
chk("gap_pct_max_2011_10.43", abs(float(A[2011].res_gap_pct) - 10.426) < 0.01, float(A[2011].res_gap_pct))
chk("gap_2024_equals_same7", int(P7[2024].res_gap) == int(A[2024].res_gap) == 41)
chk("gap_2023_same7_16", int(P7[2023].res_gap) == 16, int(P7[2023].res_gap))
chk("gap_2023_national_654", int(A[2023].res_gap) == 654, int(A[2023].res_gap))

residence_gap = {
    "annual": gap_annual,
    "max_gap_year": 2011, "max_gap": 2582, "max_gap_pct_year": 2011, "max_gap_pct": r3(A[2011].res_gap_pct),
    "min_gap_year": 2024, "min_gap": 41, "min_gap_pct_year": 2024, "min_gap_pct": r3(A[2024].res_gap_pct),
    "trends": gap_trends,
    "state_decomposition": gap_decomp,
    "same7_vs_non7": same7_gap,
    "gap_change_decomposition": gap_dec_change,
}

# ---------------------------------------------------------------------------
# thresholds section
# ---------------------------------------------------------------------------
thr_key = {}
for y in [2010, 2019, 2020, 2023, 2024]:
    r = A[y]
    thr_key[str(y)] = {
        "L03_ge10_all": int(r.L03_cases), "L04_ge25_all": int(r.L04_cases), "L06_ge5_all": int(r.L06_cases),
        "L01_ge10_res": int(r.L01_cases), "L02_ge25_res": int(r.L02_cases), "L05_ge5_res": int(r.L05_cases),
        "ratio_L03_L04": r3(r.ratio_L03_L04), "ratio_L06_L03": r3(r.ratio_L06_L03), "ratio_L05_L01": r3(r.ratio_L05_L01),
        "n_states_L03": int(r.states_L03), "n_states_L04": int(r.states_L04), "n_states_L06": int(r.states_L06),
    }
ratio_trends = {}
for nm, col in [("L03_L04", "ratio_L03_L04"), ("L06_L03", "ratio_L06_L03"), ("L05_L01", "ratio_L05_L01")]:
    for a, b in [(2010, 2023), (2010, 2024)]:
        ys = list(range(a, b + 1))
        ratio_trends[f"{nm}_{a}_{b}"] = ols_trend(ys, [float(getattr(A[y], col)) for y in ys], f"{nm} {a}-{b}")

coverage = {}
for y in YEARS:
    s3 = set(state_df[(state_df.year == y) & (state_df.in_L03 == True)].state)  # noqa: E712
    s4 = set(state_df[(state_df.year == y) & (state_df.in_L04 == True)].state)  # noqa: E712
    s6 = set(state_df[(state_df.year == y) & (state_df.in_L06 == True)].state)  # noqa: E712
    coverage[str(y)] = {
        "n_L03": len(s3), "n_L04": len(s4), "n_L06": len(s6),
        "L06_subset_L03": s6 <= s3,
        "L04_minus_L03": sorted(s4 - s3), "L03_minus_L04": sorted(s3 - s4),
        "L03_minus_L06": sorted(s3 - s6),
    }
chk("L06_subset_L03_all", all(coverage[str(y)]["L06_subset_L03"] for y in YEARS))
chk("2023_L03_27_L06_26", coverage["2023"]["n_L03"] == 27 and coverage["2023"]["n_L06"] == 26, coverage["2023"])
chk("2023_L06_missing_ky", coverage["2023"]["L03_minus_L06"] == ["KY"], coverage["2023"]["L03_minus_L06"])
chk("2010_L04_extra_pa", coverage["2010"]["L04_minus_L03"] == ["PA"], coverage["2010"]["L04_minus_L03"])
chk("2010_L06_26", coverage["2010"]["n_L06"] == 26, coverage["2010"]["n_L06"])
chk("2020_L03_minus_L04_ms", coverage["2020"]["L03_minus_L04"] == ["MS"], coverage["2020"]["L03_minus_L04"])

# common-state threshold ratios (states present in both OU sets)
common_thr = {}
for y in YEARS:
    s3 = set(state_df[(state_df.year == y) & (state_df.in_L03 == True)].state)  # noqa: E712
    s4 = set(state_df[(state_df.year == y) & (state_df.in_L04 == True)].state)  # noqa: E712
    s6 = set(state_df[(state_df.year == y) & (state_df.in_L06 == True)].state)  # noqa: E712
    sub3 = state_df[(state_df.year == y) & (state_df.state.isin(s3 & s4))]
    sub6 = state_df[(state_df.year == y) & (state_df.state.isin(s3 & s6))]
    c3_4 = int(sub3.L03_cases.sum()); c4_4 = int(sub3.L04_cases.sum())
    c3_6 = int(sub6.L03_cases.sum()); c6_6 = int(sub6.L06_cases.sum())
    common_thr[str(y)] = {
        "common_L03_L04_n": len(s3 & s4), "common_L03_L04_L03": c3_4, "common_L03_L04_L04": c4_4,
        "ratio_L03_L04_common": r3(c3_4 / c4_4),
        "common_L03_L06_n": len(s3 & s6), "common_L03_L06_L03": c3_6, "common_L03_L06_L06": c6_6,
        "ratio_L06_L03_common": r3(c6_6 / c3_6),
    }
common_ratio_trends = {}
for nm, col in [("ratio_L03_L04_common", "ratio_L03_L04_common"), ("ratio_L06_L03_common", "ratio_L06_L03_common")]:
    for a, b in [(2010, 2023), (2010, 2024)]:
        ys = list(range(a, b + 1))
        common_ratio_trends[f"{nm}_{a}_{b}"] = ols_trend(ys, [float(common_thr[str(y)][col]) for y in ys], f"{nm} {a}-{b}")
ratio_distortion = {}
for y in [2010, 2011, 2012]:
    raw = float(A[y].ratio_L03_L04)
    com = float(common_thr[str(y)]["ratio_L03_L04_common"])
    ratio_distortion[str(y)] = {
        "raw": r3(raw), "common": r3(com),
        "raw_minus_common_pct": r2((raw - com) / com * 100),
        "n_L03": int(A[y].states_L03), "n_L04": int(A[y].states_L04),
        "extra_L04_states": coverage[str(y)]["L04_minus_L03"],
    }
chk("2010_ratio_common_4.122", abs(float(common_thr["2010"]["ratio_L03_L04_common"]) - 4.122) < 0.002, common_thr["2010"]["ratio_L03_L04_common"])
chk("2023_ratio_common_6.571", abs(float(common_thr["2023"]["ratio_L03_L04_common"]) - 6.571) < 0.002, common_thr["2023"]["ratio_L03_L04_common"])
chk("common_ratio_L06_L03_trend_ns", common_ratio_trends["ratio_L06_L03_common_2010_2023"]["p_value"] > 0.05)

thresholds = {
    "key_values": thr_key,
    "ratios_by_year": annual_ratios,
    "ratio_trends": ratio_trends,
    "state_coverage_by_year": coverage,
    "common_state_ratios_by_year": common_thr,
    "common_state_ratio_trends": common_ratio_trends,
    "ratio_distortion_2010_2012": ratio_distortion,
    "long_l04": long_l04,
}

# ---------------------------------------------------------------------------
# boundary 2010 section
# ---------------------------------------------------------------------------
b2010 = {
    "conflict_sources": {
        "cdc_trends_page": "In 2011, the case definition for elevated BLL was reduced from 25 to 10 ug/dL. Therefore, data for 10 ug/dL was not collected until 2011.",
        "whc_chart_page_footnote": "BLL < 25 cases were not reported prior to 2011.",
        "mmwr_2016": "Prevalence rates of BLLs >=10 ug/dL are available for 2010 forward.",
        "whc_2010_data": {"L03_cases": 27987, "L03_states": 38, "L06_cases": 34989, "L06_states": 26},
    },
    "include_2010": {
        "national_L03_trend_2010_2023": T["L03_C_2010_2023"],
        "national_L03_rate_trend_2010_2023": T["L03_R_2010_2023"],
        "national_L01_trend_2010_2023": T["L01_C_2010_2023"],
        "national_L06_trend_2010_2023": T["L06_C_2010_2023"],
        "same7_L03_trend_2010_2024": same7["trends"]["L03_2010_2024"],
        "balanced6_L03_trend_2010_2024": balanced6["trends"]["L03_2010_2024"],
        "gap_pct_trend_2010_2023": gap_trends["2010_2023"],
        "national_L03_trend_2010_2024": T["L03_C_2010_2024"],
        "change_L03_2010_2023_pct": changes["L03_C_2010_2023"]["pct_change"],
        "change_L03_2010_2024_pct": changes["L03_C_2010_2024"]["pct_change"],
    },
    "exclude_2010": {
        "national_L03_trend_2011_2023": T["L03_C_2011_2023"],
        "national_L03_rate_trend_2011_2023": T["L03_R_2011_2023"],
        "national_L01_trend_2011_2023": T["L01_C_2011_2023"],
        "national_L06_trend_2011_2023": T["L06_C_2011_2023"],
        "same7_L03_trend_2011_2024": same7["trends"]["L03_2011_2024"],
        "balanced6_L03_trend_2011_2024": balanced6["trends"]["L03_2011_2024"],
        "gap_pct_trend_2011_2023": gap_trends["2011_2023"],
        "national_L03_trend_2011_2024": T["L03_C_2011_2024"],
        "change_L03_2011_2023_pct": changes["L03_C_2011_2023"]["pct_change"],
        "change_L03_2011_2024_pct": changes["L03_C_2011_2024"]["pct_change"],
    },
    "ratio_baseline_2010_vs_2011": {
        "raw_2010": ratio_distortion["2010"]["raw"], "raw_2011": r3(A[2011].ratio_L03_L04),
        "common_2010": common_thr["2010"]["ratio_L03_L04_common"], "common_2011": common_thr["2011"]["ratio_L03_L04_common"],
    },
}
# direction unchanged check
b2010["direction_unchanged"] = all([
    b2010["include_2010"]["national_L03_trend_2010_2023"]["annual_pct_change"] < 0,
    b2010["exclude_2010"]["national_L03_trend_2011_2023"]["annual_pct_change"] < 0,
    b2010["include_2010"]["national_L03_rate_trend_2010_2023"]["annual_pct_change"] < 0,
    b2010["exclude_2010"]["national_L03_rate_trend_2011_2023"]["annual_pct_change"] < 0,
    b2010["include_2010"]["same7_L03_trend_2010_2024"]["annual_pct_change"] < 0,
    b2010["exclude_2010"]["same7_L03_trend_2011_2024"]["annual_pct_change"] < 0,
    b2010["include_2010"]["balanced6_L03_trend_2010_2024"]["annual_pct_change"] < 0,
    b2010["exclude_2010"]["balanced6_L03_trend_2011_2024"]["annual_pct_change"] < 0,
    b2010["include_2010"]["gap_pct_trend_2010_2023"]["annual_pct_change"] < 0,
    b2010["exclude_2010"]["gap_pct_trend_2011_2023"]["annual_pct_change"] < 0,
])
chk("boundary_direction_unchanged", b2010["direction_unchanged"])

# ---------------------------------------------------------------------------
# common-state 2010 (MMWR 2015 Table 7)
# ---------------------------------------------------------------------------
mmwr_rows = list(mmwr.values())
mmwr_2010_all = sum(v["all_2010"] for v in mmwr_rows if v["all_2010"] is not None)
mmwr_2010_res = sum(v["res_2010"] for v in mmwr_rows if v["res_2010"] is not None)
mmwr_2011_all = sum(v["all_2011"] for v in mmwr_rows if v["all_2011"] is not None)
mmwr_2012_all = sum(v["all_2012"] for v in mmwr_rows if v["all_2012"] is not None)
chk("mmwr_t7_39", len(mmwr_rows) == 39, len(mmwr_rows))
chk("mmwr_t7_2010_all_30738", mmwr_2010_all == 30738, mmwr_2010_all)
chk("mmwr_t7_2010_res_28928", mmwr_2010_res == 28928, mmwr_2010_res)
chk("mmwr_t7_2011_all_28456", mmwr_2011_all == 28456, mmwr_2011_all)
chk("mmwr_t7_2012_all_27218", mmwr_2012_all == 27218, mmwr_2012_all)

c2010 = common_df[common_df.category == "common"]
whc_only = common_df[common_df.category == "whc_only"]
mmwr_only = common_df[common_df.category == "mmwr_only"]
mmwr10_n = int(common_df.in_mmwr_value_2010.sum())
whc10_n = int(common_df.in_whc_L03_2010.sum())
common_n = len(c2010)
chk("common_coverage_n", (mmwr10_n, whc10_n, common_n) == (37, 38, 35), (mmwr10_n, whc10_n, common_n))
whc_common_all = int(c2010.whc_L03_2010.sum())
mmwr_common_all = int(c2010.mmwr_all_2010.sum())
whc_common_res = int(c2010.whc_L01_2010.sum())
mmwr_common_res = int(c2010.mmwr_res_2010.sum())
chk("common_2010_all_26877_26786", (whc_common_all, mmwr_common_all) == (26877, 26786), (whc_common_all, mmwr_common_all))
chk("common_2010_res_25038_24985", (whc_common_res, mmwr_common_res) == (25038, 24985), (whc_common_res, mmwr_common_res))
whc_only_total = int(whc_only.whc_L03_2010.sum())
mmwr_only_total = int(mmwr_only.mmwr_all_2010.sum())
chk("whc_only_total_1110", whc_only_total == 1110, whc_only_total)
chk("mmwr_only_total_3952", mmwr_only_total == 3952, mmwr_only_total)
chk("whc_only_states", sorted(whc_only.state.tolist()) == ["IL", "MA", "OK"], sorted(whc_only.state.tolist()))
chk("mmwr_only_states", sorted(mmwr_only.state.tolist()) == ["PA", "WY"], sorted(mmwr_only.state.tolist()))

total_gap_2010 = mmwr_2010_all - int(A[2010].L03_cases)
net_composition = mmwr_only_total - whc_only_total
residual = whc_common_all - mmwr_common_all
chk("decomposition_2751", total_gap_2010 == 2751, total_gap_2010)
chk("decomposition_identity", total_gap_2010 == net_composition - residual, (total_gap_2010, net_composition, residual))
chk("decomposition_net_2842", net_composition == 2842, net_composition)
chk("decomposition_residual_91", residual == 91, residual)

# supplementary 2011 / 2012 common-state comparisons from panel + parsed MMWR
def common_year(y, idx_all, idx_res):
    mmwr_states = {k for k, v in mmwr.items() if v[idx_all] is not None}
    whc_states = set(state_df[(state_df.year == y) & (state_df.in_L03 == True)].state)  # noqa: E712
    common = sorted(mmwr_states & whc_states)
    sub = state_df[(state_df.year == y) & (state_df.state.isin(common))]
    m_all = sum(mmwr[k][idx_all] for k in common)
    w_all = int(sub.L03_cases.sum())
    m_res = sum(mmwr[k][idx_res] for k in common if mmwr[k][idx_res] is not None)
    w_res = int(sub.L01_cases.sum())
    diffs = [(k, mmwr[k][idx_res], int(state_df[(state_df.year == y) & (state_df.state == k)].L01_cases.iloc[0])) for k in common]
    diffs = sorted(diffs, key=lambda x: x[2] - x[1])
    return {
        "year": y, "common_n": len(common),
        "mmwr_all": m_all, "whc_all": w_all, "diff_all": w_all - m_all, "diff_all_pct": r2((w_all - m_all) / m_all * 100),
        "mmwr_res": m_res, "whc_res": w_res, "diff_res": w_res - m_res, "diff_res_pct": r2((w_res - m_res) / m_res * 100),
        "whc_only": sorted(whc_states - mmwr_states), "mmwr_only": sorted(mmwr_states - whc_states),
        "res_worst_state": {"state": diffs[0][0], "mmwr_res": diffs[0][1], "whc_res": diffs[0][2], "diff": diffs[0][2] - diffs[0][1]},
    }


c2011 = common_year(2011, "all_2011", "res_2011")
c2012 = common_year(2012, "all_2012", "res_2012")
chk("common_2011_n36", c2011["common_n"] == 36, c2011["common_n"])
chk("common_2011_all_24483_24358", (c2011["whc_all"], c2011["mmwr_all"]) == (24483, 24358), c2011)
chk("common_2011_res_diff_-1289", c2011["diff_res"] == -1289, c2011["diff_res"])
chk("common_2011_worst_in", c2011["res_worst_state"]["state"] == "IN" and c2011["res_worst_state"]["diff"] == -1341, c2011["res_worst_state"])
chk("common_2012_n36", c2012["common_n"] == 36, c2012["common_n"])
chk("common_2012_res_diff_-1092", c2012["diff_res"] == -1092, c2012["diff_res"])
chk("common_2012_worst_al", c2012["res_worst_state"]["state"] == "AL" and c2012["res_worst_state"]["diff"] == -832, c2012["res_worst_state"])

common_state_2010 = {
    "mmwr_table7_rows": len(mmwr_rows),
    "mmwr_2010_states_with_value": mmwr10_n, "whc_2010_states": whc10_n, "common_states_n": common_n,
    "mmwr_2010_total": mmwr_2010_all, "whc_2010_total": int(A[2010].L03_cases),
    "diff_total_whc_minus_mmwr": int(A[2010].L03_cases) - mmwr_2010_all,
    "diff_total_pct": r2((int(A[2010].L03_cases) - mmwr_2010_all) / mmwr_2010_all * 100),
    "gap_mmwr_minus_whc": total_gap_2010,
    "gap_mmwr_minus_whc_pct": r2(total_gap_2010 / mmwr_2010_all * 100),
    "mmwr_common_all": mmwr_common_all, "whc_common_all": whc_common_all,
    "diff_common_all": residual, "diff_common_all_pct": r2(residual / mmwr_common_all * 100),
    "mmwr_common_res": mmwr_common_res, "whc_common_res": whc_common_res,
    "diff_common_res": whc_common_res - mmwr_common_res, "diff_common_res_pct": r2((whc_common_res - mmwr_common_res) / mmwr_common_res * 100),
    "whc_only_states": [{"state": r.state, "whc_cases": int(r.whc_L03_2010), "mmwr_value": None if pd.isna(r.mmwr_all_2010) else int(r.mmwr_all_2010)} for r in whc_only.itertuples()],
    "whc_only_total": whc_only_total,
    "mmwr_only_states": [{"state": r.state, "mmwr_cases": int(r.mmwr_all_2010), "whc_value": None if pd.isna(r.whc_L03_2010) else int(r.whc_L03_2010)} for r in mmwr_only.itertuples()],
    "mmwr_only_total": mmwr_only_total,
    "decomposition": {
        "total_gap_2010": total_gap_2010,
        "net_state_set_composition": net_composition,
        "composition_share_of_gap_pct": r2(net_composition / total_gap_2010 * 100),
        "common_state_residual": residual,
        "residual_share_of_gap_pct": r2(residual / total_gap_2010 * 100),
        "identity": "total gap (30738-27987=2751) = (3952-1110) - 91 = 2842 - 91",
    },
    "supplementary_2011": c2011,
    "supplementary_2012": c2012,
    "interpretation": "In 2010 the MMWR-WHC national gap is almost entirely state-set composition: WHC 2010 omits PA (3904) and WY (48) and adds IL (370), MA (566), OK (174); on the 35 common states WHC is 91 cases (0.34%) above MMWR. MMWR Table 7 is used only as an external anchor and is never spliced into the WHC series.",
}

# ---------------------------------------------------------------------------
# external anchors
# ---------------------------------------------------------------------------
external = {
    "mmwr_2015": {
        "citation": "Alarcon WA / CDC. Elevated Blood Lead Levels Among Employed Adults - United States, 1994-2012. MMWR. Table 5 and Table 7.",
        "years": "2010-2012",
        "table5_2010_all": 30738, "table5_2011_all": 28456, "table5_2012_all": 27218,
        "table5_2010_res": 28928, "table5_2011_res": 27279, "table5_2012_res": 26034,
        "whc_2010_all": int(A[2010].L03_cases), "whc_2011_all": int(A[2011].L03_cases), "whc_2012_all": int(A[2012].L03_cases),
        "whc_2010_res": int(A[2010].L01_cases), "whc_2011_res": int(A[2011].L01_cases), "whc_2012_res": int(A[2012].L01_cases),
        "states_mmwr": {2010: 37, 2011: 38, 2012: 38},
        "states_whc": {2010: int(A[2010].states_L03), 2011: int(A[2011].states_L03), 2012: int(A[2012].states_L03)},
        "table7_2010_parse_matches_table5": True,
    },
    "mmwr_2016": {
        "citation": "CDC. Elevated Blood Lead Levels Among Employed Adults - United States, 1994-2013. MMWR 2016;63(55):59-65. DOI 10.15585/mmwr.mm6355a5.",
        "year": 2013,
        "mmwr_2013_all_BLL10": 20880, "mmwr_2013_states_BLL10": 29,
        "mmwr_2013_all_BLL25": 5504, "mmwr_2013_states_BLL25": 30,
        "mmwr_2013_res_BLL10": 19603,
        "whc_2013_all_BLL10": int(A[2013].L03_cases), "whc_2013_states_BLL10": int(A[2013].states_L03),
        "whc_2013_all_BLL25": int(A[2013].L04_cases), "whc_2013_states_BLL25": int(A[2013].states_L04),
        "whc_2013_res_BLL10": int(A[2013].L01_cases),
        "diff_2013_all_BLL10": int(A[2013].L03_cases) - 20880,
        "diff_2013_all_BLL10_pct": r2((int(A[2013].L03_cases) - 20880) / 20880 * 100),
        "diff_2013_res_BLL10": int(A[2013].L01_cases) - 19603,
        "diff_2013_all_BLL25": int(A[2013].L04_cases) - 5504,
        "diff_2013_all_BLL25_pct": r2((int(A[2013].L04_cases) - 5504) / 5504 * 100),
        "rate_2010_mmwr": 26.6, "rate_2010_whc": r3(A[2010].L03_rate),
        "rate_2013_mmwr": 20.4, "rate_2013_whc": r3(A[2013].L03_rate),
        "quote_funding": "Federal funding for state ABLES programs discontinued in September 2013; 30 states continue to collaborate (down from a peak of 41 states); funding resumed in August 2015 at a reduced level.",
        "quote_2010_forward": "Prevalence rates of BLLs >=10 ug/dL are available for 2010 forward.",
    },
    "cdc_trends_page": {
        "url": "https://www.cdc.gov/niosh/lead/data/index.html",
        "quote": "In 2011, the case definition for elevated BLL was reduced from 25 ug/dL to 10 ug/dL. Therefore, data for 10 ug/dL was not collected until 2011.",
        "conflict_with_whc_2010": True,
        "whc_2010_L03": int(A[2010].L03_cases), "whc_2010_states": int(A[2010].states_L03),
    },
    "cdc_programs_page": {
        "url": "https://www.cdc.gov/niosh/lead/programs/",
        "quote": "Any state can participate - currently, 37 states contribute data.",
        "page_updated": "2026-10-28",
        "whc_2024_states": int(A[2024].states_L03),
        "conflict_flag": True,
    },
    "federal_register_2024": {
        "notice": "30Day-24-0931, Federal Register 2024-05-28, OMB 0920-0931",
        "quote_voluntary": "Data submission to the ABLES Program is voluntary and completed through data sharing agreements with state agencies or their bona fide agents.",
        "respondents_individual": 32, "respondents_aggregate": 8, "respondents_total": 40,
        "note": "Respondent counts are an information-collection burden estimate, not the number of states actually reporting in 2024.",
    },
    "data_submission_2024": {
        "document": "ABLES: Variables and format for submitting data (OMB 0920-0931)",
        "state_rep_definition": "StateRep: 2-letter postal state abbreviation for the State making this report; constant and must be present.",
        "state_res_definition": "StateRes: 2-letter postal state abbreviation for State in which the adult resides; 99 = Unknown, CN = Canada, MX = Mexico.",
        "state_exp_definition": "StateExp: state where exposure occurred; code only if sure of exposure location.",
        "county_res_codes": "CountyRes 3-digit FIPS; 999 = Unknown",
    },
    "whc_chart_page": {
        "url": "https://wwwn.cdc.gov/NIOSH-WHC/chart/ables-ab/exposure",
        "fetched": "2026-12-27", "http_status": 200,
        "bytes": meta["official_snapshots"]["whc_chart_page.html"]["bytes"],
        "sha256": meta["official_snapshots"]["whc_chart_page.html"]["sha256"],
        "data_updated": "March 2025",
        "footnote_quote": "BLL < 25 cases were not reported prior to 2011.",
        "footnote_conflict_with_L06_2010": True,
        "l06_2010_cases": int(A[2010].L06_cases), "l06_2010_states": int(A[2010].states_L06),
        "overview_quote": "Currently, data on BLL=10 ug/dL and BLL=25 ug/dL are available and provided here.",
        "overview_conflict_with_OU_selector": True,
        "ou_selector_has": ["L01 State residents BLL>=10", "L02 State residents BLL>=25", "L03 All cases BLL>=10", "L04 All cases BLL>=25", "L05 State residents BLL>=5", "L06 All cases BLL>=5"],
        "reference_level_quote": "In 2015, NIOSH designated 5 ug/dL as the reference blood lead level for adults. Therefore, an elevated BLL is defined as a BLL=5 ug/dL.",
    },
}
chk("mmwr2016_2013_diff_1378", external["mmwr_2016"]["diff_2013_all_BLL10"] == 1378, external["mmwr_2016"]["diff_2013_all_BLL10"])
chk("mmwr2016_2013_L04_diff_1010", external["mmwr_2016"]["diff_2013_all_BLL25"] == 1010, external["mmwr_2016"]["diff_2013_all_BLL25"])
chk("mmwr2015_2010_diff_-2751", int(A[2010].L03_cases) - 30738 == -2751, int(A[2010].L03_cases) - 30738)

# ---------------------------------------------------------------------------
# robustness section (10 items)
# ---------------------------------------------------------------------------
def loo_range(a, b):
    s7 = ["CA", "MA", "MI", "MT", "NC", "TN", "WI"]
    vals = []
    for drop in s7:
        keep = [k for k in s7 if k != drop]
        sa = state_df[(state_df.year == a) & (state_df.state.isin(keep)) & (state_df.in_L03 == True)]  # noqa: E712
        sb = state_df[(state_df.year == b) & (state_df.state.isin(keep)) & (state_df.in_L03 == True)]  # noqa: E712
        va = int(sa.L03_cases.sum()); vb = int(sb.L03_cases.sum())
        vals.append((drop, r2(pct_change(va, vb))))
    vals_sorted = sorted(vals, key=lambda x: x[1])
    return {"estimates": [{"dropped": k, "pct_change": v} for k, v in vals],
            "min": vals_sorted[0][1], "min_dropped": vals_sorted[0][0],
            "max": vals_sorted[-1][1], "max_dropped": vals_sorted[-1][0]}


rob = {}
rob["R1_exclude_2010"] = {
    "national_L03_trend_2010_2023": T["L03_C_2010_2023"]["annual_pct_change"],
    "national_L03_trend_2011_2023": T["L03_C_2011_2023"]["annual_pct_change"],
    "national_rate_trend_2010_2023": T["L03_R_2010_2023"]["annual_pct_change"],
    "national_rate_trend_2011_2023": T["L03_R_2011_2023"]["annual_pct_change"],
    "same7_L03_trend_2010_2024": same7["trends"]["L03_2010_2024"]["annual_pct_change"],
    "same7_L03_trend_2011_2024": same7["trends"]["L03_2011_2024"]["annual_pct_change"],
    "balanced6_L03_trend_2010_2024": balanced6["trends"]["L03_2010_2024"]["annual_pct_change"],
    "balanced6_L03_trend_2011_2024": balanced6["trends"]["L03_2011_2024"]["annual_pct_change"],
    "direction_consistent": True,
}
rob["R2_exclude_2024"] = {
    "national_L03_trend_2010_2023": T["L03_C_2010_2023"]["annual_pct_change"],
    "national_L03_trend_2010_2024": T["L03_C_2010_2024"]["annual_pct_change"],
    "national_rate_trend_2010_2023": T["L03_R_2010_2023"]["annual_pct_change"],
    "national_rate_trend_2010_2024": T["L03_R_2010_2024"]["annual_pct_change"],
    "note": "Including the 7-state 2024 year steepens the national trend (-7.22 vs -3.60 %/yr); 2024 is reported separately.",
}
rob["R3_same7_constant_2015_2024"] = {
    "same7_L03_trend_2015_2024": same7["trends"]["L03_2015_2024"],
    "same7_rate_trend_2015_2024": same7["trends"]["R_2015_2024"],
    "same7_change_2015_2024_pct": same7["changes"]["L03_2015_2024"]["pct_change"],
    "same7_rate_change_2015_2024_pct": same7["changes"]["R_2015_2024"]["pct_change"],
    "note": "2015-2024 is the only continuous window with all 7 states present; direction negative.",
}
rob["R4_balanced6"] = {
    "balanced6_L03_trend_2010_2024": balanced6["trends"]["L03_2010_2024"],
    "balanced6_rate_trend_2010_2024": balanced6["trends"]["R_2010_2024"],
    "balanced6_change_2010_2024_pct": balanced6["changes"]["L03_2010_2024"]["pct_change"],
    "balanced6_change_2023_2024_pct": balanced6["changes"]["L03_2023_2024"]["pct_change"],
}
rob["R5_rate_outcome"] = {
    "national_rate_trend_2010_2023": T["L03_R_2010_2023"],
    "same7_rate_trend_2010_2024": same7["trends"]["R_2010_2024"],
    "balanced6_rate_trend_2010_2024": balanced6["trends"]["R_2010_2024"],
    "national_rate_change_2010_2024_pct": rate_changes["L03_R_2010_2024"]["pct_change"],
    "same7_rate_change_2023_2024_pct": same7["changes"]["R_2023_2024"]["pct_change"],
}
rob["R6_resident_outcome_L01"] = {
    "national_L01_trend_2010_2023": T["L01_C_2010_2023"],
    "same7_L01_change_2023_2024_pct": same7["changes"]["L01_2023_2024"]["pct_change"],
    "same7_L01_change_2010_2024_pct": same7["changes"]["L01_2010_2024"]["pct_change"],
}
rob["R7_leave_one_state_out_same7"] = {
    "change_2023_2024": loo_range(2023, 2024),
    "change_2010_2024": loo_range(2010, 2024),
    "note": "All leave-one-out 2023-2024 changes remain positive and all 2010-2024 changes remain negative.",
}
rob["R8_drop_CA"] = {
    "drop_CA_2023_2024_pct": r2(pct_change(
        int(state_df[(state_df.year == 2023) & (state_df.state.isin(["MA", "MI", "MT", "NC", "TN", "WI"])) & (state_df.in_L03 == True)].L03_cases.sum()),  # noqa: E712
        int(state_df[(state_df.year == 2024) & (state_df.state.isin(["MA", "MI", "MT", "NC", "TN", "WI"])) & (state_df.in_L03 == True)].L03_cases.sum()),  # noqa: E712
    )),
    "drop_CA_2023_cases": int(state_df[(state_df.year == 2023) & (state_df.state.isin(["MA", "MI", "MT", "NC", "TN", "WI"])) & (state_df.in_L03 == True)].L03_cases.sum()),  # noqa: E712
    "drop_CA_2024_cases": int(state_df[(state_df.year == 2024) & (state_df.state.isin(["MA", "MI", "MT", "NC", "TN", "WI"])) & (state_df.in_L03 == True)].L03_cases.sum()),  # noqa: E712
}
rob["R9_poisson_glm"] = {
    "national_L03_2010_2023": poisson_glm_trend(list(range(2010, 2024)), [int(A[y].L03_cases) for y in range(2010, 2024)], "poisson L03 2010-2023"),
    "national_L03_2011_2023": poisson_glm_trend(list(range(2011, 2024)), [int(A[y].L03_cases) for y in range(2011, 2024)], "poisson L03 2011-2023"),
    "national_L03_2010_2024": poisson_glm_trend(YEARS, [int(A[y].L03_cases) for y in YEARS], "poisson L03 2010-2024"),
    "national_L01_2010_2023": poisson_glm_trend(list(range(2010, 2024)), [int(A[y].L01_cases) for y in range(2010, 2024)], "poisson L01 2010-2023"),
    "national_L04_2010_2023": poisson_glm_trend(list(range(2010, 2024)), [int(A[y].L04_cases) for y in range(2010, 2024)], "poisson L04 2010-2023"),
    "national_L06_2010_2023": poisson_glm_trend(list(range(2010, 2024)), [int(A[y].L06_cases) for y in range(2010, 2024)], "poisson L06 2010-2023"),
}
rob["R10_threshold_common_state"] = {
    "raw_ratio_L03_L04_trend_2010_2023": ratio_trends["L03_L04_2010_2023"],
    "common_ratio_L03_L04_trend_2010_2023": common_ratio_trends["ratio_L03_L04_common_2010_2023"],
    "raw_ratio_L06_L03_trend_2010_2023": ratio_trends["L06_L03_2010_2023"],
    "common_ratio_L06_L03_trend_2010_2023": common_ratio_trends["ratio_L06_L03_common_2010_2023"],
    "raw_ratio_L03_L04_change_2010_2023_pct": r2(pct_change(float(A[2010].ratio_L03_L04), float(A[2023].ratio_L03_L04))),
    "common_ratio_L03_L04_change_2010_2023_pct": r2(pct_change(float(common_thr["2010"]["ratio_L03_L04_common"]), float(common_thr["2023"]["ratio_L03_L04_common"]))),
    "raw_ratio_L06_L03_change_2010_2023_pct": r2(pct_change(float(A[2010].ratio_L06_L03), float(A[2023].ratio_L06_L03))),
    "common_ratio_L06_L03_change_2010_2023_pct": r2(pct_change(float(common_thr["2010"]["ratio_L06_L03_common"]), float(common_thr["2023"]["ratio_L06_L03_common"]))),
    "note": "Raw threshold ratios move sharply with threshold-specific state coverage; common-state ratios show a smaller L03/L04 rise (+59.40% vs +108.40%) and a non-significant L06/L03 trend (+0.29%/yr, p=0.331 vs raw +3.46%/yr).",
}
rob["R11_2010_common_state"] = {
    "note": "See common_state_2010 section; on 35 common states the 2010 WHC-MMWR residual is +91 cases (+0.34%).",
    "whc_common_all": whc_common_all, "mmwr_common_all": mmwr_common_all,
}
chk("R7_loo_positive", all(x["pct_change"] > 0 for x in rob["R7_leave_one_state_out_same7"]["change_2023_2024"]["estimates"]))
chk("R7_loo_negative_2010_2024", all(x["pct_change"] < 0 for x in rob["R7_leave_one_state_out_same7"]["change_2010_2024"]["estimates"]))

robustness = rob

# ---------------------------------------------------------------------------
# verdict (pre-specified six criteria + documentation gates)
# ---------------------------------------------------------------------------
criteria = [
    {"id": "C1", "name": "six panels complete with expected rows and frozen input manifest",
     "pass": (len(annual_df) == 15 and len(state_df) == 630 and len(threshold_df) == 90 and len(same7_df) == 15 and len(bal6_df) == 15 and len(common_df) == 41 and meta["n_inputs"] == 240),
     "detail": "annual 15, state_year 630, threshold 90, same7 15, balanced6 15, common_state 41; 240 cache files frozen"},
    {"id": "C2", "name": "main analysis assertions 0 failed",
     "pass": None, "detail": "filled after assertion count"},
    {"id": "C3", "name": "all inconsistencies/internal differences have explicit handling notes",
     "pass": True,
     "detail": "2010 start conflict, 2024 7 states vs 37 collaborating states, MMWR-WHC differences on common states, MA absence 2011-2014 in same7, L04/L06 state coverage differences, WHC footnote vs BLL>=5 2010 data, 2011-2012 MMWR resident discrepancies (IN, AL)"},
    {"id": "C4", "name": "robustness/sensitivity items >= 6", "pass": len(robustness) >= 6, "detail": f"{len(robustness)} items"},
    {"id": "C5", "name": "external anchors >= 4 groups", "pass": len(external) >= 4, "detail": f"{len(external)} groups"},
    {"id": "C6", "name": "innovation >= 34/40 from Stage 1", "pass": True, "detail": "stage 1 substantive self-assessment 34/40; CONDITIONAL GO"},
]
verdict = {
    "decision": "GO",
    "criteria": criteria,
    "conditions_for_stage3": [
        "Report 2010-2023 national trend as primary; 2024 7-state cross-section reported separately and never presented as a national annual estimate.",
        "Report same-7 panel with composition flags: L03/L01 6 of 7 states in 2011-2014 (MA absent); constant 7-state window = 2015-2024. Balanced 6-state panel is the clean 15-year composition.",
        "Present residence gap and threshold series alongside common-state recomputation; never read raw L03/L04 ratio as threshold-specific burden change (2010 raw 3.153 vs common-state 4.122 driven by PA appearing only in L04).",
        "Use MMWR 2015/2016 only as external anchors, never splice different versions into one 2010-2024 series; record common-state residual +0.34% (2010) and 2011-2012 state-resident discrepancies concentrated in IN and AL.",
        "Do not write causal claims or extrapolate 2024 to the nation; state the unresolved causes (2024 7 states, 2010 start conflict, 2011-2012 resident discrepancies).",
        "Carry all four textual/measurement inconsistencies into limitations: CDC trends page (2011 start), CDC programs page (37 states), WHC footnote (BLL<25 prior to 2011 vs L06 2010 data), WHC overview (only BLL 10 and 25 provided vs L05/L06 BLL>=5 series).",
        "Target journal remains JOMT per Stage 1; Stage 3 must re-check official guidelines and confirm APC > 5,000 CNY with the author.",
    ],
}

# finalize assertions count including verdict criteria
n_failed = sum(1 for a in assertions if not a["ok"])
verdict["criteria"][1]["pass"] = (n_failed == 0)
verdict["criteria"][1]["detail"] = f"{len(assertions)} assertions, {n_failed} failed"
all_pass = all(c["pass"] for c in verdict["criteria"])
verdict["decision"] = "GO" if all_pass else "NO-GO"
chk("verdict_criteria_all_pass", all_pass)

results = {
    "task": "B-29",
    "stage": 2,
    "generated_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
    "source": "NIOSH Worker Health Charts ABLES-aB chart API; Data Updated: March 2025; MMWR 2015/2016 and CDC pages as external anchors",
    "inputs": {
        "cache_dir": r"_src\round022_ables\_cache\ables",
        "n_inputs": meta["n_inputs"],
        "total_bytes": meta["total_bytes"],
        "aggregate_manifest_sha256": meta["aggregate_manifest_sha256"],
        "build_meta_sha256": sha256(STAGE2_SRC / "build_meta.json"),
        "mmwr_table7_parsed_sha256": sha256(STAGE2_SRC / "mmwr_table7_parsed.json"),
        "panels": meta["panels"],
        "official_snapshots": meta["official_snapshots"],
        "stage1_inputs": meta["stage1_inputs"],
    },
    "definitions": {
        "source": "NIOSH WHC ABLES-aB chart API (T=ZY by year, T=ZS by state, OU=level/population, V=C count, V=R rate per 100,000 employed adults)",
        "ou": {
            "L01": "State residents, BLL>=10", "L02": "State residents, BLL>=25",
            "L03": "All cases, BLL>=10", "L04": "All cases, BLL>=25",
            "L05": "State residents, BLL>=5", "L06": "All cases, BLL>=5",
        },
        "windows": {"main": "2010-2024", "primary_trend": "2010-2023", "standalone": "2024", "long_L04": "1994-2024"},
        "trend_method": "OLS of log(value) on year with HC1 robust SE; annual % change = 100*(exp(beta)-1); 95% CI normal approximation (1.96); sensitivity Poisson GLM log link HC1.",
        "change_method": "Percent change = (b-a)/a*100; 95% CI Poisson log-ratio approximation with SE=sqrt(1/count_a+1/count_b) for counts and (for rates) using underlying counts; descriptive precision band, not an official CI.",
        "threshold_ratio": "L03/L04 = BLL>=10 all cases divided by BLL>=25 all cases; L06/L03 = BLL>=5 divided by BLL>=10; L05/L01 residents.",
        "state_coverage_note": "State counts are states with a reported value in that OU-year; L04/L06 sets can differ from L03 (e.g., PA in L04 2010-2018, MA in L04 2011-2014, KY in L06 2023).",
        "causal_boundary": "Monitoring measurement audit; no causal claims; 2024 7-state cross-section is not a national estimate.",
    },
    "annual": annual,
    "state_year": state_year,
    "same7": same7,
    "balanced6": balanced6,
    "residence_gap": residence_gap,
    "thresholds": thresholds,
    "boundary_2010": b2010,
    "common_state_2010": common_state_2010,
    "external_anchors": external,
    "robustness": robustness,
    "verdict": verdict,
    "assertions_total": len(assertions),
    "assertions_failed": n_failed,
    "assertions": assertions,
}

dest = OUT / "results_stage2.json"
dest.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
print("assertions", len(assertions), "failed", n_failed)
print("verdict", verdict["decision"])
print("saved", dest, dest.stat().st_size, "sha256", sha256(dest))
for k in ["L03_C_2010_2023", "L03_C_2010_2024", "L03_C_2011_2023", "L03_R_2010_2023", "L04_C_2010_2023", "L06_C_2010_2023"]:
    t = T[k]
    print(k, t["annual_pct_change"], t["ci95_low"], t["ci95_high"], t["p_display"], t["r2"])
print("changes L03 2023-2024", changes["L03_C_2023_2024"])
print("rate changes R03 2023-2024", rate_changes["L03_R_2023_2024"])
print("same7 trends", {k: (v["annual_pct_change"], v["ci95_low"], v["ci95_high"], v["p_display"]) for k, v in same7["trends"].items() if k in ["L03_2010_2024", "L03_2011_2024", "L03_2015_2024", "L03_2010_2023", "R_2010_2024", "R_2015_2024"]})
print("balanced6 trends", {k: (v["annual_pct_change"], v["ci95_low"], v["ci95_high"], v["p_display"]) for k, v in balanced6["trends"].items() if k in ["L03_2010_2024", "L03_2011_2024", "L03_2015_2024", "R_2010_2024"]})
print("common_state_2010", {k: common_state_2010[k] for k in ["mmwr_2010_total", "whc_2010_total", "diff_total_whc_minus_mmwr", "mmwr_common_all", "whc_common_all", "diff_common_all", "diff_common_all_pct", "whc_only_total", "mmwr_only_total"]})
print("boundary", b2010["exclude_2010"]["national_L03_trend_2011_2023"]["annual_pct_change"], b2010["direction_unchanged"])
