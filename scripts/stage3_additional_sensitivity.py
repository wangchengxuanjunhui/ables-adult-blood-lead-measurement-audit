# -*- coding: utf-8 -*-
"""Additional Stage 3 sensitivity analyses for the ABLES manuscript (B-30):
1) constant-state balanced threshold-ratio panels (2010-2023);
2) state fixed-effects panel trends with state-clustered SE;
3) between-state dispersion of the same-7 2023-2024 change."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork")
S2 = ROOT / "论文流水线" / "阶段2-B-血铅监测测量审计"
S3 = ROOT / "论文流水线" / "阶段3-B-血铅监测测量审计"
sy = pd.read_csv(S2 / "state_year_panel.csv")
assert sy["res_gap"].min() == 0.0
out = {"task": "B-30", "generated_at": "2026-12-27", "source": "阶段2-B-血铅监测测量审计/state_year_panel.csv"}


def ols_log_trend(years, values):
    x = np.asarray(years, dtype=float)
    y = np.log(np.asarray(values, dtype=float))
    X = sm.add_constant(x)
    m = sm.OLS(y, X).fit(cov_type="HC1")
    beta, se = m.params[1], m.bse[1]
    return {
        "n": int(len(x)), "beta_log": float(beta), "se_hc1": float(se),
        "annual_pct_change": float(100 * (np.exp(beta) - 1)),
        "ci95_low": float(100 * (np.exp(beta - 1.96 * se) - 1)),
        "ci95_high": float(100 * (np.exp(beta + 1.96 * se) - 1)),
        "p_value": float(m.pvalues[1]), "r2": float(m.rsquared),
    }


# 1) constant-state balanced threshold panels
const = {}
for label, a, b in [("L03_L04", "L03", "L04"), ("L06_L03", "L06", "L03")]:
    sub = sy[(sy["year"] >= 2010) & (sy["year"] <= 2023)]
    states = []
    for st, g in sub.groupby("state"):
        ga = g[g["in_" + a] == True]
        gb = g[g["in_" + b] == True]
        if len(ga) == 14 and len(gb) == 14:
            states.append(st)
    rows = []
    for y in range(2010, 2024):
        g = sub[(sub["year"] == y) & (sub["state"].isin(states))]
        na, nb = float(g["%s_cases" % a].sum()), float(g["%s_cases" % b].sum())
        rows.append({"year": y, "numerator": na, "denominator": nb, "ratio": na / nb})
    tr = ols_log_trend([r["year"] for r in rows], [r["ratio"] for r in rows])
    const[label] = {
        "states_n": len(states), "states": states,
        "ratio_2010": round(rows[0]["ratio"], 3), "ratio_2019": round(rows[9]["ratio"], 3),
        "ratio_2023": round(rows[-1]["ratio"], 3),
        "change_2010_2023_pct": round((rows[-1]["ratio"] / rows[0]["ratio"] - 1) * 100, 2),
        "trend": tr, "rows": rows,
    }
out["constant_state_threshold_panels"] = const

# 2) state fixed-effects panel trends with state-clustered SE
fe = {}
for label, yrs, st_filter in [
    ("all_states_L03_2010_2023", (2010, 2023), None),
    ("same7_L03_2010_2024", (2010, 2024), ["CA", "MA", "MI", "MT", "NC", "TN", "WI"]),
    ("same7_L03_2015_2024", (2015, 2024), ["CA", "MA", "MI", "MT", "NC", "TN", "WI"]),
    ("balanced6_L03_2010_2024", (2010, 2024), ["CA", "MI", "MT", "NC", "TN", "WI"]),
]:
    d = sy[(sy["year"] >= yrs[0]) & (sy["year"] <= yrs[1]) & (sy["in_L03"] == True) & (sy["L03_cases"] > 0)].copy()
    if st_filter:
        d = d[d["state"].isin(st_filter)]
    d["logL03"] = np.log(d["L03_cases"].astype(float))
    m = smf.ols("logL03 ~ year + C(state)", data=d).fit(cov_type="cluster", cov_kwds={"groups": d["state"]})
    beta, se = float(m.params["year"]), float(m.bse["year"])
    fe[label] = {
        "states": int(d["state"].nunique()), "obs": int(len(d)), "clusters": int(d["state"].nunique()),
        "annual_pct_change": float(100 * (np.exp(beta) - 1)),
        "ci95_low": float(100 * (np.exp(beta - 1.96 * se) - 1)),
        "ci95_high": float(100 * (np.exp(beta + 1.96 * se) - 1)),
        "p_value": float(m.pvalues["year"]),
        "r2": float(m.rsquared),
        "note": "OLS of log(L03 counts) on year with state fixed effects; SE clustered by state (normal 95% CI).",
    }
out["state_fixed_effects_panel"] = fe

# 3) between-state dispersion of the same-7 2023-2024 change
s7 = ["CA", "MA", "MI", "MT", "NC", "TN", "WI"]
changes = {}
for st in s7:
    a = float(sy[(sy["year"] == 2023) & (sy["state"] == st)]["L03_cases"].iloc[0])
    b = float(sy[(sy["year"] == 2024) & (sy["state"] == st)]["L03_cases"].iloc[0])
    changes[st] = {"2023": int(a), "2024": int(b), "pct_change": round((b / a - 1) * 100, 2),
                   "log_ratio": float(np.log(b / a))}
logs = np.array([v["log_ratio"] for v in changes.values()])
mean_log = float(logs.mean())
sd_log = float(logs.std(ddof=1))
tcrit = float(stats.t.ppf(0.975, len(logs) - 1))
se = sd_log / np.sqrt(len(logs))
out["same7_2023_2024_between_state"] = {
    "states": changes,
    "min_state": min(changes, key=lambda k: changes[k]["pct_change"]),
    "max_state": max(changes, key=lambda k: changes[k]["pct_change"]),
    "min_pct": min(v["pct_change"] for v in changes.values()),
    "max_pct": max(v["pct_change"] for v in changes.values()),
    "state_mean_pct_geometric": float((np.exp(mean_log) - 1) * 100),
    "state_mean_geometric_ci95_low": float((np.exp(mean_log - tcrit * se) - 1) * 100),
    "state_mean_geometric_ci95_high": float((np.exp(mean_log + tcrit * se) - 1) * 100),
    "sd_log": sd_log, "tcrit_df6": tcrit,
    "note": "State-level mean of log(2024/2023) across the 7 states with t-based 95% CI (df=6); descriptive; differs from the aggregate change (+7.07%).",
}

(S3 / "stage3_additional_results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "const_L03_L04": {k: const["L03_L04"][k] for k in ["states_n", "ratio_2010", "ratio_2023", "change_2010_2023_pct", "trend"]},
    "const_L06_L03": {k: const["L06_L03"][k] for k in ["states_n", "ratio_2010", "ratio_2023", "change_2010_2023_pct", "trend"]},
    "fe": fe,
    "between": {k: out["same7_2023_2024_between_state"][k] for k in ["min_state", "min_pct", "max_state", "max_pct", "state_mean_pct_geometric", "state_mean_geometric_ci95_low", "state_mean_geometric_ci95_high"]},
}, ensure_ascii=False, indent=1))
