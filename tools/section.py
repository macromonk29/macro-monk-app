#!/usr/bin/env python3
"""Update one section of data.json from a nightly agent's database document.

Usage: python3 tools/section.py <p1|p2|p3|p4|ef|tech> < doc.json
The document is exactly what the agent wrote to the shared database
(p1/latest, p2/latest, p3/latest, p4/latest, ef/latest, tech/manual).
Run from the repo root. Rewrites data.json in place.
"""
import json, re, sys, os, datetime

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
path = os.path.join(root, 'data.json')
kind = sys.argv[1]
doc = json.load(sys.stdin)
d = json.load(open(path)) if os.path.exists(path) else {'v': 1}

def short(t, n=36):
    t = (t or '').strip().rstrip('.')
    if len(t) <= n: return t
    c = t[:n].rsplit(' ', 1)[0]
    return c.rstrip(',;:') + '...'

def conv(x): return x if x in ('HIGH', 'MODERATE', 'LOW') else 'LOW'

if kind == 'p2':
    d['session'] = doc['session']
    d['sessLabels'] = doc['sessionLabels']
    d['WL'] = [[w['tk'], 0, w['sessions'], w['flow'], ''] for w in doc['watchlist']]
    ccy = []
    for b in doc['blocks']:
        if not b.get('index'): continue
        m = re.search(r'crosses (\d+) up', b.get('note', ''))
        ccy.append([b['block'], b['index'], b['indexPct'], int(m.group(1)) if m else 0, b['bias']])
    ccy.sort(key=lambda r: -r[2])
    d['CCYF'] = ccy
elif kind == 'p3':
    cs = sorted(doc['currencies'], key=lambda c: c['rank'])
    d['CUR'] = [[c['ccy'], c['comp'], c['prevComp'], c['rank'], c['ef'], c['strength'], c['technical'], c['sentiment'], c['cot'], c['eco'], c['crowd'], c['surprise']] for c in cs]
elif kind == 'p1':
    d['P1C'] = [[c['ccy'], c['state'], short((c.get('evidence') or {}).get('price') or c.get('why'))] for c in doc['currencies']]
    order = ['US30', 'SP500', 'NAS100', 'UK100', 'GER30', 'EUSTX50', 'NIKKEI', 'HSI50', 'XAUUSD', 'XAGUSD']
    lean = doc.get('leans', {})
    d['P1L'] = [[k, 'NEUTRAL' if lean.get(k, 'NONE') in ('NONE', '') else lean[k]] for k in order]
    d['P1H'] = [[h['title'], h['impact']] for h in doc['headlines']]
    d['STORY'] = {k: (doc.get(k) or '') for k in ('synthesis', 'overnight', 'equities', 'metals', 'oil', 'politics')}
    d['STORY']['title'] = (doc.get('catalyst') or {}).get('title', '')
    nw = doc.get('news') or {}
    d['NEWS'] = {'day': nw.get('day', ''), 'failed': bool(nw.get('failed')), 'holidays': nw.get('holidays') or [],
                 'events': [[e.get('bkk', ''), e.get('ccy', ''), e.get('event', ''), e.get('forecast', ''), e.get('previous', '')] for e in (nw.get('events') or [])]}
elif kind == 'p4':
    def rd(r):
        t = r.get('txt', {})
        return (re.sub(r'^P2: ', '', t.get('p2', '')) + ' ' + re.sub(r'^P3: ', '', t.get('p3', ''))).strip()
    d['P4'] = [[r['tk'], r['dir'], conv(r['conv']), r['votes'], rd(r)] for r in doc['core']]
    d['P4X'] = [[r['tk'], r['dir'], conv(r['conv']), r['votes'], rd(r)] for r in doc.get('ext', [])]
    d['forDay'] = doc['date']
elif kind == 'ef':
    e = {}
    for k, v in doc['core'].items(): e[k] = [v['bias'], v['overall'], v['tech'], v['sent'], v['eco']]
    for v in doc.get('extended', []): e[v['pair']] = [v['bias'], v['overall'], v['tech'], v['sent'], v['eco']]
    d['EFB'] = e
elif kind == 'tech':
    d['TECH'] = {i['tk']: [i['daily'], i['mom'], 1 if i.get('aligned') else 0] for i in doc['instruments']}
else:
    sys.exit('unknown section ' + kind)

d['v'] = 1
d['at'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
json.dump(d, open(path, 'w'), separators=(',', ':'), ensure_ascii=False)
print('data.json updated:', kind)
