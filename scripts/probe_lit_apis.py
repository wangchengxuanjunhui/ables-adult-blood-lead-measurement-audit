# -*- coding: utf-8 -*-
import requests, json, time
H = {'User-Agent': 'Mozilla/5.0 (research; mailto:16263597@cumt.edu.cn)'}

def get(url, params=None):
    try:
        r = requests.get(url, params=params, headers=H, timeout=30)
        print(url, r.status_code, len(r.content), r.text[:200].replace('\n',' '))
        return r
    except Exception as e:
        print(url, 'ERR', repr(e))
        return None

r = get('https://api.openalex.org/works', {'search': 'Adult Blood Lead Epidemiology and Surveillance ABLES', 'per-page': 10, 'mailto': '16263597@cumt.edu.cn'})
if r and r.status_code == 200:
    j = r.json()
    print('count', j.get('meta', {}).get('count'))
    for w in j.get('results', [])[:10]:
        print(w.get('publication_year'), w.get('title'), w.get('doi'))

r = get('https://api.semanticscholar.org/graph/v1/paper/search', {'query': 'Adult Blood Lead Epidemiology and Surveillance ABLES', 'limit': 10, 'fields': 'title,year,venue,externalIds,authors,citationCount'})
if r and r.status_code == 200:
    j = r.json()
    print('total', j.get('total'))
    for w in j.get('data', [])[:10]:
        print(w.get('year'), w.get('title'), w.get('externalIds'))
