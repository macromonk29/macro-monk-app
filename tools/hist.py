#!/usr/bin/env python3
"""Add TH (last 5 trading days of daily bias + 4H momentum per instrument) to data.json.
Usage: python3 tools/hist.py <folder of tech docs as .json>
Each file is a stored tech doc (instruments, forDay, at). Per forDay the doc with the latest 'at' wins.
TH = {"days": [5 forDay strings, oldest->newest, last = data.forDay], "r": {TK: [[daily, 4H] x5]}}"""
import json, sys, glob, os
folder = sys.argv[1]
d = json.load(open('data.json'))
best = {}
for f in glob.glob(os.path.join(folder, '*.json')):
    try: x = json.load(open(f))
    except Exception: continue
    x = x.get('data', x)
    fd, ins = x.get('forDay'), x.get('instruments')
    if not fd or not ins or len(ins) < 15: continue
    if fd > d['forDay']: continue
    if fd not in best or (x.get('at') or '') > (best[fd].get('at') or ''): best[fd] = x
days = sorted(best)[-5:]
if not days or days[-1] != d['forDay']:
    sys.exit('no tech doc for forDay ' + d['forDay'] + ': TH not changed')
r = {}
for tk in set(i['tk'] for fd in days for i in best[fd]['instruments']):
    row = []
    for fd in days:
        m = next((i for i in best[fd]['instruments'] if i['tk'] == tk), None)
        row.append([(m or {}).get('daily', 'UNCLEAR'), (m or {}).get('mom', 'UNCLEAR')])
    r[tk] = row
d['TH'] = {'days': days, 'r': r}
json.dump(d, open('data.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print('data.json updated: TH', days)
