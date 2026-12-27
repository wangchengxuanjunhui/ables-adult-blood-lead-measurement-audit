# -*- coding: utf-8 -*-
import requests, hashlib, json, re
from pathlib import Path
from pypdf import PdfReader

OUT = Path(__file__).parent / '_cache'
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'}
docs = {
    'ables_omb_icr_2024.pdf': 'https://omb.report/icr/202405-0920-005/doc/142936001.pdf',
    'ables_federal_register_2024.pdf': 'https://public-inspection.federalregister.gov/2024-11589.pdf',
}
for fn, u in docs.items():
    p = OUT / fn
    if not p.exists():
        try:
            r = requests.get(u, headers=H, timeout=90)
            print(fn, r.status_code, len(r.content))
            if r.status_code == 200:
                p.write_bytes(r.content)
        except Exception as e:
            print(fn, 'ERROR', repr(e))
    if p.exists():
        try:
            rd = PdfReader(str(p))
            full = '\n\n---PAGE---\n\n'.join((pg.extract_text() or '') for pg in rd.pages)
            (OUT / fn.replace('.pdf', '.txt')).write_text(full, encoding='utf-8')
            print(fn, 'pages', len(rd.pages), 'chars', len(full))
            for kw in ['1987', '2013', '2024', 'state', 'participat', 'funding', '37']:
                hits = list(re.finditer(kw, full, flags=re.I))
                if hits:
                    print(' ', kw, len(hits))
                    pos = hits[0].start()
                    print('   ', full[max(0,pos-300):pos+500].replace('\n',' ')[:800])
        except Exception as e:
            print(fn, 'parse error', repr(e))
