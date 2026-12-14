#!/usr/bin/env python3
"""Skool slide images for the app.
  python3 tools/slides.py put DAY KEY N FILE   FILE = a DB doc JSON with a b64 field, or a PNG. Writes slides/DAY/KEY-N.png
  python3 tools/slides.py commit DAY           sets SL + slDay in data.json from slides/DAY (needs p5 and top), prunes old days
KEY is p5, tech or top. Run commit AFTER tools/section.py p4 so data.json forDay is DAY."""
import sys, os, json, base64, glob, shutil, re
a = sys.argv[1:]
if a and a[0] == 'put':
    day, key, n, f = a[1], a[2], a[3], a[4]
    assert key in ('p5', 'tech', 'top') and re.fullmatch(r'\d{4}-\d\d-\d\d', day)
    raw = open(f, 'rb').read()
    if raw[:8] != b'\x89PNG\r\n\x1a\n':
        d = json.loads(raw)
        raw = base64.b64decode(d['b64'])
    assert raw[:8] == b'\x89PNG\r\n\x1a\n', 'not a PNG'
    os.makedirs('slides/' + day, exist_ok=True)
    open('slides/%s/%s-%s.png' % (day, key, n), 'wb').write(raw)
    print('saved', key, n, len(raw))
elif a and a[0] == 'commit':
    day = a[1]
    d = json.load(open('data.json'))
    assert d['forDay'] == day, 'data.json forDay %s is not %s' % (d['forDay'], day)
    sl = {}
    for k in ('p5', 'tech', 'top'):
        fs = sorted(glob.glob('slides/%s/%s-*.png' % (day, k)), key=lambda p: int(re.findall(r'-(\d+)\.png', p)[0]))
        if k == 'p5':  # Jack 14 Dec: no P5 Shifts slide (slide 2)
            for f in fs:
                if f.endswith('-2.png'): os.remove(f)
            fs = [f for f in fs if not f.endswith('-2.png')]
        if fs: sl[k] = fs
    if not (sl.get('p5') and sl.get('top')):
        print('slides incomplete, SL not set:', {k: len(v) for k, v in sl.items()}); sys.exit(3)
    d['SL'] = sl; d['slDay'] = day
    json.dump(d, open('data.json', 'w'), separators=(',', ':'))
    days = sorted(x for x in os.listdir('slides') if re.fullmatch(r'\d{4}-\d\d-\d\d', x))
    for x in days[:-3]: shutil.rmtree('slides/' + x)
    print('SL set for', day, {k: len(v) for k, v in sl.items()})
else:
    print(__doc__); sys.exit(2)
