# -*- coding: utf-8 -*-
import json
from pathlib import Path

AB = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_radar\_cache_r22\ables')

def load_state(ou, y):
    j = json.loads((AB / f'state_{ou}_C_{y}.json').read_text(encoding='utf-8'))
    states = {s['Id']: s['Value'] for s in j['Series'] if s['Id'] is not None}
    total = [s['Value'] for s in j['Series'] if s['Id'] is None][0]
    return states, total

years = list(range(2010, 2025))
sets = {}
for y in years:
    s, t = load_state('L03', y)
    sets[y] = s

common = set(sets[2010])
for y in years:
    common &= set(sets[y])
print('states present all 15 years:', len(common), sorted(common))

s2024 = set(sets[2024])
print('\n2024 7 states:', sorted(s2024))
for y in [2010, 2011, 2015, 2019, 2020, 2022, 2023, 2024]:
    s = sets[y]
    tot24 = sum(s.get(k, 0) for k in s2024)
    tot = sum(s.values())
    print(y, 'n', len(s), 'total', tot, '7-state sum', tot24, '7-state share %', round(tot24/tot*100, 2) if tot else None,
          'missing from 2024-set?', sorted(s2024 - set(s))[:10])

print('\nbalanced panel annual totals (L03)')
for y in years:
    print(y, sum(sets[y][k] for k in common))

print('\nstate set changes year over year (L03)')
for y in years[1:]:
    prev, cur = set(sets[y-1]), set(sets[y])
    print(y, 'n', len(cur), 'added', sorted(cur-prev), 'removed', sorted(prev-cur))

# 2024 vs 2023 within 7 states, rates using state R files
def load_rate(y):
    j = json.loads((AB / f'state_L03_R_{y}.json').read_text(encoding='utf-8'))
    return {s['Id']: s['Value'] for s in j['Series'] if s['Id'] is not None}
for y in [2010, 2019, 2023, 2024]:
    r = load_rate(y)
    c = sets[y]
    # implied denominator = count/rate*100000
    den = sum(c[k] / r[k] * 100000 for k in s2024 if k in c and k in r and r[k] > 0)
    cnt = sum(c.get(k, 0) for k in s2024)
    print('7-state year', y, 'count', cnt, 'implied den', round(den), 'rate', round(cnt/den*100000, 3) if den else None)
