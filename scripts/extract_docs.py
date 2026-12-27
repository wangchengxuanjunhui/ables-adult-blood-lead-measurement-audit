# -*- coding: utf-8 -*-
import re
from pathlib import Path
from pypdf import PdfReader

OUT = Path(__file__).parent / '_cache'

for fn in ['ables_data_submission_2024.pdf', 'ables_2008_annual_report.pdf', 'ables_2020_2021_lead_report.pdf']:
    p = OUT / fn
    if not p.exists():
        continue
    print('\n' + '='*30, fn, '='*30)
    r = PdfReader(str(p))
    print('pages', len(r.pages))
    text = []
    for i, page in enumerate(r.pages):
        t = page.extract_text() or ''
        text.append(t)
    full = '\n\n---PAGE---\n\n'.join(text)
    (OUT / (fn.replace('.pdf', '.txt'))).write_text(full, encoding='utf-8')
    # print relevant excerpts
    for kw in ['StateRes', 'State Residence', 'StateRep', 'State residents', 'state resident', 'nonresident', '2011', '25', 'case definition', 'participat', 'reporting']:
        idxs = [m.start() for m in re.finditer(kw, full, flags=re.I)]
        if idxs:
            print(f'[{kw}] {len(idxs)} hits')
            for pos in idxs[:4]:
                s = full[max(0, pos-350):pos+650].replace('\n', ' ')
                print('  ...', s[:1000])

p = OUT / 'mmwr_1994_2012.html'
if p.exists():
    html = p.read_text(encoding='utf-8', errors='replace')
    t = re.sub(r'<script.*?</script>', ' ', html, flags=re.S)
    t = re.sub(r'<style.*?</style>', ' ', t, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'\s+', ' ', t)
    print('\n' + '='*30, 'MMWR 1994-2012', '='*30)
    print(t[:9000])
    (OUT / 'mmwr_1994_2012.txt').write_text(t, encoding='utf-8')
