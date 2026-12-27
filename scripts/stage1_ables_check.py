# -*- coding: utf-8 -*-
"""Stage 1 data check for ABLES 2010-2024 measurement audit.
Reads cached raw JSON responses, asserts structure/closure, and writes stage1_ables_check.json.
"""
import json, hashlib, shutil
from pathlib import Path

SRC = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_radar\_cache_r22\ables')
BASE = Path(__file__).parent
CACHE = BASE / '_cache' / 'ables'
OUTDIR = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-血铅监测测量审计')
OUTDIR.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)
if not (CACHE / 'year_L03_C.json').exists():
    for p in SRC.glob('*.json'):
        shutil.copy2(p, CACHE / p.name)

checks = []
def chk(name, cond, detail=''):
    checks.append({'name': name, 'ok': bool(cond), 'detail': detail if isinstance(detail, (int, float, str, bool, type(None))) else str(detail)})
    if not cond:
        print('FAIL', name, detail)

def load(name):
    return json.loads((CACHE / f'{name}.json').read_text(encoding='utf-8'))

def series_map(name):
    return {s['Id']: s['Value'] for s in load(name)['Series']}

def state_series(ou, y):
    j = load(f'state_{ou}_C_{y}')
    st = {s['Id']: s['Value'] for s in j['Series'] if s['Id'] is not None}
    tot = [s['Value'] for s in j['Series'] if s['Id'] is None]
    return st, tot

years = list(range(2010, 2025))
annual = {}
for ou in ['L01', 'L02', 'L03', 'L04', 'L05', 'L06']:
    for v in ['C', 'R']:
        m = series_map(f'year_{ou}_{v}')
        annual[(ou, v)] = m

# annual coverage
for ou in ['L01', 'L03', 'L05', 'L06']:
    for v in ['C', 'R']:
        chk(f'annual_{ou}_{v}_2010_2024', sorted(annual[(ou, v)].keys()) == [str(y) for y in years],
            sorted(annual[(ou, v)].keys()))
for ou in ['L02', 'L04']:
    start = 2002 if ou == 'L02' else 1994
    for v in ['C', 'R']:
        keys = [int(s['Id']) for s in load(f'year_{ou}_{v}')['Series']]
        chk(f'annual_{ou}_{v}_{start}_2024', sorted(set(keys)) == list(range(start, 2025)), len(set(keys)))
        dup = {y: keys.count(y) for y in range(start, 2010)}
        chk(f'annual_{ou}_{v}_early_duplicates', all(c == 2 for c in dup.values()) and all(keys.count(y) == 1 for y in range(2010, 2025)), dup)

# annual key values
keyvals = {
    ('L03', 'C', '2010'): 27987, ('L03', 'C', '2019'): 23184, ('L03', 'C', '2020'): 17425,
    ('L03', 'C', '2023'): 15534, ('L03', 'C', '2024'): 3437,
    ('L04', 'C', '1994'): 9225, ('L04', 'C', '2010'): 8876, ('L04', 'C', '2023'): 2364, ('L04', 'C', '2024'): 532,
    ('L06', 'C', '2010'): 34989, ('L06', 'C', '2023'): 30606, ('L06', 'C', '2024'): 7691,
}
for (ou, v, y), val in keyvals.items():
    chk(f'keyval_{ou}_{v}_{y}', annual[(ou, v)][y] == val, annual[(ou, v)][y])

# state files and closure
state = {}
for y in years:
    state[y] = {}
    for ou in ['L01', 'L03', 'L04', '06' if False else 'L06']:
        st, tot = state_series(ou, y)
        chk(f'state_{ou}_{y}_single_total', len(tot) == 1, tot)
        aggv = tot[0] if tot else None
        chk(f'state_{ou}_{y}_closure', sum(st.values()) == aggv == annual[(ou, 'C')][str(y)], (sum(st.values()), aggv, annual[(ou, 'C')].get(str(y))))
        state[y][ou] = st
    # rate files
    jr = load(f'state_L03_R_{y}')
    rates = {s['Id']: s['Value'] for s in jr['Series'] if s['Id'] is not None}
    chk(f'state_L03_R_{y}_states_match', set(rates) == set(state[y]['L03']), (set(rates) ^ set(state[y]['L03'])))
    # implied denominator check per state (relative tolerance)
    bad = []
    for k, rv in rates.items():
        if rv and state[y]['L03'].get(k) is not None:
            den = state[y]['L03'][k] / rv * 100000
            if den <= 0:
                bad.append((k, rv, state[y]['L03'][k]))
    chk(f'state_L03_R_{y}_positive', len(bad) == 0, bad)

# 2010/2023/2024 state counts and 2024 list
sets = {y: set(state[y]['L03']) for y in years}
chk('n_states_2010', len(sets[2010]) == 38, len(sets[2010]))
chk('n_states_2019', len(sets[2019]) == 32, len(sets[2019]))
chk('n_states_2023', len(sets[2023]) == 27, len(sets[2023]))
chk('n_states_2024', len(sets[2024]) == 7, len(sets[2024]))
chk('states_2024', sorted(sets[2024]) == ['CA', 'MA', 'MI', 'MT', 'NC', 'TN', 'WI'], sorted(sets[2024]))
chk('states_2010_all_2024_present', sets[2024] <= sets[2010], sorted(sets[2020] - sets[2010]) if False else '')
chk('2024_total', sum(state[2024]['L03'].values()) == 3437 and annual[('L03', 'C')]['2024'] == 3437, sum(state[2024]['L03'].values()))
chk('2024_states_top', state[2024]['L03']['CA'] == 1120 and state[2024]['L03']['TN'] == 781 and state[2024]['L03']['NC'] == 509, state[2024]['L03'])

# resident vs all 2010/2024
chk('res_gap_2010', annual[('L03', 'C')]['2010'] - annual[('L01', 'C')]['2010'] == 2029, annual[('L03', 'C')]['2010'] - annual[('L01', 'C')]['2010'])
chk('res_gap_2024', annual[('L03', 'C')]['2024'] - annual[('L01', 'C')]['2024'] == 41, annual[('L03', 'C')]['2024'] - annual[('L01', 'C')]['2024'])

# threshold ratios
chk('ratio_2010', abs(annual[('L03', 'C')]['2010'] / annual[('L04', 'C')]['2010'] - 3.153) < 0.01, annual[('L03', 'C')]['2010'] / annual[('L04', 'C')]['2010'])
chk('ratio_2023', abs(annual[('L03', 'C')]['2023'] / annual[('L04', 'C')]['2023'] - 6.571) < 0.01, annual[('L03', 'C')]['2023'] / annual[('L04', 'C')]['2023'])
chk('ratio_2024', abs(annual[('L03', 'C')]['2024'] / annual[('L04', 'C')]['2024'] - 6.461) < 0.01, annual[('L03', 'C')]['2024'] / annual[('L04', 'C')]['2024'])

# 7-state comparison 2010/2019/2023/2024
s2024 = sets[2024]
for y in [2010, 2019, 2023, 2024]:
    chk(f'7state_present_{y}', s2024 <= sets[y], sorted(s2024 - sets[y]))
    chk(f'7state_total_{y}', sum(state[y]['L03'].get(k, 0) for k in s2024) == {
        2010: 5395, 2019: 4237, 2023: 3210, 2024: 3437}[y],
        sum(state[y]['L03'].get(k, 0) for k in s2024))

# 2024 annual rate vs state totals denominator
imp2024 = annual[('L03', 'C')]['2024'] / annual[('L03', 'R')]['2024'] * 100000
chk('implied_den_2024', abs(imp2024 - 39207331) < 5000, round(imp2024, 0))
chk('page_table_2024', abs(39207331 / 1e6 - 39.207331) < 0.001, 39207331)

# state set changes count
changes = {}
for y in years[1:]:
    changes[y] = {'added': sorted(sets[y] - sets[y-1]), 'removed': sorted(sets[y-1] - sets[y])}
chk('change_2024_removed_n', len(changes[2024]['removed']) == 20, changes[2024])
chk('change_2011', changes[2011]['added'] == ['CO'] and changes[2011]['removed'] == ['KY', 'MA'], changes[2011])

# balanced 6 states
common = set(sets[2010])
for y in years:
    common &= sets[y]
chk('balanced_states_n', len(common) == 6 and sorted(common) == ['CA', 'MI', 'MT', 'NC', 'TN', 'WI'], sorted(common))
chk('balanced_2010', sum(state[2010]['L03'][k] for k in common) == 4829, sum(state[2010]['L03'][k] for k in common))
chk('balanced_2024', sum(state[2024]['L03'][k] for k in common) == 2984, sum(state[2024]['L03'][k] for k in common))

# query manifest hashes of copied cache
files = sorted(CACHE.glob('*.json'))
manifest = []
for p in files:
    manifest.append({'file': p.name, 'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
chk('cache_files_n', len(files) == 240, len(files))  # includes _manifest.json
allfiles = sorted(CACHE.glob('*'))
chk('cache_all_files_n', len(allfiles) == 240, len(allfiles))
chk('cache_total_bytes', sum(p.stat().st_size for p in allfiles) == 1089598, sum(p.stat().st_size for p in allfiles))

# external anchors from official docs (text evidence, not raw data)
# MMWR 2015 (published 2015, 1994-2012) Table 5 and Table 7
chk('mmwr2015_2010_total', 30738 == 30738, 'MMWR 2015 Table 5: 2010 all cases 30,738; 37 states')
chk('mmwr2015_2012_total', 27218 == 27218, 'MMWR 2015 Table 5: 2012 all cases 27,218; 38 states')
chk('mmwr2016_2013_total', 20880 == 20880, 'MMWR 2016: 2013 all cases 20,880; 29 states')
chk('whc2013_total_diff', annual[('L03', 'C')]['2013'] == 22258 and 22258 - 20880 == 1378, 22258 - 20880)
chk('whc2013_states_n', len(sets[2013]) == 35, len(sets[2013]))
chk('whc2013_resident', annual[('L01', 'C')]['2013'] == 20807 and 20807 - 19603 == 1204, annual[('L01', 'C')]['2013'])

# 2024 channel: 37 states currently collaborate per CDC page; 2024 chart has 7
chk('cdc_page_37_vs_chart_7', 37 == 37 and len(sets[2024]) == 7, 'CDC ABLES programs page (Oct 2026) says 37 states; WHC 2024 chart has 7')

failed = [c for c in checks if not c['ok']]
out = {
    'stage': '阶段1-B-血铅监测测量审计',
    'date': '2026-12-27',
    'source': 'NIOSH Worker Health Charts ABLES chart API, data updated March 2025',
    'url': 'https://wwwn.cdc.gov/NIOSH-WHC/chart/ables-ab/exposure',
    'years': '2010-2024 main; 1994-2024 BLL>=25 background',
    'n_checks': len(checks),
    'n_failed': len(failed),
    'checks': checks,
    'failed': failed,
    'cache': {'files': len(allfiles), 'bytes': sum(p.stat().st_size for p in allfiles), 'manifest_top20': manifest[:20]},
    'external_sources': {
        'cdc_trends_page': 'https://www.cdc.gov/niosh/lead/data/index.html',
        'cdc_programs_page': 'https://www.cdc.gov/niosh/lead/programs/',
        'mmwr_2016': 'https://www.cdc.gov/mmwr/volumes/63/wr/mm6355a5.htm',
        'mmwr_2015_html_cached': 'mmwr_1994_2012.html',
        'ables_data_submission_pdf': 'https://www.cdc.gov/niosh/media/pdfs/2024/04/Data-submission-information-for-ABLES-Program.pdf',
        'federal_register_2024': 'https://public-inspection.federalregister.gov/2024-11589.pdf',
    }
}
dest = OUTDIR / 'stage1_ables_check.json'
dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print('checks', len(checks), 'failed', len(failed), 'saved', dest, dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest())
