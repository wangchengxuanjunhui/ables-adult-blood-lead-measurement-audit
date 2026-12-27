# -*- coding: utf-8 -*-
import json
from pathlib import Path

AB = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_radar\_cache_r22\ables')
for ou in ['L01', 'L03', 'L04', 'L06']:
    print('\nOU', ou)
    for y in [2010, 2011, 2019, 2020, 2022, 2023, 2024, 2025]:
        j = json.loads((AB / f'state_{ou}_C_{y}.json').read_text(encoding='utf-8'))
        ser = j['Series']
        states = [(s['Id'], s['Value']) for s in ser if s['Id'] is not None]
        total = [(s['Id'], s['Value']) for s in ser if s['Id'] is None]
        print(y, 'n', len(states), 'sum', sum(v for _, v in states), 'total', total, 'first', states[:2])

print('\nAnnual files')
for fn in ['year_L01_C', 'year_L03_C', 'year_L03_R', 'year_L04_C', 'year_L06_C', 'year_L05_C']:
    j = json.loads((AB / f'{fn}.json').read_text(encoding='utf-8'))
    vals = [(s['Id'], s['Value']) for s in j['Series']]
    print(fn, len(vals), vals[:2], vals[-2:])
