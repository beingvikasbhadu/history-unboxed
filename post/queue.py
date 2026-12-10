"""The posting queue (queue.json): which finished reel goes out in which slot of which day, and what happened to it.
  python post/queue.py add <date> <build_result.json> [...]   after the factory: file each built reel under its slot, mark topics used/failed
  python post/queue.py get <date> <slot>                      for the posting run: prints the episode id (GITHUB_OUTPUT id=, url=)
  python post/queue.py done <date> <slot> <status>            after posting"""
import json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QF, UF = ROOT / 'queue.json', ROOT / 'used.json'
load = lambda p: json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
save = lambda o, p: p.write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding='utf-8')
cmd = sys.argv[1]
q, used = load(QF), load(UF)
if cmd == 'add':
    date = sys.argv[2]
    for f in sys.argv[3:]:
        r = json.loads(Path(f).read_text(encoding='utf-8'))
        for tid, err in r.get('failed', {}).items(): used[tid] = f'failed {date}: {err[:120]}'
        if r.get('id'):
            post = load(ROOT / 'episodes' / r['id'] / 'post.json')
            q.setdefault(date, {})[r['slot']] = {'id': r['id'], 'url': post.get('url', ''), 'status': 'ready', 'built': time.strftime('%Y-%m-%d %H:%M')}
            used[r['id']] = f'{date} {r["slot"]}'
    save(q, QF); save(used, UF); print(json.dumps(q.get(date, {}), indent=1))
elif cmd == 'get':
    e = q.get(sys.argv[2], {}).get(sys.argv[3])
    if not e: print('nothing queued'); sys.exit(3)
    print(e['id'], e['url'])
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f: f.write(f"id={e['id']}\nurl={e['url']}\nstatus={e.get('status', '')}\n")
elif cmd == 'done':
    q[sys.argv[2]][sys.argv[3]]['status'] = sys.argv[4] + ' ' + time.strftime('%H:%M:%S'); save(q, QF)
