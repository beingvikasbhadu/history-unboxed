"""Build one slot's reel: try the first topic, then the spares. Gemini being overloaded (503/429) is waited out (up to ~1 h)
rather than treated as a bad topic; a topic that fails for its own reasons (too few images, script fails the checks) is marked
failed and the next one is tried. Writes the result to build_result.json: {"slot", "id"} or {"slot", "error"}.
Usage: python post/factory_build.py <slot HH:MM> <topic,topic,topic> [--fps 60] [--workers 3]"""
import json, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
slot, topics = sys.argv[1], sys.argv[2].split(',')
extra = sys.argv[3:]
result = {'slot': slot, 'failed': {}}
for tid in topics:
    for attempt in range(5):
        r = subprocess.run([sys.executable, '-u', str(ROOT / 'engine' / 'make_episode.py'), tid, *extra], capture_output=True, text=True, encoding='utf-8', errors='replace')
        out = (r.stdout or '') + (r.stderr or '')
        print(out[-6000:], flush=True)
        if r.returncode == 0 and (ROOT / 'episodes' / tid / 'reel_post.mp4').exists():
            result['id'] = tid; break
        busy = any(k in out for k in ('503', 'UNAVAILABLE', 'high demand', '429', 'RESOURCE_EXHAUSTED', 'gemini failed', 'all Gemini TTS models failed'))
        if busy and attempt < 4:
            print(f'Gemini busy: waiting 12 min before trying {tid} again ({attempt + 1}/4)', flush=True); time.sleep(720); continue
        result['failed'][tid] = out.strip().splitlines()[-1][:300] if out.strip() else f'exit {r.returncode}'
        break
    if 'id' in result: break
(ROOT / 'build_result.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False))
sys.exit(0 if 'id' in result else 1)
