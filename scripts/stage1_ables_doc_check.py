# -*- coding: utf-8 -*-
"""Check that stage 1 brief and innovation evaluation numbers match analysis JSON / CSV."""
import json, hashlib, os
from pathlib import Path

BASE = Path(__file__).parent
OUTDIR = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-血铅监测测量审计')
AN = json.loads((OUTDIR / 'stage1_ables_analysis.json').read_text(encoding='utf-8'))
brief = (OUTDIR / '2026-12-27-血铅监测测量审计-阶段1正式查新与可行性简报.md').read_text(encoding='utf-8')
innov = (OUTDIR / '创新性评估.md').read_text(encoding='utf-8')
journal = (OUTDIR / '目标刊与自引核对_JOMT.md').read_text(encoding='utf-8')
res = AN['results']
checks = []
def chk(name, cond, detail=''):
    checks.append({'name': name, 'ok': bool(cond), 'detail': str(detail)})
    if not cond:
        print('FAIL', name, detail)

def has(text, s, name=None):
    chk(name or f'contains_{s}', s in text, s)

# annual key values
for y in [2010, 2019, 2020, 2023, 2024]:
    row = next(r for r in AN['annual_panel'] if r['year'] == y)
    has(brief, f"{row['L03_cases']:,}", f'brief_L03_{y}')
    has(brief, f"{row['L01_cases']:,}", f'brief_L01_{y}')
    has(brief, f"{row['L04_cases']:,}", f'brief_L04_{y}')
    has(brief, f"{row['states_L03']}", f'brief_states_{y}')
# changes
for k in ['L03_2010_2024', 'L03_2010_2023', 'L03_2019_2020', 'L03_2023_2024', 'R03_2010_2024', 'R03_2019_2020', 'R03_2023_2024']:
    v = abs(res['changes_pct'][k])
    has(brief, f"{v:.2f}", f'brief_change_{k}')
# 7-state
s7 = res['same_state_7']
for k in ['2010', '2023', '2024']:
    has(brief, f"{s7[k]['L03']:,}", f'brief_7state_{k}')
has(brief, '7.07', 'brief_7state_2023_24')
has(brief, '6.48', 'brief_7state_rate_2023_24')
has(brief, '36.29', 'brief_7state_2010_24')
has(brief, '45.29', 'brief_7state_rate_2010_24')
has(brief, '20.66', 'brief_7state_share_2023')
has(brief, '19.28', 'brief_7state_share_2010')
# balanced
b6 = res['balanced_6']
for k in ['2010', '2023', '2024']:
    has(brief, f"{b6[k]:,}", f'brief_bal6_{k}')
has(brief, '38.21', 'brief_bal6_2010_24')
has(brief, '4.96', 'brief_bal6_2023_24')
# top5
for y in ['2010', '2023', '2024']:
    has(brief, f"{res['top5'][y][0]['cases']:,}", f'brief_top1_{y}')
    has(brief, f"{res['top5'][y+'_sum_share_pct']:.2f}", f'brief_top5_share_{y}')
    for item in res['top5'][y]:
        has(brief, item['state'], f'brief_top_state_{y}_{item["state"]}')
has(brief, '94.09', 'brief_top5_2024_share')
has(brief, '43.06', 'brief_top5_2010_share')
# residence gap
for y in ['2010', '2019', '2020', '2023', '2024']:
    g = res['res_gap'][y]
    has(brief, f"{g['gap']:,}", f'brief_gap_{y}')
    has(brief, f"{g['gap_pct']:.2f}", f'brief_gap_pct_{y}')
# threshold ratios
for y in ['2010', '2019', '2020', '2023', '2024']:
    r = res['ratios'][y]
    has(brief, f"{r['L03_L04']:.3f}", f'brief_ratio_L03_L04_{y}')
# 7-state thresholds
for y in ['2010', '2019', '2023', '2024']:
    t = res['seven_thresholds'][y]
    has(brief, f"{t['L03']:,}", f'brief_7thr_L03_{y}')
    has(brief, f"{t['L04']:,}", f'brief_7thr_L04_{y}')
has(brief, '4.433', 'brief_7thr_ratio_2010')
has(brief, '6.461', 'brief_7thr_ratio_2024')
# L04 long
for y in ['1994', '1997', '2009', '2010', '2019', '2020', '2023', '2024']:
    has(brief, f"{res['L04_long'][y]:,}", f'brief_L04_{y}')
has(brief, '94.23', 'brief_L04_1994_24')
# participation
has(brief, '38', 'brief_n_states_2010')
has(brief, '27', 'brief_n_states_2023')
has(brief, '7', 'brief_n_states_2024')
has(brief, '20', 'brief_2024_removed_20')
for st in ['AZ','CT','FL','GA','HI','IL','IN','KY','MN','MO','NE','NH','NJ','NM','NY','OK','OR','PA','TX','WA']:
    has(brief, st, f'brief_2024_removed_{st}')
# MMWR
for y in ['2010', '2011', '2012', '2013']:
    m = res['mmwr_vs_whc'][y]
    has(brief, f"{m['diff_all']:,}".replace('-', '−'), f'brief_mmwr_diff_{y}')
    has(brief, f"{abs(m['diff_all_pct']):.2f}", f'brief_mmwr_diff_pct_{y}')
has(brief, '1,010', 'brief_mmwr_L04_diff')
has(brief, '18.35', 'brief_mmwr_L04_diff_pct')
has(brief, '987', 'brief_mmwr_L02_diff')
has(brief, '19.04', 'brief_mmwr_L02_diff_pct')
# journal facts
for s in ['Journal of Occupational Medicine and Toxicology', '1745-6673', 'SCIE', 'Q2', '3.2', '2,690', '3,190', '2,390', 'OM-26-OP-448']:
    has(journal, s, f'journal_{s}')
for doi in ['10.1186/s12995-024-00422-9', '10.1186/s12995-015-0046-9', '10.1186/1745-6673-9-28',
            '10.1186/s12995-025-00481-6', '10.1186/s12995-023-00386-2', '10.1186/s12995-021-00325-z', '10.1186/s12995-024-00423-8']:
    has(journal, doi, f'journal_selfcite_{doi}')
# innovation
has(innov, '34/40', 'innov_score')
for s in ['研究空白', '贡献', '最接近', '最笨合理基准', 'OpenAlex', '2024 年 7 州']:
    has(innov, s, f'innov_{s}')
# hash and size in brief
for fn in ['stage1_ables_check.json', 'stage1_ables_analysis.json', 'stage1_ables_validation.json']:
    p = OUTDIR / fn
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    chk(f'brief_hash_{fn}', h in brief, h)
    chk(f'brief_size_{fn}', f'{p.stat().st_size:,}' in brief, p.stat().st_size)
# key analysis internal consistency
chk('analysis_2010_to_2023_rate', abs((res['annual_2023']['L03_rate'] / res['annual_2010']['L03_rate'] - 1) * 100 + 46.02) < 0.02)
chk('analysis_2024_vs_2023', abs(res['changes_pct']['L03_2023_2024'] + 77.87) < 0.01)
chk('analysis_7state_direction', s7['change_2023_2024_pct'] > 0 and s7['change_2010_2024_pct'] < 0)
chk('analysis_mmwr_2013_sign', res['mmwr_vs_whc']['2013']['diff_all'] > 0)
chk('analysis_mmwr_2010_sign', res['mmwr_vs_whc']['2010']['diff_all'] < 0)

failed = [c for c in checks if not c['ok']]
out = {'stage': '阶段1-B-血铅监测测量审计', 'date': '2026-12-27', 'n_checks': len(checks), 'n_failed': len(failed), 'failed': failed, 'checks': checks}
dest = OUTDIR / 'stage1_ables_doc_check.json'
dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print('checks', len(checks), 'failed', len(failed), 'saved', dest, dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest())
