"""Find usable archive images for a topic on Wikimedia Commons, with their licence checked from the file's own metadata.

Usable = public domain or CC0, or CC BY (attribution only; the credit goes in CREDITS and the caption). ShareAlike (CC BY-SA),
NonCommercial, NoDerivs, fair use and unknown licences are skipped. Images must be at least MIN_PX on the short side.
Usage: python engine/commons.py "Category:Emu War" ["Category:..."]   -> prints the usable files as JSON
"""
import json, re, sys, time, urllib.parse, urllib.request

API = 'https://commons.wikimedia.org/w/api.php'
UA = 'HistoryUnboxedBot/1.0 (documentary reels; https://github.com/beingvikasbhadu/history-unboxed)'
MIN_PX = 260
OK_LIC = re.compile(r'^(public domain|pd\b|pd-|cc0|cc[- ]by[- ]?\d|cc[- ]by$)', re.I)
BAD_LIC = re.compile(r'sa\b|share|nc\b|non-?commercial|nd\b|no-?deriv|fair use|copyrighted', re.I)


def get(params):
    params = {**params, 'format': 'json', 'formatversion': '2'}
    req = urllib.request.Request(API + '?' + urllib.parse.urlencode(params), headers={'User-Agent': UA})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())
        except Exception:
            if i == 3: raise
            time.sleep(3 * (i + 1))


def strip(html):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', str(html or ''))).strip()


def licence_ok(short):
    s = (short or '').strip()
    return bool(OK_LIC.search(s)) and not BAD_LIC.search(s)


def files_in(category, limit=60):
    """file titles in a category (one level, no subcategories)"""
    out, cont = [], {}
    while len(out) < limit:
        r = get({'action': 'query', 'list': 'categorymembers', 'cmtitle': category, 'cmtype': 'file', 'cmlimit': 50, **cont})
        out += [m['title'] for m in r['query']['categorymembers']]
        if 'continue' not in r: break
        cont = r['continue']
    return out[:limit]


def search(text, limit=30):
    r = get({'action': 'query', 'list': 'search', 'srsearch': text, 'srnamespace': 6, 'srlimit': limit})
    return [m['title'] for m in r['query']['search']]


def info(titles):
    """metadata for files: url, size, licence, author, date, description, credit"""
    res = []
    for i in range(0, len(titles), 40):
        r = get({'action': 'query', 'prop': 'imageinfo', 'titles': '|'.join(titles[i:i + 40]),
                 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': 2400})
        for p in r['query']['pages']:
            ii = (p.get('imageinfo') or [None])[0]
            if not ii: continue
            m = {k: strip(v.get('value')) for k, v in (ii.get('extmetadata') or {}).items()}
            res.append({
                'title': p['title'], 'page': ii.get('descriptionurl'), 'url': ii.get('url'), 'thumb': ii.get('thumburl') or ii.get('url'),
                'w': ii.get('width'), 'h': ii.get('height'), 'mime': ii.get('mime'),
                'licence': m.get('LicenseShortName', ''), 'licence_url': m.get('LicenseUrl', ''),
                'author': m.get('Artist', ''), 'credit': m.get('Credit', ''), 'date': m.get('DateTimeOriginal', '') or m.get('DateTime', ''),
                'description': m.get('ImageDescription', '')[:600], 'object': m.get('ObjectName', ''),
                'restrictions': m.get('Restrictions', ''),
            })
    return res


def usable(items):
    out = []
    for it in items:
        if it['mime'] not in ('image/jpeg', 'image/png', 'image/tiff', 'image/webp'): continue
        if min(it['w'] or 0, it['h'] or 0) < MIN_PX: continue
        if not licence_ok(it['licence']): continue
        if re.search(r'trademark|personality', it['restrictions'], re.I): continue
        out.append(it)
    return out


def subcats(category, limit=15):
    r = get({'action': 'query', 'list': 'categorymembers', 'cmtitle': category, 'cmtype': 'subcat', 'cmlimit': limit})
    return [m['title'] for m in r['query']['categorymembers']]


def article_images(title, lang='en'):
    """File: titles used in a Wikipedia article (the editors' own choice of pictures), and its Commons category (Wikidata P373)"""
    url = f'https://{lang}.wikipedia.org/w/api.php'
    q = {'action': 'query', 'titles': title, 'prop': 'images|pageprops', 'imlimit': 100, 'redirects': 1, 'format': 'json', 'formatversion': '2'}
    req = urllib.request.Request(url + '?' + urllib.parse.urlencode(q), headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=60) as r: p = json.loads(r.read())['query']['pages'][0]
    files = [i['title'] for i in p.get('images', []) if not re.search(r'\.svg$|icon|logo|flag of|symbol|commons-logo|wiktionary|edit-clear|question_book', i['title'], re.I)]
    cat = None
    qid = (p.get('pageprops') or {}).get('wikibase_item')
    if qid:
        req = urllib.request.Request(f'https://www.wikidata.org/wiki/Special:EntityData/{qid}.json', headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=60) as r: claims = json.loads(r.read())['entities'][qid]['claims']
        if 'P373' in claims: cat = 'Category:' + claims['P373'][0]['mainsnak']['datavalue']['value']
    return files, cat


def gather(categories=(), queries=(), limit=80, article=None):
    titles = []
    if article:
        files, cat = article_images(article)
        titles += files
        if cat: categories = [cat, *categories]
    for c in list(categories):
        c = c if c.startswith('Category:') else 'Category:' + c
        titles += files_in(c, limit)
        for sc in subcats(c)[:8]: titles += files_in(sc, 20)
    for q in queries: titles += search(q, 30)
    titles = list(dict.fromkeys(titles))[:limit]
    return usable(info(titles))


if __name__ == '__main__':
    res = gather(categories=sys.argv[1:])
    print(json.dumps(res, ensure_ascii=False, indent=1))
    print(f'{len(res)} usable', file=sys.stderr)
