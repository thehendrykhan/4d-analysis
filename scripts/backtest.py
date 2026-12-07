"""Backtest the page's pattern-pick method. For every past draw (after a 6-month warm-up), build the two
picks using only results before that draw, then check whether either pick was drawn in any prize slot.
Writes backtest.json next to data.json. The scoring mirrors picks() in index.html."""
import json, os
from datetime import date
from collections import Counter, defaultdict

ROOT = os.path.join(os.path.dirname(__file__), '..')
D = json.load(open(os.path.join(ROOT, 'data.json')))

def addm(s, m):
    y, mo, d = map(int, s.split('-')); mo += m
    while mo <= 0: mo += 12; y -= 1
    while mo > 12: mo -= 12; y += 1
    return date(y, mo, min(d, 28)).isoformat()

def is_pair(n): return sorted(Counter(n).values()) == [1, 1, 2]

hits = defaultdict(list)  # op -> [(date, tier, num)] in date order
for r in sorted(D, key=lambda r: r['d']):
    for t, arr in (('1', r['p'][:1]), ('2', r['p'][1:2]), ('3', r['p'][2:3]), ('S', r['s']), ('C', r['c'])):
        for n in arr: hits[r['o']].append((r['d'], t, n))

def picks(H, wd):
    if not H: return []
    pos = [[0] * 10 for _ in range(4)]
    for _, _, n in H:
        for i, c in enumerate(n): pos[i][int(c)] += 1
    six = addm(H[-1][0], -6); tot = len(H); sc = {}
    for d, _, n in H:
        r = sc.setdefault(n, {'n': n, 't': 0, 'w': 0, 'r': 0, 'last': d})
        r['t'] += 1; r['w'] += (date.fromisoformat(d).isoweekday() % 7) == wd; r['r'] += d > six; r['last'] = max(r['last'], d)
    for r in sc.values():
        r['s'] = r['t'] + 2 * r['w'] + 1.5 * r['r'] + sum(pos[i][int(c)] / tot * 10 for i, c in enumerate(r['n']))
    L = sorted(sc.values(), key=lambda r: (-r['s'], [-ord(c) for c in r['last']]))
    pair = next((r for r in L if is_pair(r['n'])), L[0])
    other = next(r for r in L if sorted(r['n']) != sorted(pair['n']))
    return [pair['n'], other['n']]

out = {'ops': {}}; start = addm(min(r['d'] for r in D), 6); slots = 0; ndraw = 0
for op, H in hits.items():
    days = sorted({d for d, _, _ in H}); n = p = h = t = 0; wins = []
    for d in days:
        today = [x for x in H if x[0] == d]; slots += len(today); ndraw += 1
        if d < start: continue
        prior = [x for x in H if x[0] < d]
        pk = picks(prior, date.fromisoformat(d).isoweekday() % 7)
        nums = {x[2]: x[1] for x in today}
        n += 1; p += len(pk)
        for k in pk:
            if k in nums:
                h += 1; t += nums[k] in '123'; wins.append([d, k, nums[k]])
    out['ops'][op] = {'draws': n, 'picks': p, 'hits': h, 'top3': t, 'wins': wins}
out['from'] = start; out['to'] = max(r['d'] for r in D)
out['expected'] = slots / ndraw / 10000  # chance one random number is drawn in a given draw
with open(os.path.join(ROOT, 'backtest.json'), 'w') as f: json.dump(out, f, indent=1)
print(json.dumps({k: {x: v[x] for x in ('draws', 'picks', 'hits', 'top3')} for k, v in out['ops'].items()}), out['expected'])
