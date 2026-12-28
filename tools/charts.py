#!/usr/bin/env python3
"""Put captured TradingView chart images into the app (Technicals section).

Usage: python3 tools/charts.py <YYYY-MM-DD> <captures_dir> TK1 TK2 ...
  captures_dir holds <TK>-daily.png and <TK>-4h.png (chart-pane crops, 1.5x device pixels).
Writes charts/<day>/<TK>-1D.jpg and <TK>-4H.jpg and sets data.json CH[TK] = [1D, 4H].
CH is rebuilt from ONLY the tickers given (stale instruments are dropped), chDay = <day>.
The app shows CH only when chDay == forDay, so yesterday's charts are never shown under today.
Run from the repo root; then tools/push.sh (add charts/ first: git add charts).
"""
import json, os, sys
from PIL import Image
JPEG_QUALITY = 90   # framing/zoom lives in the capture step, not here
day, src, tks = sys.argv[1], sys.argv[2], sys.argv[3:]
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(root, 'charts', day); os.makedirs(out, exist_ok=True)
d = json.load(open(os.path.join(root, 'data.json')))
ch = {}
for tk in tks:
    pair = []
    for tf, name in (('daily', '1D'), ('4h', '4H')):
        im = Image.open(os.path.join(src, '%s-%s.png' % (tk, tf))).convert('RGB')
        rel = 'charts/%s/%s-%s.jpg' % (day, tk, name)
        im.save(os.path.join(root, rel), 'JPEG', quality=JPEG_QUALITY, optimize=True)
        pair.append(rel)
    ch[tk] = pair
d['CH'] = ch; d['chDay'] = day
json.dump(d, open(os.path.join(root, 'data.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
print('CH set for', ', '.join(tks), 'chDay', day)
