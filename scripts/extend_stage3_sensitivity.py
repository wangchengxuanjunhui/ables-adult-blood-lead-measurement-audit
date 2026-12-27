import json, sys
from pathlib import Path
import numpy as np, pandas as pd, statsmodels.api as sm
sys.stdout.reconfigure(encoding="utf-8")
ROOT=Path(r"C:\Users\ThinkBook\Desktop\MyAIWork")
S2=ROOT/"论文流水线"/"阶段2-B-血铅监测测量审计"
S3=ROOT/"论文流水线"/"阶段3-B-血铅监测测量审计"
sy=pd.read_csv(S2/"state_year_panel.csv")
out=json.loads((S3/"stage3_additional_results.json").read_text(encoding="utf-8"))
# Newey-West HAC (lag 1) sensitivity for national log-linear trends
annual=pd.read_csv(S2/"annual_panel.csv")
def hac(name, vals, years, lags=1):
    x=np.asarray(years,dtype=float); y=np.log(np.asarray(vals,dtype=float))
    m=sm.OLS(y, sm.add_constant(x)).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    beta,se=m.params[1],m.bse[1]
    return {"n":len(x),"maxlags":lags,"beta_log":float(beta),"se_hac":float(se),
            "annual_pct_change":float(100*(np.exp(beta)-1)),
            "ci95_low":float(100*(np.exp(beta-1.96*se)-1)),
            "ci95_high":float(100*(np.exp(beta+1.96*se)-1)),
            "p_value":float(m.pvalues[1]),"r2":float(m.rsquared)}
hac_out={}
for lab,col,y0,y1 in [
    ("national_L03_2010_2023", "L03_cases",2010,2023),
    ("national_L03_2011_2023", "L03_cases",2011,2023),
    ("national_L03_2010_2024", "L03_cases",2010,2024),
    ("national_rate_2010_2023", "L03_rate",2010,2023),
    ("national_L01_2010_2023", "L01_cases",2010,2023),
    ("national_L04_2010_2023", "L04_cases",2010,2023),
    ("national_L06_2010_2023", "L06_cases",2010,2023),
    ("same7_L03_2010_2024", "L03_cases",2010,2024),
]:
    if lab.startswith("same7"):
        d=pd.read_csv(S2/"same7_panel.csv"); col="L03_cases"
    else:
        d=annual
    sub=d[(d["year"]>=y0)&(d["year"]<=y1)]
    hac_out[lab]=hac(lab, sub[col].values, sub["year"].values, 1)
out["newey_west_hac_lag1"]=hac_out
# denominator rounding range from rates published to 3 decimals
rounding={}
for y in [2010,2019,2023,2024]:
    r=annual[annual["year"]==y].iloc[0]
    c=float(r["L03_cases"]); rate=float(r["L03_rate"])
    lo=c/(rate+0.0005); hi=c/(rate-0.0005)
    rounding[str(y)]={"implied_den":int(round(c/rate*100000)),"low":int(round(lo*100000)),"high":int(round(hi*100000)),
                      "rel_pct":round((hi-lo)/(c/rate)*100/2,4)}
out["implied_denominator_rounding"]=rounding
# L06 states among same 7 per year
l06={}
s7=["CA","MA","MI","MT","NC","TN","WI"]
for y in range(2010,2025):
    st=sorted(sy[(sy["year"]==y)&(sy["state"].isin(s7))&(sy["in_L06"]==True)]["state"].tolist())
    l06[str(y)]={"n":len(st),"states":st}
out["same7_L06_states_by_year"]=l06
(S3/"stage3_additional_results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("HAC:",json.dumps({k:{kk:round(vv,3) if isinstance(vv,float) else vv for kk,vv in v.items() if kk in ["annual_pct_change","ci95_low","ci95_high","p_value"]} for k,v in hac_out.items()},ensure_ascii=False,indent=1))
print("rounding:",json.dumps(rounding,ensure_ascii=False))
print("l06:",json.dumps(l06,ensure_ascii=False))
