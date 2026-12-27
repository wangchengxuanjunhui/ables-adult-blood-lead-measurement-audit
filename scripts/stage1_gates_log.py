# -*- coding: utf-8 -*-
import json, hashlib
from pathlib import Path

OUT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-血铅监测测量审计')
files = [
    '2026-12-27-血铅监测测量审计-阶段1正式查新与可行性简报.md',
    '创新性评估.md',
    '目标刊与自引核对_JOMT.md',
    'stage1_ables_check.json',
    'stage1_ables_analysis.json',
    'stage1_ables_validation.json',
    'stage1_ables_lit_search.json',
    'stage1_ables_ref_verify.json',
    'stage1_ables_doc_check.json',
    'ables_annual_series.csv',
    'ables_state_year.csv',
    'ables_participation_panel.csv',
    'ables_same_state_panels.csv',
    '_cache/ables_cache_manifest.json',
    '_cache/mmwr_2016_2013_excerpt.txt',
    '_cache/cdc_programs_excerpt.txt',
    '_cache/cdc_trends_excerpt.txt',
]
rec = []
for f in files:
    p = OUT / f
    rec.append({'file': f, 'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
log = {
    'stage': '阶段1-B-血铅监测测量审计',
    'date': '2026-12-27',
    'decision': 'CONDITIONAL GO',
    'innovation_self_score': '34/40',
    'checks': {
        'stage1_ables_check': {'n_checks': 216, 'n_failed': 0},
        'stage1_ables_analysis': {'n_assertions': 15, 'n_failed': 0},
        'stage1_ables_validation': {'n_checks': 343, 'n_failed': 0},
        'stage1_ables_doc_check': {'n_checks': 168, 'n_failed': 0},
    },
    'writing_check': {'brief': 'pass', 'innovation': 'pass', 'journal_scope_selfcite': 'pass'},
    'gate_text': {'brief': 'FAIL 0 / WARN 0', 'innovation': 'FAIL 0 / WARN 0', 'journal_scope_selfcite': 'FAIL 0 / WARN 0'},
    'literature_search': {'pubmed': '3 queries, 52/752/1 results', 'semantic_scholar': '2 queries, 146/447 results', 'google_scholar': '3 queries, 1/10/10 results', 'cnki': '3 queries, 0/20/20 results', 'openalex': 'rate limited, no result'},
    'journal': 'Journal of Occupational Medicine and Toxicology (JOMT)',
    'self_citations': {'selected': 7, 'verified': 7, 'retraction_clear': 7, 'recent_2021_2026': 5},
    'files': rec,
}
p = OUT / 'stage1_gates_log.json'
p.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding='utf-8')
print('saved', p, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest())
for r in rec:
    print(r['file'], r['bytes'], r['sha256'][:16])
