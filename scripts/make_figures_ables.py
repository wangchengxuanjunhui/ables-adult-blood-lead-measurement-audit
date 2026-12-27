# -*- coding: utf-8 -*-
"""Generate the three 600-dpi manuscript figures for the ABLES measurement audit (B-30)."""
import csv
import hashlib
import json
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork")
S2 = ROOT / "论文流水线" / "阶段2-B-血铅监测测量审计"
S3 = ROOT / "论文流水线" / "阶段3-B-血铅监测测量审计"
FIG = S3 / "figures"
FIG.mkdir(parents=True, exist_ok=True)
CACHE = S3 / "_cache"

annual = {int(r["year"]): r for r in csv.DictReader(open(S2 / "annual_panel.csv", encoding="utf-8-sig"))}
same7 = {int(r["year"]): r for r in csv.DictReader(open(S2 / "same7_panel.csv", encoding="utf-8-sig"))}
bal6 = {int(r["year"]): r for r in csv.DictReader(open(S2 / "balanced6_panel.csv", encoding="utf-8-sig"))}
sy = list(csv.DictReader(open(S2 / "state_year_panel.csv", encoding="utf-8-sig")))
res = json.load(open(S2 / "results_stage2.json", encoding="utf-8"))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.titlesize": 9.5,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7.2,
    "axes.linewidth": 0.8,
    "savefig.dpi": 600,
    "figure.dpi": 600,
})
C_BLUE = "#0072B2"
C_ORANGE = "#D55E00"
C_GREEN = "#009E73"
C_PURPLE = "#CC79A7"
C_GREY = "#6E6E6E"
C_RED = "#C0392B"

DPI = 600


def save(fig, stem):
    png = FIG / (stem + ".png")
    tif = FIG / (stem + ".tif")
    fig.savefig(png, dpi=DPI, bbox_inches="tight", facecolor="white")
    fig.savefig(tif, dpi=DPI, bbox_inches="tight", facecolor="white", pil_kwargs={"compression": "tiff_lzw"})
    plt.close(fig)
    return png, tif


sources = {}

# ------------------------------------------------------------------ Figure 1
years = list(range(2010, 2025))
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.15))
ax = axes[0]
nat_y = [y for y in years if y <= 2023]
ax.plot(nat_y, [int(annual[y]["L03_cases"]) for y in nat_y], color=C_BLUE, lw=1.6, marker="o", ms=3.0,
        label="National reported (2010–2023)")
ax.plot([2024], [int(annual[2024]["L03_cases"])], color=C_RED, marker="D", ms=4.5, ls="none",
        label="2024: 7 states only")
ax.plot(years, [int(same7[y]["L03_cases"]) for y in years], color=C_ORANGE, lw=1.3, ls="--", marker="s", ms=2.6,
        label="Same 7 states (2010–2024)")
ax.plot(years, [int(bal6[y]["L03_cases"]) for y in years], color=C_GREEN, lw=1.2, ls=":", marker="^", ms=2.6,
        label="6-state balanced panel")
ax.annotate(f"{int(annual[2010]['L03_cases']):,}", (2010, int(annual[2010]["L03_cases"])), textcoords="offset points",
            xytext=(4, 6), fontsize=6.6, color=C_BLUE)
ax.annotate(f"{int(annual[2023]['L03_cases']):,}", (2023, int(annual[2023]["L03_cases"])), textcoords="offset points",
            xytext=(-4, -12), ha="right", fontsize=6.6, color=C_BLUE)
ax.annotate("3,437", (2024, int(annual[2024]["L03_cases"])), textcoords="offset points", xytext=(-4, -12),
            ha="right", fontsize=6.6, color=C_RED)
ax.annotate("+7.07%\n2023→2024", (2024, int(same7[2024]["L03_cases"])), textcoords="offset points",
            xytext=(10, 6), fontsize=6.3, color=C_ORANGE, ha="left", va="center")
ax.set_title("A  All cases BLL ≥10 µg/dL (L03)", loc="left", fontweight="bold", pad=6)
ax.set_xlabel("Year")
ax.set_ylabel("Reported cases")
ax.set_xlim(2009.4, 2026.0)
ax.set_ylim(0, 31500)
ax.set_xticks([2010, 2012, 2014, 2016, 2018, 2020, 2022, 2024])
ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="none", framealpha=0.95,
          handlelength=1.8, borderaxespad=0.2, labelspacing=0.35)
ax.text(0.01, 0.02, "2024 (7 states) is not a national estimate", transform=ax.transAxes, ha="left", va="bottom",
        fontsize=6.2, color="#555555")

ax = axes[1]
for key, color, ls, mk, lab in [("states_L03", C_BLUE, "-", "o", "L03 BLL ≥10"),
                                ("states_L04", C_ORANGE, "--", "s", "L04 BLL ≥25"),
                                ("states_L06", C_GREEN, ":", "^", "L06 BLL ≥5")]:
    ax.plot(years, [int(annual[y][key]) for y in years], color=color, lw=1.3, ls=ls, marker=mk, ms=2.6, label=lab)
ax.annotate("38", (2010, 38), textcoords="offset points", xytext=(-2, 6), fontsize=6.5, color=C_BLUE)
ax.annotate("27", (2023, 27), textcoords="offset points", xytext=(-2, 6), fontsize=6.5, color=C_BLUE)
ax.annotate("7", (2024, 7), textcoords="offset points", xytext=(2, 5), fontsize=6.5, color=C_BLUE)
ax.set_title("B  Reporting states by threshold", loc="left", fontweight="bold", pad=6)
ax.set_xlabel("Year")
ax.set_ylabel("States with a reported value")
ax.set_xlim(2009.4, 2024.9)
ax.set_ylim(0, 44)
ax.set_xticks([2010, 2012, 2014, 2016, 2018, 2020, 2022, 2024])
ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="upper right", frameon=False, handlelength=1.8, borderaxespad=0.3)

fig.tight_layout(w_pad=1.8)
save(fig, "Figure1")

src1 = FIG / "Figure1_source.csv"
with open(src1, "w", encoding="utf-8", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["year", "national_L03_cases", "same7_L03_cases", "balanced6_L03_cases",
                 "states_L03", "states_L04", "states_L06"])
    for y in years:
        wr.writerow([y, annual[y]["L03_cases"], same7[y]["L03_cases"], bal6[y]["L03_cases"],
                     annual[y]["states_L03"], annual[y]["states_L04"], annual[y]["states_L06"]])
sources["Figure1"] = {"file_png": str(FIG / "Figure1.png"), "file_tif": str(FIG / "Figure1.tif"),
                      "source_csv": str(src1), "n_rows": len(years), "dpi": DPI}

# ------------------------------------------------------------------ Figure 2
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.15))
ax = axes[0]
for key, color, ls, mk, lab in [("L03_cases", C_BLUE, "-", "o", "L03 BLL ≥10 (all cases)"),
                                ("L04_cases", C_ORANGE, "--", "s", "L04 BLL ≥25 (all cases)"),
                                ("L06_cases", C_GREEN, ":", "^", "L06 BLL ≥5 (all cases)")]:
    ax.plot(years, [int(annual[y][key]) for y in years], color=color, lw=1.3, ls=ls, marker=mk, ms=2.6, label=lab)
for key, color in [("L03_cases", C_BLUE), ("L04_cases", C_ORANGE), ("L06_cases", C_GREEN)]:
    ax.plot([2024], [int(annual[2024][key])], color=color, marker="o", mfc="white", mec=color, ms=4.2, ls="none")
ax.set_title("A  Annual cases by blood lead threshold", loc="left", fontweight="bold", pad=6)
ax.set_xlabel("Year")
ax.set_ylabel("Reported cases")
ax.set_xlim(2009.4, 2024.9)
ax.set_ylim(0, 47000)
ax.set_xticks([2010, 2012, 2014, 2016, 2018, 2020, 2022, 2024])
ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="upper right", frameon=False, handlelength=1.8, borderaxespad=0.2)

ax = axes[1]
cy = list(range(2010, 2024))
raw34 = [float(annual[y]["ratio_L03_L04"]) for y in cy]
com34 = [float(res["thresholds"]["common_state_ratios_by_year"][str(y)]["ratio_L03_L04_common"]) for y in cy]
raw63 = [float(annual[y]["ratio_L06_L03"]) for y in cy]
com63 = [float(res["thresholds"]["common_state_ratios_by_year"][str(y)]["ratio_L06_L03_common"]) for y in cy]
ax.plot(cy, raw34, color=C_BLUE, lw=1.3, ls="--", marker="o", ms=2.4, label="L03/L04 raw")
ax.plot(cy, com34, color=C_BLUE, lw=1.7, ls="-", label="L03/L04 common states")
ax.plot(cy, raw63, color=C_ORANGE, lw=1.3, ls="--", marker="s", ms=2.4, label="L06/L03 raw")
ax.plot(cy, com63, color=C_ORANGE, lw=1.7, ls="-", label="L06/L03 common states")
ax.annotate("3.153", (2010, raw34[0]), textcoords="offset points", xytext=(-4, -11), ha="left", fontsize=6.2, color=C_BLUE)
ax.annotate("4.122", (2010, com34[0]), textcoords="offset points", xytext=(-4, 6), ha="left", fontsize=6.2, color=C_BLUE)
ax.set_title("B  Threshold ratios, raw vs common-state", loc="left", fontweight="bold", pad=6)
ax.set_xlabel("Year")
ax.set_ylabel("Case ratio")
ax.set_xlim(2009.4, 2023.8)
ax.set_ylim(0.8, 9.6)
ax.set_xticks([2010, 2012, 2014, 2016, 2018, 2020, 2022])
ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="upper left", frameon=False, ncol=2, handlelength=1.6, columnspacing=0.9, borderaxespad=0.2)

fig.tight_layout(w_pad=1.8)
save(fig, "Figure2")

src2 = FIG / "Figure2_source.csv"
with open(src2, "w", encoding="utf-8", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["year", "L03_cases", "L04_cases", "L06_cases",
                 "ratio_L03_L04_raw", "ratio_L03_L04_common", "ratio_L06_L03_raw", "ratio_L06_L03_common"])
    for i, y in enumerate(years):
        if y <= 2023:
            wr.writerow([y, annual[y]["L03_cases"], annual[y]["L04_cases"], annual[y]["L06_cases"],
                         raw34[i], com34[i], raw63[i], com63[i]])
        else:
            wr.writerow([y, annual[y]["L03_cases"], annual[y]["L04_cases"], annual[y]["L06_cases"], "", "", "", ""])
sources["Figure2"] = {"file_png": str(FIG / "Figure2.png"), "file_tif": str(FIG / "Figure2.tif"),
                      "source_csv": str(src2), "n_rows": len(years), "dpi": DPI}

# ------------------------------------------------------------------ Figure 3
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.15))
ax = axes[0]
gap = [int(annual[y]["res_gap"]) for y in years]
gpct = [float(annual[y]["res_gap_pct"]) for y in years]
bars = ax.bar(years, gap, color="#9EC9E2", edgecolor=C_BLUE, linewidth=0.5, width=0.72, label="Gap (cases)")
ax2 = ax.twinx()
ax2.plot(years, gpct, color=C_ORANGE, lw=1.4, marker="o", ms=2.6, label="Gap (% of all cases)")
ax2.annotate("10.43% (2011)", (2011, gpct[1]), textcoords="offset points", xytext=(14, 2), fontsize=6.0, color=C_ORANGE)
ax.set_title("A  Residence gap: all cases minus state residents", loc="left", fontweight="bold", pad=6)
ax.set_xlabel("Year")
ax.set_ylabel("Gap (cases)", color=C_BLUE)
ax2.set_ylabel("Gap (% of all cases)", color=C_ORANGE)
ax.set_xlim(2009.4, 2024.9)
ax.set_ylim(0, 3200)
ax2.set_ylim(0, 12.5)
ax.set_xticks([2010, 2012, 2014, 2016, 2018, 2020, 2022, 2024])
ax.spines[["top"]].set_visible(False)
ax2.spines[["top"]].set_visible(False)
ax.tick_params(axis="y", colors=C_BLUE)
ax2.tick_params(axis="y", colors=C_ORANGE)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper right", frameon=False, handlelength=1.6, borderaxespad=0.3)

ax = axes[1]
s7 = res["same7"]["states"]
v23 = {r["state"]: int(float(r["L03_cases"])) for r in sy if int(r["year"]) == 2023 and r["state"] in s7 and r["in_L03"] == "True"}
v24 = {r["state"]: int(float(r["L03_cases"])) for r in sy if int(r["year"]) == 2024 and r["state"] in s7 and r["in_L03"] == "True"}
x = np.arange(len(s7))
ax.bar(x - 0.18, [v23[s] for s in s7], width=0.36, color="#B8B8B8", edgecolor="#555555", linewidth=0.4, label="2023")
ax.bar(x + 0.18, [v24[s] for s in s7], width=0.36, color=C_ORANGE, edgecolor="#7A3300", linewidth=0.4, label="2024")
for i, s in enumerate(s7):
    ax.text(i - 0.18, v23[s] + 18, f"{v23[s]:,}", ha="center", va="bottom", fontsize=5.7, color="#333333", rotation=90)
    ax.text(i + 0.18, v24[s] + 18, f"{v24[s]:,}", ha="center", va="bottom", fontsize=5.7, color="#7A3300", rotation=90)
ax.set_title("B  The 7 states reporting in 2024 (L03)", loc="left", fontweight="bold", pad=6)
ax.set_xlabel("State")
ax.set_ylabel("Reported cases")
ax.set_xticks(x)
ax.set_xticklabels(s7)
ax.set_ylim(0, 1360)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="upper right", frameon=False, handlelength=1.4, borderaxespad=0.3)

fig.tight_layout(w_pad=1.8)
save(fig, "Figure3")

src3 = FIG / "Figure3_source.csv"
with open(src3, "w", encoding="utf-8", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["year", "res_gap_cases", "res_gap_pct_of_all"])
    for y in years:
        wr.writerow([y, annual[y]["res_gap"], annual[y]["res_gap_pct"]])
src3b = FIG / "Figure3_state_source.csv"
with open(src3b, "w", encoding="utf-8", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["state", "L03_cases_2023", "L03_cases_2024", "pct_change_2023_2024"])
    for s in s7:
        wr.writerow([s, v23[s], v24[s], round((v24[s] - v23[s]) / v23[s] * 100, 2)])
sources["Figure3"] = {"file_png": str(FIG / "Figure3.png"), "file_tif": str(FIG / "Figure3.tif"),
                      "source_csv": [str(src3), str(src3b)], "n_rows": len(years), "dpi": DPI}

# figure_sources.json with hashes
def h(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

out = {
    "task": "B-30",
    "generated_at": "2026-12-27",
    "script": str(Path(__file__)),
    "script_sha256": h(__file__),
    "dpi": DPI,
    "figures": {},
}
for k, v in sources.items():
    entry = dict(v)
    if isinstance(v.get("source_csv"), list):
        entry["source_csv"] = [{"path": p, "bytes": os.path.getsize(p), "sha256": h(p)} for p in v["source_csv"]]
    else:
        p = v["source_csv"]
        entry["source_csv"] = {"path": p, "bytes": os.path.getsize(p), "sha256": h(p)}
    entry["png"] = {"path": v["file_png"], "bytes": os.path.getsize(v["file_png"]), "sha256": h(v["file_png"])}
    entry["tif"] = {"path": v["file_tif"], "bytes": os.path.getsize(v["file_tif"]), "sha256": h(v["file_tif"])}
    del entry["file_png"]
    del entry["file_tif"]
    out["figures"][k] = entry
(FIG / "figure_sources.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: {"png_bytes": v["png"]["bytes"], "tif_bytes": v["tif"]["bytes"]} for k, v in out["figures"].items()}, ensure_ascii=False))
