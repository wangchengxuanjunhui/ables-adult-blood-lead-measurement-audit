# -*- coding: utf-8 -*-
import requests, hashlib, json
from pathlib import Path

OUT = Path(__file__).parent / '_cache'
OUT.mkdir(parents=True, exist_ok=True)
url = 'https://www.cdc.gov/niosh/media/files/2026/11/Adult-Blood-Lead-Epidemiology-and-Surveillance-Data-for-Tableau-Dashboards-November-2026.xlsx'
p = OUT / 'ABLES_dashboard_workbook_Nov2026.xlsx'
if not p.exists():
    r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=90)
    print('status', r.status_code, 'bytes', len(r.content))
    if r.status_code == 200:
        p.write_bytes(r.content)
rec = {'url': url, 'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
(OUT / 'workbook_meta.json').write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding='utf-8')
print(rec)

import openpyxl
wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
print('sheets:', wb.sheetnames)
for sn in wb.sheetnames:
    ws = wb[sn]
    print('\nSHEET', sn, 'dims', ws.max_row, ws.max_column)
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        print(row[:15])
        if i >= 8:
            break
