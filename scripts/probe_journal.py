# -*- coding: utf-8 -*-
import requests, json
from pathlib import Path

OUT = Path(__file__).parent / '_cache'
H = {'User-Agent': 'Mozilla/5.0'}
items = {
    'jomt_doaj.json': 'https://doaj.org/api/search/journals/issn%3A1745-6673',
    'ijomeh_doaj.json': 'https://doaj.org/api/search/journals/issn%3A1232-1087',
    'medicine_doaj.json': 'https://doaj.org/api/search/journals/issn%3A0025-7974',
}
for fn, url in items.items():
    r = requests.get(url, headers=H, timeout=30)
    print(fn, r.status_code, len(r.content))
    if r.status_code == 200:
        (OUT / fn).write_bytes(r.content)
        try:
            j = r.json()
            for rec in j.get('results', [])[:1]:
                bib = rec.get('bibjson', {})
                print(' title:', bib.get('title'))
                print(' publisher:', bib.get('publisher'))
                print(' aims:', (bib.get('aims') or '')[:1500])
                print(' scope:', (bib.get('scope') or '')[:1500])
                print(' apc:', bib.get('apc'))
                print(' license:', bib.get('license'))
                print(' refs:', bib.get('ref'))
        except Exception as e:
            print('parse err', e)
