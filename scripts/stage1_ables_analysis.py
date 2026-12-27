# -*- coding: utf-8 -*-
"""Stage 1 analysis for ABLES 2010-2024 measurement audit."""
import json, hashlib, math
import numpy as np
import pandas as pd
import statsmodels.api as sm
from pathlib import Path

BASE = Path(__file__).parent
CACHE = BASE / '_cache' / 'ables'
OUTDIR = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-血铅监测测量审计')
OUTDIR.mkdir(parents=True, exist_ok=True)
YEAR0, YEAR1 = 2010, 2024
YEARS = list(range(YEAR0, YEAR1 + 1))

def load(name):
    return json.loads((CACHE / f'{name}.json').read_text(encoding='utf-8'))

def annual_series(ou, v):
    j = load(f'year_{ou}_{v}')
    d = {}
    for s in j['Series']:
        y = int(s['Id'])
        # duplicates for early years are identical; take first
        d.setdefault(y, s['Value'])
    return d

def state_counts(ou, y):
    j = load(f'state_{ou}_C_{y}')
    st = {s['Id']: s['Value'] for s in j['Series'] if s['Id'] is not None}
    tot = [s['Value'] for s in j['Series'] if s['Id'] is None][0]
    return st, tot

def state_rates(y):
    j = load(f'state_L03_R_{y}')
    return {s['Id']: s['Value'] for s in j['Series'] if s['Id'] is not None}

annual = {}
for ou in ['L01', 'L02', 'L03', 'L04', 'L05', 'L06']:
    for v in ['C', 'R']:
        annual[(ou, v)] = annual_series(ou, v)

state = {}
for y in YEARS:
    state[y] = {}
    for ou in ['L01', 'L03', 'L04', 'L06']:
        state[y][ou], _ = state_counts(ou, y)
    state[y]['L03_R'] = state_rates(y)

# ---------- annual panel ----------
rows = []
for y in YEARS:
    c3 = annual[('L03', 'C')][y]; r3 = annual[('L03', 'R')][y]
    c1 = annual[('L01', 'C')][y]; r1 = annual[('L01', 'R')][y]
    c4 = annual[('L04', 'C')][y]; r4 = annual[('L04', 'R')][y]
    c2 = annual[('L02', 'C')][y]; r2 = annual[('L02', 'R')][y]
    c5 = annual[('L05', 'C')][y]; r5 = annual[('L05', 'R')][y]
    c6 = annual[('L06', 'C')][y]; r6 = annual[('L06', 'R')][y]
    rows.append({
        'year': y,
        'states_L03': len(state[y]['L03']),
        'states_L04': len(state[y]['L04']),
        'states_L06': len(state[y]['L06']),
        'L03_cases': c3, 'L03_rate': r3,
        'L01_cases': c1, 'L01_rate': r1,
        'L04_cases': c4, 'L04_rate': r4,
        'L02_cases': c2, 'L02_rate': r2,
        'L05_cases': c5, 'L05_rate': r5,
        'L06_cases': c6, 'L06_rate': r6,
        'res_gap': c3 - c1,
        'res_gap_pct': (c3 - c1) / c3 * 100,
        'ratio_L03_L04': c3 / c4,
        'ratio_L06_L03': c6 / c3,
        'ratio_L05_L01': c5 / c1,
        'implied_den_L03': c3 / r3 * 100000,
        'implied_den_L01': c1 / r1 * 100000,
    })
annual_df = pd.DataFrame(rows)
annual_df.to_csv(OUTDIR / 'ables_annual_series.csv', index=False, encoding='utf-8-sig')

# ---------- state-year panel ----------
all_states = sorted(set().union(*[set(state[y][ou]) for y in YEARS for ou in ['L01', 'L03', 'L04', 'L06']]))
srows = []
for y in YEARS:
    for st in all_states:
        c3 = state[y]['L03'].get(st)
        c1 = state[y]['L01'].get(st)
        c4 = state[y]['L04'].get(st)
        c6 = state[y]['L06'].get(st)
        r3 = state[y]['L03_R'].get(st)
        srows.append({
            'year': y, 'state': st,
            'L03_cases': c3, 'L03_rate': r3,
            'L01_cases': c1, 'L04_cases': c4, 'L06_cases': c6,
            'in_L03': st in state[y]['L03'], 'in_L01': st in state[y]['L01'],
            'in_L04': st in state[y]['L04'], 'in_L06': st in state[y]['L06'],
            'implied_den': (c3 / r3 * 100000) if (c3 is not None and r3) else None,
        })
state_df = pd.DataFrame(srows)
state_df.to_csv(OUTDIR / 'ables_state_year.csv', index=False, encoding='utf-8-sig')

# ---------- participation panel ----------
prows = []
for y in YEARS:
    prev = set(state[y-1]['L03']) if y > YEAR0 else set()
    cur = set(state[y]['L03'])
    vals = list(state[y]['L03'].values())
    tot = sum(vals)
    shares = sorted([v / tot for v in vals], reverse=True)
    prows.append({
        'year': y, 'n_states': len(cur),
        'added': ';'.join(sorted(cur - prev)) if y > YEAR0 else '',
        'removed': ';'.join(sorted(prev - cur)) if y > YEAR0 else '',
        'n_added': len(cur - prev) if y > YEAR0 else 0,
        'n_removed': len(prev - cur) if y > YEAR0 else 0,
        'total_cases': tot,
        'top1_share_pct': shares[0] * 100,
        'top5_share_pct': sum(shares[:5]) * 100,
        'hhi': sum((v / tot * 100) ** 2 for v in vals),
    })
part_df = pd.DataFrame(prows)
part_df.to_csv(OUTDIR / 'ables_participation_panel.csv', index=False, encoding='utf-8-sig')

# ---------- 7-state and balanced panels ----------
s7 = sorted(state[YEAR1]['L03'])
common6 = sorted(set.intersection(*[set(state[y]['L03']) for y in YEARS]))
p7rows = []
for y in YEARS:
    def ssum(ou):
        return sum(state[y][ou].get(k, 0) for k in s7)
    def csum(ou):
        return sum(state[y][ou].get(k, 0) for k in common6)
    # rate for 7 states / 6 states from state-level rates
    den7 = sum(state[y]['L03'][k] / state[y]['L03_R'][k] * 100000 for k in s7 if k in state[y]['L03'] and state[y]['L03_R'].get(k))
    den6 = sum(state[y]['L03'][k] / state[y]['L03_R'][k] * 100000 for k in common6 if k in state[y]['L03'] and state[y]['L03_R'].get(k))
    p7rows.append({
        'year': y,
        'n_of_7_present': sum(1 for k in s7 if k in state[y]['L03']),
        'seven_L03': ssum('L03'), 'seven_L01': ssum('L01'), 'seven_L04': ssum('L04'), 'seven_L06': ssum('L06'),
        'seven_den': den7, 'seven_rate_L03': ssum('L03') / den7 * 100000 if den7 else None,
        'n_of_6_present': sum(1 for k in common6 if k in state[y]['L03']),
        'six_L03': csum('L03'), 'six_L04': csum('L04'), 'six_L06': csum('L06'),
        'six_den': den6, 'six_rate_L03': csum('L03') / den6 * 100000 if den6 else None,
    })
p7_df = pd.DataFrame(p7rows)
p7_df.to_csv(OUTDIR / 'ables_same_state_panels.csv', index=False, encoding='utf-8-sig')

# ---------- trend helper ----------
def trend_series(years, values, label):
    x = np.array(years, dtype=float)
    yv = np.array(values, dtype=float)
    mask = np.isfinite(yv) & (yv > 0)
    x = x[mask]; yv = yv[mask]
    X = sm.add_constant(x)
    m = sm.OLS(np.log(yv), X).fit(cov_type='HC1')
    b = m.params[1]; se = m.bse[1]
    pct = (math.exp(b) - 1) * 100
    lo = (math.exp(b - 1.96 * se) - 1) * 100
    hi = (math.exp(b + 1.96 * se) - 1) * 100
    return {
        'label': label, 'years': [int(x[0]), int(x[-1])], 'n': int(len(x)),
        'annual_pct_change': round(pct, 4),
        'ci95_low': round(lo, 4), 'ci95_high': round(hi, 4),
        'p_value': float(m.pvalues[1]), 'r2': round(float(m.rsquared), 4),
        'beta_log': float(b), 'se_hc1': float(se),
    }

trends = {}
for ou, v in [('L03', 'C'), ('L03', 'R'), ('L01', 'C'), ('L01', 'R'), ('L04', 'C'), ('L04', 'R'), ('L06', 'C'), ('L05', 'C')]:
    vals = [annual[(ou, v)][y] for y in YEARS]
    trends[f'{ou}_{v}_2010_2024'] = trend_series(YEARS, vals, f'{ou} {v} 2010-2024')
    trends[f'{ou}_{v}_2010_2023'] = trend_series(YEARS[:-1], vals[:-1], f'{ou} {v} 2010-2023')
# long L04 series dedup 1994-2024
l04 = annual[('L04', 'C')]
years_long = sorted(l04)
trends['L04_C_1994_2024'] = trend_series(years_long, [l04[y] for y in years_long], 'L04 C 1994-2024')
trends['L04_C_1994_2009'] = trend_series([y for y in years_long if y <= 2009], [l04[y] for y in years_long if y <= 2009], 'L04 C 1994-2009')
trends['L04_C_2010_2023'] = trend_series(YEARS[:-1], [l04[y] for y in YEARS[:-1]], 'L04 C 2010-2023')
# 7-state / 6-state
trends['seven_L03_2010_2024'] = trend_series(YEARS, p7_df['seven_L03'].tolist(), '7-state L03 2010-2024')
trends['seven_L03_2012_2024'] = trend_series(list(range(2012, 2025)), p7_df.loc[p7_df.year >= 2012, 'seven_L03'].tolist(), '7-state L03 2012-2024')
trends['six_L03_2010_2024'] = trend_series(YEARS, p7_df['six_L03'].tolist(), '6-state balanced L03 2010-2024')
trends['six_L03_2010_2023'] = trend_series(YEARS[:-1], p7_df.loc[p7_df.year < 2024, 'six_L03'].tolist(), '6-state balanced L03 2010-2023')
trends['res_gap_pct_2010_2023'] = trend_series(YEARS[:-1], annual_df.loc[annual_df.year < 2024, 'res_gap_pct'].tolist(), 'resident-all gap % 2010-2023')

# ---------- descriptive results ----------
def pct(a, b):
    return (b - a) / a * 100

res = {}
res['annual_2010'] = annual_df[annual_df.year == 2010].to_dict('records')[0]
res['annual_2019'] = annual_df[annual_df.year == 2019].to_dict('records')[0]
res['annual_2020'] = annual_df[annual_df.year == 2020].to_dict('records')[0]
res['annual_2023'] = annual_df[annual_df.year == 2023].to_dict('records')[0]
res['annual_2024'] = annual_df[annual_df.year == 2024].to_dict('records')[0]
res['changes_pct'] = {
    'L03_2010_2024': round(pct(annual[('L03', 'C')][2010], annual[('L03', 'C')][2024]), 2),
    'L03_2010_2023': round(pct(annual[('L03', 'C')][2010], annual[('L03', 'C')][2023]), 2),
    'L03_2019_2020': round(pct(annual[('L03', 'C')][2019], annual[('L03', 'C')][2020]), 2),
    'L03_2023_2024': round(pct(annual[('L03', 'C')][2023], annual[('L03', 'C')][2024]), 2),
    'R03_2010_2024': round(pct(annual[('L03', 'R')][2010], annual[('L03', 'R')][2024]), 2),
    'R03_2019_2020': round(pct(annual[('L03', 'R')][2019], annual[('L03', 'R')][2020]), 2),
    'R03_2023_2024': round(pct(annual[('L03', 'R')][2023], annual[('L03', 'R')][2024]), 2),
    'L01_2010_2024': round(pct(annual[('L01', 'C')][2010], annual[('L01', 'C')][2024]), 2),
    'L04_2010_2024': round(pct(annual[('L04', 'C')][2010], annual[('L04', 'C')][2024]), 2),
    'L04_1994_2024': round(pct(annual[('L04', 'C')][1994], annual[('L04', 'C')][2024]), 2),
    'L06_2010_2024': round(pct(annual[('L06', 'C')][2010], annual[('L06', 'C')][2024]), 2),
    'L05_2010_2024': round(pct(annual[('L05', 'C')][2010], annual[('L05', 'C')][2024]), 2),
}
# 7-state changes
row7 = {int(r['year']): r for r in p7_df.to_dict('records')}
res['same_state_7'] = {
    'states': s7,
    '2010': {'L03': int(row7[2010]['seven_L03']), 'rate': round(row7[2010]['seven_rate_L03'], 3), 'den': round(row7[2010]['seven_den'])},
    '2023': {'L03': int(row7[2023]['seven_L03']), 'rate': round(row7[2023]['seven_rate_L03'], 3), 'den': round(row7[2023]['seven_den'])},
    '2024': {'L03': int(row7[2024]['seven_L03']), 'rate': round(row7[2024]['seven_rate_L03'], 3), 'den': round(row7[2024]['seven_den'])},
    'change_2023_2024_pct': round(pct(row7[2023]['seven_L03'], row7[2024]['seven_L03']), 2),
    'rate_change_2023_2024_pct': round(pct(row7[2023]['seven_rate_L03'], row7[2024]['seven_rate_L03']), 2),
    'change_2010_2024_pct': round(pct(row7[2010]['seven_L03'], row7[2024]['seven_L03']), 2),
    'rate_change_2010_2024_pct': round(pct(row7[2010]['seven_rate_L03'], row7[2024]['seven_rate_L03']), 2),
    'share_of_2010_total_pct': round(row7[2010]['seven_L03'] / annual[('L03', 'C')][2010] * 100, 2),
    'share_of_2023_total_pct': round(row7[2023]['seven_L03'] / annual[('L03', 'C')][2023] * 100, 2),
}
res['balanced_6'] = {
    'states': common6,
    '2010': int(row7[2010]['six_L03']), '2023': int(row7[2023]['six_L03']), '2024': int(row7[2024]['six_L03']),
    'change_2010_2024_pct': round(pct(row7[2010]['six_L03'], row7[2024]['six_L03']), 2),
    'change_2023_2024_pct': round(pct(row7[2023]['six_L03'], row7[2024]['six_L03']), 2),
}
# 7-state thresholds
res['seven_thresholds'] = {}
for y in [2010, 2019, 2023, 2024]:
    res['seven_thresholds'][str(y)] = {
        'L03': int(row7[y]['seven_L03']), 'L04': int(row7[y]['seven_L04']), 'L06': int(row7[y]['seven_L06']),
        'ratio_L03_L04': round(row7[y]['seven_L03'] / row7[y]['seven_L04'], 3),
        'ratio_L06_L03': round(row7[y]['seven_L06'] / row7[y]['seven_L03'], 3),
    }
# top states
top = {}
for y in [2010, 2019, 2023, 2024]:
    tot = sum(state[y]['L03'].values())
    ts = sorted(state[y]['L03'].items(), key=lambda kv: -kv[1])[:5]
    top[str(y)] = [{'state': k, 'cases': v, 'share_pct': round(v / tot * 100, 2)} for k, v in ts]
    top[str(y) + '_sum_share_pct'] = round(sum(v for _, v in ts) / tot * 100, 2)
res['top5'] = top
# residence gap
res['res_gap'] = {str(y): {'L03': annual[('L03', 'C')][y], 'L01': annual[('L01', 'C')][y],
                           'gap': annual[('L03', 'C')][y] - annual[('L01', 'C')][y],
                           'gap_pct': round(annual_df.loc[annual_df.year == y, 'res_gap_pct'].iloc[0], 2)}
                  for y in [2010, 2019, 2020, 2023, 2024]}
# ratios
res['ratios'] = {str(y): {'L03_L04': round(annual[('L03', 'C')][y] / annual[('L04', 'C')][y], 3),
                           'L06_L03': round(annual[('L06', 'C')][y] / annual[('L03', 'C')][y], 3),
                           'L05_L01': round(annual[('L05', 'C')][y] / annual[('L01', 'C')][y], 3)}
                 for y in [2010, 2019, 2020, 2023, 2024]}
# L04 long series
res['L04_long'] = {str(y): annual[('L04', 'C')][y] for y in [1994, 1997, 2009, 2010, 2019, 2020, 2023, 2024]}
# participation changes
res['participation'] = {
    'n_2010': len(state[2010]['L03']), 'n_2019': len(state[2019]['L03']), 'n_2023': len(state[2023]['L03']), 'n_2024': len(state[2024]['L03']),
    'year_changes': {str(y): {'added': sorted(set(state[y]['L03']) - set(state[y-1]['L03'])), 'removed': sorted(set(state[y-1]['L03']) - set(state[y]['L03']))} for y in YEARS[1:]},
    '2024_removed_n': len(set(state[2023]['L03']) - set(state[2024]['L03'])),
}
# MMWR comparisons
mmwr = {
    '2010': {'all': 30738, 'res': 28928, 'n_states': 37},
    '2011': {'all': 28456, 'res': 27279, 'n_states': 38},
    '2012': {'all': 27218, 'res': 26034, 'n_states': 38},
    '2013': {'all': 20880, 'res': 19603, 'n_states': 29},
}
res['mmwr_vs_whc'] = {}
for y in [2010, 2011, 2012, 2013]:
    whc_all = annual[('L03', 'C')][y]; whc_res = annual[('L01', 'C')][y]
    res['mmwr_vs_whc'][str(y)] = {
        'mmwr_all': mmwr[str(y)]['all'], 'whc_all': whc_all, 'diff_all': whc_all - mmwr[str(y)]['all'],
        'diff_all_pct': round((whc_all - mmwr[str(y)]['all']) / mmwr[str(y)]['all'] * 100, 2),
        'mmwr_res': mmwr[str(y)]['res'], 'whc_res': whc_res, 'diff_res': whc_res - mmwr[str(y)]['res'],
        'diff_res_pct': round((whc_res - mmwr[str(y)]['res']) / mmwr[str(y)]['res'] * 100, 2),
        'mmwr_n': mmwr[str(y)]['n_states'], 'whc_n': len(state[y]['L03']),
    }
# WHC 2013 L04 vs MMWR 2013
res['mmwr_vs_whc_2013_L04'] = {
    'mmwr_all': 5504, 'whc_all': annual[('L04', 'C')][2013], 'diff': annual[('L04', 'C')][2013] - 5504,
    'mmwr_res': 5183, 'whc_res': annual[('L02', 'C')][2013], 'diff_res': annual[('L02', 'C')][2013] - 5183,
    'mmwr_n': 30, 'whc_n': len(state[2013]['L04']),
}
# 2010 state-level coverage vs MMWR 2015 Table 7 (37 states with 2010 values; CO and OK unavailable)
mmwr2010_states = ['AL','AK','AZ','CA','CT','FL','GA','HI','IN','IA','KS','KY','LA','ME','MD','MI','MN','MO','MT','NE','NH','NJ','NM','NY','NC','OH','OR','PA','RI','SC','TN','TX','UT','VT','WA','WI','WY']
res['coverage_2010'] = {
    'whc_states_n': len(state[2010]['L03']),
    'mmwr2010_n': len(mmwr2010_states),
    'whc_missing_from_mmwr2010': sorted(set(mmwr2010_states) - set(state[2010]['L03'])),
    'whc_extra_vs_mmwr2010': sorted(set(state[2010]['L03']) - set(mmwr2010_states)),
}
# trend results top-level concise
res['trends'] = {k: v for k, v in trends.items() if k in [
    'L03_C_2010_2024', 'L03_C_2010_2023', 'L03_R_2010_2024', 'L03_R_2010_2023',
    'L01_C_2010_2024', 'L04_C_2010_2024', 'L04_C_2010_2023', 'L04_C_1994_2024',
    'L04_R_2010_2024', 'L06_C_2010_2024', 'seven_L03_2010_2024', 'seven_L03_2012_2024',
    'six_L03_2010_2024', 'six_L03_2010_2023', 'res_gap_pct_2010_2023'
]}
res['all_trends'] = trends

out = {
    'stage': '阶段1-B-血铅监测测量审计',
    'date': '2026-12-27',
    'data_updated': 'March 2025',
    'source': 'NIOSH Worker Health Charts ABLES-aB chart API',
    'method_note': 'Log-linear OLS with HC1 robust SE; annual % change = 100*(exp(beta)-1).',
    'annual_panel': annual_df.to_dict('records'),
    'state_panel_states': all_states,
    'same_state_7': res['same_state_7'],
    'balanced_6': res['balanced_6'],
    'results': res,
    'assertions': [
        {'name': 'annual_15_years', 'ok': len(annual_df) == 15},
        {'name': '2024_7_states', 'ok': len(state[2024]['L03']) == 7},
        {'name': '2010_38_states', 'ok': len(state[2010]['L03']) == 38},
        {'name': 'L03_2024_3437', 'ok': annual[('L03', 'C')][2024] == 3437},
        {'name': 'L03_2023_15534', 'ok': annual[('L03', 'C')][2023] == 15534},
        {'name': '7state_2010_5395', 'ok': int(row7[2010]['seven_L03']) == 5395},
        {'name': '7state_2023_3210', 'ok': int(row7[2023]['seven_L03']) == 3210},
        {'name': '7state_2024_3437', 'ok': int(row7[2024]['seven_L03']) == 3437},
        {'name': 'balanced_6_2010_4829', 'ok': int(row7[2010]['six_L03']) == 4829},
        {'name': 'balanced_6_2024_2984', 'ok': int(row7[2024]['six_L03']) == 2984},
        {'name': 'res_gap_2010_2029', 'ok': annual[('L03', 'C')][2010] - annual[('L01', 'C')][2010] == 2029},
        {'name': 'res_gap_2024_41', 'ok': annual[('L03', 'C')][2024] - annual[('L01', 'C')][2024] == 41},
        {'name': 'ratio_2010_3.153', 'ok': abs(annual[('L03', 'C')][2010] / annual[('L04', 'C')][2010] - 3.153) < 0.01},
        {'name': 'ratio_2023_6.571', 'ok': abs(annual[('L03', 'C')][2023] / annual[('L04', 'C')][2023] - 6.571) < 0.01},
        {'name': 'mmwr2016_2013_diff_1378', 'ok': res['mmwr_vs_whc']['2013']['diff_all'] == 1378},
    ]
}
failed = [a for a in out['assertions'] if not a['ok']]
out['n_assertions'] = len(out['assertions']); out['n_failed'] = len(failed)
dest = OUTDIR / 'stage1_ables_analysis.json'
dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print('assertions', len(out['assertions']), 'failed', len(failed))
print('annual rows', len(annual_df), 'state rows', len(state_df), 'part rows', len(part_df), 'same-state rows', len(p7_df))
print('saved', dest, dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest())
print('\nKEY RESULTS')
print(json.dumps({k: res[k] for k in ['changes_pct', 'same_state_7', 'balanced_6', 'seven_thresholds', 'top5', 'res_gap', 'ratios', 'participation', 'mmwr_vs_whc', 'mmwr_vs_whc_2013_L04', 'coverage_2010']}, ensure_ascii=False, indent=1)[:12000])
print('\nTRENDS')
for k, v in res['trends'].items():
    print(k, v)
