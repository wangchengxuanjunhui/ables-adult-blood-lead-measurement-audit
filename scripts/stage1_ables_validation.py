# -*- coding: utf-8 -*-
"""Independent validation of stage 1 ABLES analysis.
Recomputes values from raw JSON with separate code and compares against analysis JSON/CSVs.
"""
import json, math, hashlib
import numpy as np
import pandas as pd
from pathlib import Path

BASE = Path(__file__).parent
CACHE = BASE / '_cache' / 'ables'
OUTDIR = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-血铅监测测量审计')
AN = json.loads((OUTDIR / 'stage1_ables_analysis.json').read_text(encoding='utf-8'))
checks = []
def chk(name, cond, detail=''):
    checks.append({'name': name, 'ok': bool(cond), 'detail': detail if isinstance(detail, (int, float, str, bool, type(None))) else str(detail)})

def raw_series(ou, v):
    j = json.loads((CACHE / f'year_{ou}_{v}.json').read_text(encoding='utf-8'))
    d = {}
    for s in j['Series']:
        y = int(s['Id'])
        if y not in d:
            d[y] = s['Value']
    return d

def raw_state(ou, y):
    j = json.loads((CACHE / f'state_{ou}_C_{y}.json').read_text(encoding='utf-8'))
    st = {}
    tot = None
    for s in j['Series']:
        if s['Id'] is None:
            tot = s['Value']
        else:
            st[s['Id']] = s['Value']
    return st, tot

def raw_state_rate(y):
    j = json.loads((CACHE / f'state_L03_R_{y}.json').read_text(encoding='utf-8'))
    return {s['Id']: s['Value'] for s in j['Series'] if s['Id'] is not None}

def ols_hc1(xs, ys):
    x = np.asarray(xs, float); y = np.asarray(ys, float)
    n = len(x); k = 2
    X = np.column_stack([np.ones(n), x])
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    resid = y - X @ beta
    meat = X.T @ np.diag(resid ** 2) @ X
    cov = XtX_inv @ meat @ XtX_inv * n / (n - k)
    se = math.sqrt(cov[1, 1])
    b = beta[1]
    return b, se, (math.exp(b) - 1) * 100, (math.exp(b - 1.96 * se) - 1) * 100, (math.exp(b + 1.96 * se) - 1) * 100

# annual series checks
for ou in ['L01', 'L03', 'L04', 'L05', 'L06']:
    for v in ['C', 'R']:
        m = raw_series(ou, v)
        expected = list(range(1994, 2025)) if ou == 'L04' else list(range(2010, 2025))
        chk(f'years_{ou}_{v}', sorted(m) == expected, len(m))
# key values against analysis annual panel
ann = {int(r['year']): r for r in AN['annual_panel']}
for y in range(2010, 2025):
    for ou, col_c, col_r in [('L03', 'L03_cases', 'L03_rate'), ('L01', 'L01_cases', 'L01_rate'),
                             ('L04', 'L04_cases', 'L04_rate'), ('L06', 'L06_cases', 'L06_rate'),
                             ('L05', 'L05_cases', 'L05_rate')]:
        chk(f'annual_panel_{ou}_{y}_C', ann[y][col_c] == raw_series(ou, 'C')[y], (ann[y][col_c], raw_series(ou, 'C')[y]))
        chk(f'annual_panel_{ou}_{y}_R', abs(ann[y][col_r] - raw_series(ou, 'R')[y]) < 1e-6, (ann[y][col_r], raw_series(ou, 'R')[y]))

years = list(range(2010, 2025))
# state closure and annual panel agreement
for y in years:
    for ou, col in [('L01', 'L01_cases'), ('L03', 'L03_cases'), ('L04', 'L04_cases'), ('L06', 'L06_cases')]:
        st, tot = raw_state(ou, y)
        chk(f'state_closure_{ou}_{y}', sum(st.values()) == tot == ann[y][col], (sum(st.values()), tot, ann[y][col]))
    r = raw_state_rate(y)
    chk(f'rate_states_match_{y}', set(r) == set(raw_state('L03', y)[0]), len(set(r) ^ set(raw_state('L03', y)[0])))
    # implied denominator from national rate
    chk(f'den_match_{y}', abs(ann[y]['implied_den_L03'] - ann[y]['L03_cases'] / ann[y]['L03_rate'] * 100000) < 0.01, ann[y]['implied_den_L03'])

# 2024 exact state values and top5
st24, tot24 = raw_state('L03', 2024)
chk('2024_total', tot24 == 3437 and len(st24) == 7, (tot24, len(st24)))
chk('2024_values', st24 == {'CA': 1120, 'MA': 453, 'MI': 371, 'MT': 41, 'NC': 509, 'TN': 781, 'WI': 162}, st24)
chk('2024_top5', [x['state'] for x in AN['results']['top5']['2024']] == ['CA', 'TN', 'NC', 'MA', 'MI'], AN['results']['top5']['2024'])
chk('2024_top5_share', abs(sum(st24[k] for k in ['CA','TN','NC','MA','MI']) / tot24 * 100 - 94.09) < 0.01, sum(st24[k] for k in ['CA','TN','NC','MA','MI']) / tot24 * 100)
# 2010 top5
st10, tot10 = raw_state('L03', 2010)
chk('2010_total', tot10 == 27987 and len(st10) == 38, (tot10, len(st10)))
chk('2010_top5', [x['state'] for x in AN['results']['top5']['2010']] == ['OH', 'MO', 'NY', 'KY', 'CA'], AN['results']['top5']['2010'])

# 7-state panel recompute
s7 = sorted(st24)
for y in [2010, 2023, 2024]:
    st, _ = raw_state('L03', y)
    val = sum(st.get(k, 0) for k in s7)
    chk(f'7state_{y}', val == AN['results']['same_state_7'][str(y)]['L03'], (val, AN['results']['same_state_7'][str(y)]['L03']))
for y in [2010, 2019, 2023, 2024]:
    # thresholds
    for ou, key in [('L04', 'L04'), ('L06', 'L06')]:
        sto, _ = raw_state(ou, y)
        chk(f'7state_{ou}_{y}', sum(sto.get(k, 0) for k in s7) == AN['results']['seven_thresholds'][str(y)][key],
            sum(sto.get(k, 0) for k in s7))
# 6-state balanced
common = sorted(set.intersection(*[set(raw_state('L03', y)[0]) for y in years]))
chk('balanced_6_states', common == ['CA', 'MI', 'MT', 'NC', 'TN', 'WI'], common)
for y in [2010, 2023, 2024]:
    st, _ = raw_state('L03', y)
    chk(f'balanced_6_{y}', sum(st[k] for k in common) == AN['results']['balanced_6'][str(y)], sum(st[k] for k in common))

# changes
def pc(a, b):
    return (b - a) / a * 100
chk('chg_2010_2024', abs(pc(raw_series('L03','C')[2010], raw_series('L03','C')[2024]) - AN['results']['changes_pct']['L03_2010_2024']) < 0.01)
chk('chg_2023_2024', abs(pc(raw_series('L03','C')[2023], raw_series('L03','C')[2024]) - AN['results']['changes_pct']['L03_2023_2024']) < 0.01)
chk('chg_rate_2023_2024', abs(pc(raw_series('L03','R')[2023], raw_series('L03','R')[2024]) - AN['results']['changes_pct']['R03_2023_2024']) < 0.01)
chk('7state_chg_2023_2024', abs(pc(AN['results']['same_state_7']['2023']['L03'], AN['results']['same_state_7']['2024']['L03']) - 7.07) < 0.01)
chk('7state_chg_2010_2024', abs(pc(AN['results']['same_state_7']['2010']['L03'], AN['results']['same_state_7']['2024']['L03']) - (-36.29)) < 0.01)

# residence gaps
for y in [2010, 2019, 2020, 2023, 2024]:
    allc = raw_series('L03','C')[y]; resc = raw_series('L01','C')[y]
    chk(f'res_gap_{y}', allc - resc == AN['results']['res_gap'][str(y)]['gap'], allc - resc)
    chk(f'res_gap_pct_{y}', abs((allc - resc) / allc * 100 - AN['results']['res_gap'][str(y)]['gap_pct']) < 0.01)

# threshold ratios
for y in [2010, 2019, 2020, 2023, 2024]:
    r = raw_series('L03','C')[y] / raw_series('L04','C')[y]
    chk(f'ratio_L03_L04_{y}', abs(r - AN['results']['ratios'][str(y)]['L03_L04']) < 0.001, r)

# long series L04
l04 = raw_series('L04', 'C')
chk('l04_1994', l04[1994] == 9225, l04[1994])
chk('l04_2024', l04[2024] == 532, l04[2024])
chk('l04_1994_2024_change', abs(pc(l04[1994], l04[2024]) - (-94.23)) < 0.01, pc(l04[1994], l04[2024]))
# trend independent HC1 vs analysis
for key, xs, ys in [
    ('L03_C_2010_2024', years, [raw_series('L03','C')[y] for y in years]),
    ('L03_C_2010_2023', years[:-1], [raw_series('L03','C')[y] for y in years[:-1]]),
    ('L03_R_2010_2023', years[:-1], [raw_series('L03','R')[y] for y in years[:-1]]),
    ('L04_C_2010_2023', years[:-1], [raw_series('L04','C')[y] for y in years[:-1]]),
    ('L04_C_1994_2024', sorted(l04), [l04[y] for y in sorted(l04)]),
]:
    b, se, pctv, lo, hi = ols_hc1(xs, [math.log(v) for v in ys])
    t = AN['results']['all_trends'][key]
    chk(f'trend_{key}_beta', abs(b - t['beta_log']) < 1e-7, (b, t['beta_log']))
    chk(f'trend_{key}_se', abs(se - t['se_hc1']) < 1e-7, (se, t['se_hc1']))
    chk(f'trend_{key}_pct', abs(pctv - t['annual_pct_change']) < 1e-3, (pctv, t['annual_pct_change']))
    chk(f'trend_{key}_ci', abs(lo - t['ci95_low']) < 1e-3 and abs(hi - t['ci95_high']) < 1e-3, (lo, hi))

# participation transitions
chk('part_2010', len(raw_state('L03', 2010)[0]) == 38)
chk('part_2023', len(raw_state('L03', 2023)[0]) == 27)
chk('part_2024', len(st24) == 7)
chk('part_2024_removed', len(set(raw_state('L03', 2023)[0]) - set(st24)) == 20, len(set(raw_state('L03', 2023)[0]) - set(st24)))
# 2011 transition
s10 = set(raw_state('L03', 2010)[0]); s11 = set(raw_state('L03', 2011)[0])
chk('part_2011_transition', s11 - s10 == {'CO'} and s10 - s11 == {'KY', 'MA'}, (s11 - s10, s10 - s11))

# MMWR comparison values from analysis
mm = AN['results']['mmwr_vs_whc']
chk('mmwr_2010_diff', mm['2010']['diff_all'] == -2751 and mm['2010']['mmwr_all'] == 30738, mm['2010'])
chk('mmwr_2011_diff', mm['2011']['diff_all'] == -3691, mm['2011'])
chk('mmwr_2012_diff', mm['2012']['diff_all'] == -2977, mm['2012'])
chk('mmwr_2013_diff', mm['2013']['diff_all'] == 1378, mm['2013'])
chk('mmwr_2013_L04_diff', AN['results']['mmwr_vs_whc_2013_L04']['diff'] == 1010, AN['results']['mmwr_vs_whc_2013_L04'])
chk('mmwr2015_total_2010', raw_series('L03','C')[2010] == 27987)
# raw MMWR 2015 text contains expected totals and 2013 WHC text anchor
mmwr_txt = (BASE / '_cache' / 'mmwr_1994_2012.txt').read_text(encoding='utf-8')
for token in ['30,738', '28,456', '27,218', '28,928', '27,279', '26,034', '2010&#8211;2012']:
    chk(f'mmwr_txt_{token}', token in mmwr_txt, token)

# CSV row counts and key values
ann_csv = pd.read_csv(OUTDIR / 'ables_annual_series.csv')
state_csv = pd.read_csv(OUTDIR / 'ables_state_year.csv')
part_csv = pd.read_csv(OUTDIR / 'ables_participation_panel.csv')
p7_csv = pd.read_csv(OUTDIR / 'ables_same_state_panels.csv')
chk('csv_annual_rows', len(ann_csv) == 15, len(ann_csv))
chk('csv_state_rows', len(state_csv) == 630, len(state_csv))
chk('csv_part_rows', len(part_csv) == 15, len(part_csv))
chk('csv_7state_rows', len(p7_csv) == 15, len(p7_csv))
chk('csv_2024_L03', int(ann_csv.loc[ann_csv.year == 2024, 'L03_cases'].iloc[0]) == 3437)
chk('csv_2024_states', int(ann_csv.loc[ann_csv.year == 2024, 'states_L03'].iloc[0]) == 7)
chk('csv_7state_2024', int(p7_csv.loc[p7_csv.year == 2024, 'seven_L03'].iloc[0]) == 3437)
chk('csv_6state_2010', int(p7_csv.loc[p7_csv.year == 2010, 'six_L03'].iloc[0]) == 4829)

# coverage_2010 corrected
cov = AN['results']['coverage_2010']
chk('coverage_2010_n', cov['whc_states_n'] == 38 and cov['mmwr2010_n'] == 37, cov)
chk('coverage_2010_missing', cov['whc_missing_from_mmwr2010'] == ['PA', 'WY'], cov)
chk('coverage_2010_extra', cov['whc_extra_vs_mmwr2010'] == ['IL', 'MA', 'OK'], cov)

failed = [c for c in checks if not c['ok']]
out = {
    'stage': '阶段1-B-血铅监测测量审计',
    'date': '2026-12-27',
    'method': 'Independent re-read of raw JSON; separate HC1 OLS implementation; CSV cross-check',
    'n_checks': len(checks), 'n_failed': len(failed), 'failed': failed, 'checks': checks,
}
dest = OUTDIR / 'stage1_ables_validation.json'
dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print('checks', len(checks), 'failed', len(failed))
if failed:
    for f in failed[:20]:
        print('FAIL', f)
print('saved', dest, dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest())
