"""Gemini text and vision calls (free tier), with a model chain and retries.
Key: GEMINI_API_KEY, or a GEMINI_API_KEY= line in .env here or in C:/Thornbyte/katha-reels/.env (local only)."""
import base64, json, os, re, time, urllib.error, urllib.request
from pathlib import Path

API = 'https://generativelanguage.googleapis.com/v1beta'
MODELS = [m for m in os.environ.get('WRITER_MODELS', 'gemini-3.8-flash,gemini-flash-latest,gemini-3.7-flash,gemini-3.6-flash,gemini-flash-lite-latest').split(',') if m]
ROOT = Path(__file__).resolve().parent.parent


def key():
    if os.environ.get('GEMINI_API_KEY'): return os.environ['GEMINI_API_KEY']
    for p in (ROOT / '.env', Path('C:/Thornbyte/katha-reels/.env')):
        if p.exists():
            for ln in p.read_text(encoding='utf-8').splitlines():
                if ln.strip().startswith('GEMINI_API_KEY='): return ln.split('=', 1)[1].strip().strip('"')
    raise SystemExit('GEMINI_API_KEY missing')


def _call(parts, temperature, as_json=True):
    cfg = {'temperature': temperature}
    if as_json: cfg['responseMimeType'] = 'application/json'
    body = {'contents': [{'parts': parts}], 'generationConfig': cfg}
    last = None
    for rnd in range(3):                      # overloaded (503) or rate-limited: move to the next model at once, then go round again
        if rnd: time.sleep(30 * rnd)
        r = _round(body, as_json)
        if r[0] is not None: return r
        last = r[1]
    raise RuntimeError(f'gemini failed: {last}')


def _round(body, as_json):
    last = None
    for model in MODELS:
        for attempt in range(2):
            req = urllib.request.Request(f'{API}/models/{model}:generateContent?key={key()}', data=json.dumps(body).encode(),
                                         headers={'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(req, timeout=600) as r: res = json.load(r)
                txt = ''.join(p.get('text', '') for p in res['candidates'][0]['content']['parts'] if not p.get('thought'))
                if not as_json: return txt, model
                return json.loads(re.sub(r'^```(json)?|```$', '', txt.strip()).strip()), model
            except urllib.error.HTTPError as e:
                last = f'{model} {e.code} {e.read().decode()[:200]}'
                if e.code in (400, 404, 429, 500, 503): break      # next model straight away
                time.sleep(10)
            except json.JSONDecodeError as e:
                last = f'{model} bad JSON {e}'                     # ask again
            except Exception as e:
                last = f'{model} {e}'; time.sleep(5)
    return None, last


def text(prompt, temperature=0.8, as_json=True):
    return _call([{'text': prompt}], temperature, as_json)


def vision(prompt, image_bytes, mime='image/jpeg', temperature=0.2):
    return _call([{'inline_data': {'mime_type': mime, 'data': base64.b64encode(image_bytes).decode()}}, {'text': prompt}], temperature)
