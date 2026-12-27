# -*- coding: utf-8 -*-
import re
from pathlib import Path

p = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_radar\_cache_r22\ables_page.html')
html = p.read_text(encoding='utf-8', errors='replace')
t = re.sub(r'<script.*?</script>', ' ', html, flags=re.S)
t = re.sub(r'<style.*?</style>', ' ', t, flags=re.S)
t = re.sub(r'<[^>]+>', ' ', t)
t = re.sub(r'\s+', ' ', t)
print(t[:18000])
print('\n---LINKS---')
links = sorted(set(re.findall(r'href="([^"]+)"', html)))
for h in links:
    if any(k in h.lower() for k in ['ables', 'lead', 'annual', 'report', 'technical', 'pdf', 'data', 'cdc']):
        print(h)
