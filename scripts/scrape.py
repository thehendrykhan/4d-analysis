"""Fetch West Malaysia 4D results (Da Ma Cai 1+3D, Magnum 4D, Sports Toto 4D) from 4dmoon.com
and merge them into data.json. Usage: python scripts/scrape.py [start YYYY-MM-DD] [end YYYY-MM-DD]
Without arguments it fetches every day after the last date in data.json up to today (Malaysia time)."""
import json, re, sys, time, os, urllib.request
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser

MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
DATA = os.path.join(os.path.dirname(__file__), '..', 'data.json')

class P(HTMLParser):
    def __init__(self):
        super().__init__(); self.depth = 0; self.blocks = []; self.cur = None; self.stack = []
    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            cls = (dict(attrs).get('class') or '').split()
            is_rtb = 'rtb' in cls
            self.stack.append(is_rtb)
            if is_rtb:
                if self.depth == 0: self.cur = []
                self.depth += 1
        if self.cur is not None and tag in ('td', 'th', 'tr', 'br', 'div', 'span'):
            self.cur.append(' ')
    def handle_endtag(self, tag):
        if tag == 'table' and self.stack:
            if self.stack.pop():
                self.depth -= 1
                if self.depth == 0: self.blocks.append(''.join(self.cur)); self.cur = None
        elif self.cur is not None and tag in ('td', 'th'):
            self.cur.append(' ')
    def handle_data(self, d):
        if self.cur is not None: self.cur.append(d)

def parse(html, want):
    p = P(); p.feed(html); out = {}
    for b in p.blocks:
        t = re.sub(r'\s+', ' ', b).strip()
        op = 'DMC' if t.startswith('Damacai 1+3D') else 'MAG' if re.match(r'Magnum 4D ?\(', t) else 'TOTO' if t.startswith('SportsToto 4D') else None
        if not op or op in out: continue
        m = re.search(r'\(\w{3}\)\s*(\d{2}-\w{3}-\d{4})\s*#(\S+)', t)
        if not m or m.group(1) != want: continue
        r = {'top': [], 'sp': [], 'co': []}; mode = 'top'
        for tok in t.split(' '):
            if tok.startswith('Special'): mode = 'sp'
            elif tok.startswith('Consolation'): mode = 'co'
            elif re.fullmatch(r'\d{4}', tok): r[mode].append(tok)
        if len(r['top']) == 3 and len(r['co']) == 10 and 7 <= len(r['sp']) <= 10:
            out[op] = {'n': m.group(2), 'p': r['top'], 's': r['sp'], 'c': r['co']}
    return out

def fetch(ds):
    req = urllib.request.Request('https://www.4dmoon.com/past-results/' + ds, headers={'User-Agent': 'Mozilla/5.0 (4d-analysis daily refresh)'})
    for a in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r: return r.read().decode('utf-8', 'replace')
        except Exception as e:
            print('retry', ds, e); time.sleep(3 * (a + 1))
    return None

def main():
    data = json.load(open(DATA)) if os.path.exists(DATA) else []
    have = {(x['d'], x['o']) for x in data}
    today = datetime.now(timezone(timedelta(hours=8))).date()
    args = [a for a in sys.argv[1:] if a.strip()]
    if len(args) >= 2: start, end = date.fromisoformat(args[0]), date.fromisoformat(args[1])
    else:
        last = max((x['d'] for x in data), default=str(today - timedelta(days=730)))
        start, end = date.fromisoformat(last) + timedelta(days=1), today
    added = 0; d = start
    while d <= end:
        ds = d.isoformat()
        html = fetch(ds)
        if html:
            res = parse(html, f'{d.day:02d}-{MON[d.month-1]}-{d.year}')
            for op, r in res.items():
                if (ds, op) not in have:
                    data.append({'d': ds, 'o': op, **r}); have.add((ds, op)); added += 1
            if res: print(ds, sorted(res))
        d += timedelta(days=1); time.sleep(0.4)
    data.sort(key=lambda x: (x['d'], x['o']))
    with open(DATA, 'w') as f:
        f.write('[\n' + ',\n'.join(json.dumps(x, separators=(',', ':')) for x in data) + '\n]\n')
    print('added', added, 'total', len(data))

if __name__ == '__main__': main()
