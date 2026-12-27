# -*- coding: utf-8 -*-
import json
from pathlib import Path
AB = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_radar\_cache_r22\ables')
for fn in ['year_L03_C.json', 'year_L03_R.json', 'year_L04_C.json', 'state_L03_C_2010.json', 'state_L03_C_2024.json']:
    j = json.loads((AB / fn).read_text(encoding='utf-8'))
    print('\n===', fn, 'keys:', list(j.keys()))
    for k, v in j.items():
        if k == 'Series':
            print('Series n=', len(v), 'first=', v[:3], 'last=', v[-3:])
        else:
            s = json.dumps(v, ensure_ascii=False)
            print(k, '=', s[:1000])
