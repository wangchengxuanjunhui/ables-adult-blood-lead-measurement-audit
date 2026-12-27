# -*- coding: utf-8 -*-
import re, json
from pathlib import Path

t = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_ables\_cache\mmwr_1994_2012.txt').read_text(encoding='utf-8')
a = t.find('TABLE 7.'); b = t.find('TABLE 8.', a)
seg = t[a:b]
# strip HTML entities to unicode-ish
seg = seg.replace('&#8212;', '-').replace('&#182;', '').replace('&#167;', '').replace('&#8224;', '').replace('&nbsp;', ' ')
states = ['Alabama','Alaska','Arizona','California','Colorado','Connecticut','Florida','Georgia','Hawaii','Indiana','Iowa','Kansas','Kentucky','Louisiana','Maine','Maryland','Michigan','Minnesota','Missouri','Montana','Nebraska','New Hampshire','New Jersey','New Mexico','New York','North Carolina','Ohio','Oklahoma','Oregon','Pennsylvania','Rhode Island','South Carolina','Tennessee','Texas','Utah','Vermont','Washington','Wisconsin','Wyoming']
# Find each occurrence of a state followed by All cases
pat = re.compile(r'(' + '|'.join(re.escape(s) for s in states) + r')\s+All cases\s+(.*?)\s+State residents\s+(.*?)(?=(?:' + '|'.join(re.escape(s) for s in states) + r')\s+All cases|$)', re.S)
out = {}
for m in pat.finditer(seg):
    st = m.group(1)
    def parse_nums(s):
        # tokens like 832 (42.1) or - (-) ; return first 3 counts
        nums = []
        for x in re.findall(r'\b(\d{1,3}(?:,\d{3})*|0)\b', s):
            nums.append(int(x.replace(',', '')))
            if len(nums) == 3:
                break
        return nums
    allv = parse_nums(m.group(2))
    resv = parse_nums(m.group(3))
    if st in out:
        # continuation table may repeat header; merge only if new
        continue
    out[st] = {'all': allv, 'res': resv}
print('states parsed', len(out))
for s in states:
    if s in out:
        print(s, out[s])

# load WHC 2010 L03 and L01
AB = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round022_radar\_cache_r22\ables')
whc = {}
for ou in ['L01', 'L03']:
    j = json.loads((AB / f'state_{ou}_C_2010.json').read_text(encoding='utf-8'))
    whc[ou] = {s['Id']: s['Value'] for s in j['Series'] if s['Id'] is not None}
# map full state names to abbreviations
abbr = {'Alabama':'AL','Alaska':'AK','Arizona':'AZ','California':'CA','Colorado':'CO','Connecticut':'CT','Florida':'FL','Georgia':'GA','Hawaii':'HI','Indiana':'IN','Iowa':'IA','Kansas':'KS','Kentucky':'KY','Louisiana':'LA','Maine':'ME','Maryland':'MD','Michigan':'MI','Minnesota':'MN','Missouri':'MO','Montana':'MT','Nebraska':'NE','New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY','North Carolina':'NC','Ohio':'OH','Oklahoma':'OK','Oregon':'OR','Pennsylvania':'PA','Rhode Island':'RI','South Carolina':'SC','Tennessee':'TN','Texas':'TX','Utah':'UT','Vermont':'VT','Washington':'WA','Wisconsin':'WI','Wyoming':'WY'}
print('\nCompare 2010: MMWR all vs WHC L03, MMWR res vs WHC L01')
for s, v in out.items():
    code = abbr[s]
    print(f"{code} MMWR all={v['all']} res={v['res']} | WHC L03={whc['L03'].get(code)} L01={whc['L01'].get(code)}")
(Path(__file__).parent / '_cache' / 'mmwr2015_table7_parsed.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
