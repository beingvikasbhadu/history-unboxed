"""Look at each candidate archive image once (Gemini vision): what it shows, what kind of object it is, whether it is graphic
(dead bodies, gore, nudity: such images are never used), and the box around its most important detail (the crop corners close
on it and the loupe frames it). Results are cached per file in the episode folder."""
import io, json, time, urllib.request
from PIL import Image
import gemini
from commons import UA

PROMPT = """You are an archive picture researcher. Look at this image (a public-domain archive item: photo, document, map, drawing or painting).
Answer in JSON only:
{"what": "one plain English sentence: what it shows, concretely",
 "kind": "photo | portrait | document | map | art | newspaper",
 "graphic": true if it shows dead bodies, injuries, blood, gore, executions or nudity, else false,
 "readable_text": "any large printed title or headline you can read, else empty",
 "catalog": "a short archive catalogue title for this item, 2-6 English words, e.g. 'Wreckage on Commercial Street' or 'Boston Post front page'",
 "subject": "the single most important detail, 1-4 words (a face, a machine, a headline, a building)",
 "box": [ymin, xmin, ymax, xmax] of that detail, integers 0-1000 relative to the image}"""


def fetch(url, maxw=1600):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as r: data = r.read(); break
        except Exception:
            if i == 3: raise
            time.sleep(4 * (i + 1))
    im = Image.open(io.BytesIO(data)); im.load()
    return im


def look(item, cache):
    key = item['title']
    if key in cache: return cache[key]
    im = fetch(item['thumb']).convert('RGB'); im.thumbnail((1024, 1024))
    b = io.BytesIO(); im.save(b, 'JPEG', quality=85)
    try:
        res, _ = gemini.vision(PROMPT, b.getvalue())
        box = [max(0, min(1000, int(v))) for v in (res.get('box') or [150, 150, 850, 850])[:4]]
        if box[2] - box[0] < 40 or box[3] - box[1] < 40: box = [150, 150, 850, 850]
        res['box'] = box
    except Exception as e:
        res = {'what': item.get('description', '')[:200], 'kind': 'photo', 'graphic': False, 'subject': '', 'box': [150, 150, 850, 850], 'error': str(e)[:200]}
    cache[key] = res
    time.sleep(4)          # free tier: stay under the per-minute limit
    return res
