"""Choose the topics for a day's four slots (09:00, 11:00, 18:00, 21:00 IST) from backlog.json, skipping used and failed ones.
Each slot gets a first choice and two spares (all different), in case a topic has too few images or its script fails the checks.
Usage: python post/pick.py [YYYY-MM-DD] [--topics a,b,c,d]  -> prints the build matrix as JSON and writes it to GITHUB_OUTPUT"""
import datetime as dt, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLOTS = ['09:00', '11:00', '18:00', '21:00']
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
a = sys.argv[1:]
date = next((x for x in a if x[:2] == '20'), dt.datetime.now(IST).strftime('%Y-%m-%d'))
forced = a[a.index('--topics') + 1].split(',') if '--topics' in a else []
backlog = [t['id'] for t in json.loads((ROOT / 'backlog.json').read_text(encoding='utf-8'))]
used = json.loads((ROOT / 'used.json').read_text(encoding='utf-8')) if (ROOT / 'used.json').exists() else {}
queue = json.loads((ROOT / 'queue.json').read_text(encoding='utf-8')) if (ROOT / 'queue.json').exists() else {}
taken = {e['id'] for d in queue.values() for e in d.values()}
free = [t for t in backlog if t not in used and t not in taken and t not in forced]
slots = [s for s in SLOTS if s not in queue.get(date, {})]          # slots already filled for that day are not built again
if len(free) < len(slots) * 3: print(f'WARNING: only {len(free)} unused topics left in backlog.json: add more', file=sys.stderr)
matrix = []
for i, s in enumerate(slots):
    first = forced[i] if i < len(forced) else (free.pop(0) if free else None)
    if not first: break
    spares = [free.pop(0) for _ in range(2) if free]
    matrix.append({'slot': s, 'topics': ','.join([first] + spares)})
out = json.dumps({'include': matrix})
print(date, out)
if os.environ.get('GITHUB_OUTPUT'):
    with open(os.environ['GITHUB_OUTPUT'], 'a') as f: f.write(f'matrix={out}\ndate={date}\ncount={len(matrix)}\n')
