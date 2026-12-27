"""Sky-leak measure (b-app-pixel): trail pixels (progress 0.5 and 0.95, walked + ahead + hiker) drawn over sky colours
(colours of the top 8 rows), per set at noon. Expect 0 everywhere.
usage (repo root): python prototypes/pixel/export/skyleak.py [peak ...]"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
WT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import trail as TR  # noqa: E402
want = set(sys.argv[1:])
total = 0
for d in sorted(os.listdir(WT + '/assets/pixel')):
    if not d.endswith('-set') or (want and d[:-4] not in want):
        continue
    sdir = f'{WT}/assets/pixel/{d}/noon'
    m = json.load(open(sdir + '/motion.json'))
    if not any(it.get('kind') == 'trail' or it.get('name') == 'trail' for it in m['stack']):
        print(f'{d:20s} no trail')
        continue
    base = TR.compose(sdir, m, 0)
    sky = np.unique(base[:8, :])
    out = []
    for pr in (0.5, 0.95):
        withp = TR.compose(sdir, m, 0, progress=pr)
        ch = base != withp
        leak = ch & np.isin(base, sky)
        total += int(leak.sum())
        out.append(f'p{pr}: trail px {int(ch.sum()):4d} over sky {int(leak.sum()):3d}')
    print(f'{d:20s}', ' | '.join(out))
print('SKY LEAK TOTAL', total)
