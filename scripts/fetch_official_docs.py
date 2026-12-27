# -*- coding: utf-8 -*-
"""Fetch official ABLES documentation and related official pages into _cache."""
import requests, json, hashlib, re
from pathlib import Path

OUT = Path(__file__).parent / '_cache'
OUT.mkdir(parents=True, exist_ok=True)
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
ITEMS = {
    'ables_data_submission_2024.pdf': 'https://www.cdc.gov/niosh/media/pdfs/2024/04/Data-submission-information-for-ABLES-Program.pdf',
    'ables_2008_annual_report.pdf': 'http://www.oem.msu.edu/images/annual_reports/occupational_illness/2008ALBESANN%20RPT-x2.pdf',
    'ables_2020_2021_lead_report.pdf': 'https://oem.msu.edu/images/annual_reports/2020/2020_2021_Lead_Report.pdf',
    'cdc_trends_workplace_lead.html': 'https://www.cdc.gov/niosh/lead/data/index.html',
    'mmwr_1994_2013.html': 'https://www.cdc.gov/mmwr/preview/mmwrhtml/mm6355a5.htm',
    'mmwr_1994_2012.html': 'https://www.cdc.gov/mmwr/preview/mmwrhtml/mm6254a4.htm',
}
meta = []
for fn, url in ITEMS.items():
    p = OUT / fn
    if p.exists():
        meta.append({'file': fn, 'url': url, 'status': 'cached', 'bytes': p.stat().st_size,
                     'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
        continue
    try:
        r = requests.get(url, headers=H, timeout=60)
        rec = {'file': fn, 'url': url, 'status': r.status_code, 'bytes': len(r.content)}
        if r.status_code == 200:
            p.write_bytes(r.content)
            rec['sha256'] = hashlib.sha256(r.content).hexdigest()
        meta.append(rec)
        print(fn, r.status_code, len(r.content))
    except Exception as e:
        meta.append({'file': fn, 'url': url, 'status': 'error', 'error': repr(e)})
        print(fn, 'ERROR', e)
(OUT / 'official_docs_meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')

# parse cdc trends page links
p = OUT / 'cdc_trends_workplace_lead.html'
if p.exists():
    html = p.read_text(encoding='utf-8', errors='replace')
    t = re.sub(r'<script.*?</script>', ' ', html, flags=re.S)
    t = re.sub(r'<style.*?</style>', ' ', t, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'\s+', ' ', t)
    print('\n--- CDC TRENDS TEXT ---')
    print(t[:8000])
    print('\n--- CDC LINKS ---')
    for h in sorted(set(re.findall(r'href="([^"]+)"', html))):
        if any(k in h.lower() for k in ['xlsx', 'pdf', 'ables', 'lead', 'data', 'zip']):
            print(h)
