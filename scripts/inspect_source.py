# -*- coding: utf-8 -*-
import re
from pathlib import Path

p = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_ables\_cache\source_ables.html')
html = p.read_text(encoding='utf-8', errors='replace')
t = re.sub(r'<script.*?</script>', ' ', html, flags=re.S)
t = re.sub(r'<style.*?</style>', ' ', t, flags=re.S)
t = re.sub(r'<[^>]+>', ' ', t)
t = re.sub(r'\s+', ' ', t)
print(t[:12000])
print('\n---LINKS---')
for h in sorted(set(re.findall(r'href="([^"]+)"', html))):
    if any(k in h.lower() for k in ['ables', 'lead', 'annual', 'report', 'technical', 'pdf', 'data', 'cdc', 'state']):
        print(h)
