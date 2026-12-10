"""Make one History Unboxed episode end to end (format v1), from a topic in backlog.json to an Instagram-ready reel.

  python engine/make_episode.py <topic id> [--fps 60] [--workers 3] [--no-render] [--name <folder>]

Steps (each is skipped when its output already exists, so a failed run resumes where it stopped):
  1 source     the Wikipedia article (the only source of facts)                       -> article.json
  2 images     public-domain / CC0 / CC BY archive images from Commons                -> candidates.json
  3 vetting    Gemini looks at each: what it shows, gory or not, the key detail's box -> vision.json
  4 script     Gemini writes the story; the checker rejects invented numbers/quotes   -> script.json
  5 textures   the chosen images, downloaded and prepared                             -> assets/tex/, items.json
  6 voice      one Gemini TTS take, cut into lines with word timings                  -> voices/
  7 timeline   shots, marks, pauses, subtitles from the voice                         -> episode.js, timeline.json
  8 film       the generic light-table page, sound events, readability check, mix
  9 render     the picture (no burned-in subtitles: posting format v1), mux, IG encode -> reel_post.mp4, poster.jpg
 10 post text  caption with sources and credits, FACTS.md, CREDITS                    -> post.json
Needs: the lemo-opuscar library (LIB, default ../lemo-opuscar beside the repo) with its venv and Node; ffmpeg 7+; GEMINI_API_KEY."""
import io, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
from PIL import Image
import numpy as np

HERE = Path(__file__).resolve().parent; REPO = HERE.parent
sys.path.insert(0, str(HERE))
import commons, vision, wiki, writer, gemini

LIB = Path(os.environ.get('LIB') or REPO.parent / 'lemo-opuscar').resolve()
PY = sys.executable
MUSIC_CREDIT = 'Music: "Investigations" & "Waterford" by Kevin MacLeod (incompetech.com), CC BY 3.0'
SZ = '1080x1920'


def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def jload(p): return json.load(open(p, encoding='utf-8'))
def jsave(o, p): json.dump(o, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
def run(cmd, cwd=None, env=None):
    log('$', ' '.join(str(c) for c in cmd)[:200])
    subprocess.run([str(c) for c in cmd], cwd=cwd or LIB, check=True, env={**os.environ, 'PYTHONIOENCODING': 'utf-8', **(env or {})})


def topic(tid):
    for t in jload(REPO / 'backlog.json'):
        if t['id'] == tid: return t
    raise SystemExit(f'topic {tid} not in backlog.json')


def year(s):
    m = re.search(r'\b(1[0-9]{3}|20[0-2][0-9])\b', s or ''); return m.group(1) if m else ''


def tag_title(c, v):
    """a short catalogue caption for the table tag: the Commons title or object name, cleaned, in caps"""
    if v.get('catalog') and 4 <= len(v['catalog']) <= 40: return v['catalog'].upper()     # Gemini's catalogue title for the item
    t = c.get('object') or re.sub(r'\.(jpe?g|png|tiff?|webp)$', '', c['title'][5:], flags=re.I)
    t = re.sub(r'(?<=[a-z])(?=[A-Z])|(?<=[A-Za-z])(?=\d)|(?<=\d)(?=[A-Za-z])', ' ', t)          # BostonMolassesDisaster -> Boston Molasses Disaster
    t = re.sub(r'[_\-]+', ' ', t); t = re.sub(r'\(.*?\)|\bLOC\b.*$|\d{6,}', '', t); t = re.sub(r'\s+', ' ', t).strip(' ,.')
    if len(t) > 38 or len(t) < 4: t = (v.get('subject') or t)[:38]
    return t.upper()


def prep_texture(c, out):
    """download the image (Commons thumbnail ≤ 2400 px), flatten, gently level a small/weak print, resample small prints 2×"""
    im = vision.fetch(c['thumb'])
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA'); bg = Image.new('RGB', im.size, (236, 230, 214)); bg.paste(im, mask=im.split()[3]); im = bg
    im = im.convert('RGB')
    if max(im.size) > 2400: im.thumbnail((2400, 2400), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32); g = a.mean(2)
    lo, hi = np.percentile(g, 0.4), np.percentile(g, 99.6)
    if hi - lo < 200: a = np.clip((a - lo) / max(1, hi - lo) * 255, 0, 255); im = Image.fromarray(a.astype(np.uint8))
    up = 2 if max(im.size) < 1000 else 1
    if up > 1: im = im.resize((im.width * up, im.height * up), Image.LANCZOS)
    im.save(out, quality=92)
    return list(im.size)


def make(tid, fps=60, workers=3, render=True, name=None):
    t = topic(tid); D = REPO / 'episodes' / (name or tid); D.mkdir(parents=True, exist_ok=True); (D / 'assets' / 'tex').mkdir(parents=True, exist_ok=True)   # --name: build a fresh copy in another folder
    log('episode', tid, '-', t['article'])
    # 1 source
    if not (D / 'article.json').exists(): jsave(wiki.article(t['article']), D / 'article.json')
    art = jload(D / 'article.json')
    # 2 images
    if not (D / 'candidates.json').exists():
        jsave(commons.gather(categories=t.get('categories', []), queries=t.get('queries', []), article=t['article'])[:20], D / 'candidates.json')
    cands = jload(D / 'candidates.json')
    # 3 vetting
    vc = jload(D / 'vision.json') if (D / 'vision.json').exists() else {}
    for c in cands: vision.look(c, vc); jsave(vc, D / 'vision.json')
    ims = [{**c, **vc[c['title']]} for c in cands if c['title'] in vc and not vc[c['title']].get('graphic')]
    if len(ims) < 4: raise SystemExit(f'only {len(ims)} usable images: topic {tid} skipped')
    # 4 script
    if not (D / 'script.json').exists():
        sc = writer.write(art, [{'kind': i.get('kind', 'photo'), 'what': i.get('what', ''), 'date': year(i.get('date')) or i.get('date', '')[:20]} for i in ims])
        jsave({**sc, 'images': [i['title'] for i in ims]}, D / 'script.json')
    sc = jload(D / 'script.json'); ims = [next(i for i in ims if i['title'] == ti) for ti in sc['images']]
    # 5 textures for the images the script uses
    used = sorted({l['image'] for l in sc['lines']} | {sc['hero']})
    items = jload(D / 'items.json') if (D / 'items.json').exists() else {}
    for k in used:
        if str(k) in items: continue
        c = ims[k]; size = prep_texture(c, D / 'assets' / 'tex' / f'i{k}.jpg')
        b = c.get('box') or [150, 150, 850, 850]                         # [ymin, xmin, ymax, xmax] 0-1000
        box = [round(b[1] / 1000 * size[0]), round(b[0] / 1000 * size[1]), round(b[3] / 1000 * size[0]), round(b[2] / 1000 * size[1])]
        items[str(k)] = {'size': size, 'box': box, 'tag': tag_title(c, c), 'year': year(c.get('date')), 'title': c['title'], 'page': c['page'],
                         'licence': c['licence'], 'author': re.sub(r'\s+', ' ', c.get('author', ''))[:120], 'what': c.get('what', '')}
        jsave(items, D / 'items.json'); time.sleep(1)
    # 6 voice
    lines = []
    for i, l in enumerate(sc['lines']):
        k, subs = 0, []
        for p in l['phrases']: subs.append([p['en'], k]); k += len(p['hi'].split())
        lines.append({'id': f'L{i + 1}', 'text': ' '.join(p['hi'] for p in l['phrases']), 'subs': subs})
    jsave(lines, D / 'lines.json')
    if not (D / 'voices' / 'words.json').exists():
        import tts_gemini
        tts_gemini.speak('\n'.join(L['text'] for L in lines), str(D / 'voices' / '.cache'))
        run([PY, HERE / 'split.py', D], cwd=REPO)
    # 7 timeline
    run([PY, HERE / 'plan.py', D], cwd=REPO)
    # 8 film: page, events, readability, mix, subtitles
    for f in ('index.html', 'film.js'): shutil.copy(HERE / 'film' / f, D / f)
    if not (D / 'fonts').exists(): shutil.copytree(HERE / 'film' / 'fonts', D / 'fonts')
    run(['node', 'core/render/events.mjs', D, '--size', SZ])
    try: run(['node', 'core/render/readcheck.mjs', D, '--size', SZ])
    except subprocess.CalledProcessError: log('readcheck: some text is short on screen (see above); continuing')
    run([PY, HERE / 'mix.py', D], cwd=REPO, env={'LIB': str(LIB)})
    jsave(jload(D / 'cues.json'), D / 'out' / 'cues_srt.json')
    run([PY, 'core/render/srt.py', D / 'out' / 'cues_srt.json', D / 'subtitles_hinglish.srt'])
    write_texts(D, sc, art, items)
    if not render: log('stopped before the render (--no-render)'); return D
    # 9 render: posting format v1 = no burned-in subtitles
    run(['node', 'core/render/video.mjs', D, '--fps', fps, '--workers', workers, '--size', SZ, '--q', 'nosubs=1', '--out', D / 'out' / 'video.mp4'])
    run(['sh', 'core/render/mux.sh', D / 'out' / 'video.mp4', D / 'out' / 'mix.wav', D / 'out' / 'film.mp4', fps, 1])
    run(['ffmpeg', '-v', 'error', '-y', '-i', D / 'out' / 'film.mp4', '-c:v', 'libx264', '-preset', 'medium', '-b:v', '6M', '-maxrate', '8M', '-bufsize', '12M',
         '-g', str(2 * int(fps)), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', D / 'reel_post.mp4'])
    ep = jload(D / 'timeline.json')
    run(['node', 'core/render/still.mjs', D, str(round(ep['off'] + 3.5, 2)), '--size', SZ, '--q', 'nosubs=1', '--prefix', 'poster_', '--out', D / 'out'])
    shutil.copy(next((D / 'out').glob('poster_*.jpg')), D / 'poster.jpg')
    log('done:', D / 'reel_post.mp4')
    return D


def write_texts(D, sc, art, items):
    cc = sorted({i['author'] + ' (' + i['licence'] + ')' for i in items.values() if re.search(r'cc[- ]by', i['licence'], re.I)})
    tags = ' '.join('#' + re.sub(r'[^\w]', '', h.lstrip('#')) for h in sc.get('hashtags', [])[:12])
    cap = (sc.get('caption', '').strip() + '\n\n'
           + f'Source: Wikipedia, "{art["title"]}". Archive images: Wikimedia Commons (public domain' + (', and CC BY: ' + '; '.join(cc) if cc else '') + ').\n'
           + MUSIC_CREDIT + '\n\n' + tags)
    jsave({'id': D.name, 'title': sc['title'], 'video': str(D / 'reel_post.mp4'), 'caption': cap}, D / 'post.json')
    with open(D / 'FACTS.md', 'w', encoding='utf-8') as f:
        f.write(f'# Facts: {sc["title"].title()}\n\nSource: {art["url"]} (Wikipedia, read {time.strftime("%d %b %Y")}). Script model: {sc.get("model")}.\n'
                'Every number and quote on screen was checked against this article by engine/writer.py.\n\n| Claim | Source sentence |\n|---|---|\n')
        for x in sc.get('facts', []): f.write(f'| {x.get("claim", "").replace("|", "/")} | {x.get("source_sentence", "").replace("|", "/")} |\n')
    with open(D / 'CREDITS', 'w', encoding='utf-8') as f:
        f.write(f'{sc["title"]}: third-party material\n\nARCHIVE IMAGES (Wikimedia Commons)\n')
        for i in items.values(): f.write(f'- {i["title"][5:]}: {i["author"] or "unknown author"}; {i["licence"]}. {i["page"]}\n')
        f.write(f'\nMUSIC (CC BY 3.0, credit in the caption)\n- {MUSIC_CREDIT}\n\nVOICE\n- Google Gemini text-to-speech, voice "Fenrir" (synthetic).\n'
                '\nFONTS (SIL OFL 1.1)\n- IBM Plex Mono, Inter, Libre Caslon Text.\n\nSOUND EFFECTS\n- Synthesised in code.\n')


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    make(a[0], fps=int(opt('--fps', 60)), workers=int(opt('--workers', 3)), render='--no-render' not in a, name=opt('--name', None))
