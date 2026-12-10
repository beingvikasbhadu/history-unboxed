"""One Hinglish documentary narrator (Gemini TTS, voice Fenrir — the katha-reels voice) reads the whole script in ONE request; faster-whisper aligns
the words and the audio is cut between lines at the quietest point. Writes voices/<id>.wav, voices/dur.json, voices/words.json.
Usage (library root): .venv/bin/python films/emu-war/tools/tts_gemini.py films/emu-war/lines.json films/emu-war/voices
Key: GEMINI_API_KEY, or the line GEMINI_API_KEY=... in C:/Thornbyte/katha-reels/.env. Free tier: 10 TTS requests a day per model.
The response is cached in voices/.cache/, so a rebuild with unchanged text makes no request."""
import sys, os, re, io, json, base64, hashlib, wave, difflib, time, urllib.request, urllib.error
import numpy as np, soundfile as sf

API = 'https://generativelanguage.googleapis.com/v1beta'
VOICE = os.environ.get('GEMINI_VOICE', 'Fenrir')
MODELS = [os.environ.get('GEMINI_TTS_MODEL', 'gemini-3.1-flash-tts-preview'), 'gemini-3.8-flash-tts', 'gemini-2.5-flash-preview-tts', 'gemini-2.5-pro-preview-tts']
DIRECTION = ("Narrate like the best Hinglish storyteller on Instagram telling a friend an unbelievable true story: warm, gripping and a little "
             "amused, with deadpan comic timing. Start with a hook, build suspense line by line, and before every punchline after the three dots "
             "hold a real beat, then land it dry (the words after '...' are the jokes: 'haar gayi', 'emu', 'bilkul', 'jam', 'na', 'emus ne'). "
             "Keep a brisk, lively pace with energy in the middle, slow down only for the numbers and the last line. "
             "Read the English words with a natural Indian accent. Do not add any words:")
SR = 24000


def key():
    if os.environ.get('GEMINI_API_KEY'): return os.environ['GEMINI_API_KEY']
    p = 'C:/Thornbyte/katha-reels/.env'
    for ln in open(p, encoding='utf-8').read().splitlines():
        if ln.strip().startswith('GEMINI_API_KEY='): return ln.split('=', 1)[1].strip().strip('"')
    sys.exit('GEMINI_API_KEY not found')


def call(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=300) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg = e.read()[:500].decode(errors='ignore')
            if e.code == 429 and 'per day' in msg: raise RuntimeError('daily limit: ' + msg[:200])
            if e.code in (429, 500, 503) and attempt < 4: time.sleep(20 * (attempt + 1)); continue
            raise RuntimeError(f'HTTP {e.code}: {msg[:300]}')


def speak(text, cache):
    h = hashlib.sha1(f'{VOICE}|{DIRECTION}|{text}'.encode()).hexdigest()[:16]
    os.makedirs(cache, exist_ok=True); cp = os.path.join(cache, f'gemini_{h}.wav')
    if os.path.exists(cp): a, sr = sf.read(cp, dtype='float32'); return a
    k = key(); err = None
    for m in MODELS:
        try:
            res = call(f'{API}/models/{m}:generateContent?key={k}', {'contents': [{'parts': [{'text': DIRECTION + '\n\n' + text}]}],
                       'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': VOICE}}}}})
            part = res['candidates'][0]['content']['parts'][0]['inlineData']; raw = base64.b64decode(part['data']); mime = part.get('mimeType', '')
            if raw[:4] == b'RIFF':
                with wave.open(io.BytesIO(raw)) as wf: sr = wf.getframerate(); pcm = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
            else: sr = int(re.search(r'rate=(\d+)', mime).group(1)); pcm = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
            a = np.interp(np.linspace(0, len(pcm) - 1, int(len(pcm) * SR / sr)), np.arange(len(pcm)), pcm).astype(np.float32)
            sf.write(cp, a, SR); print('model', m, 'voice', VOICE, f'{len(a) / SR:.1f}s'); return a
        except Exception as e: err = e; print(' ', m, 'failed:', str(e)[:120])
    sys.exit(f'all Gemini TTS models failed: {err}')


def norm(w): return re.sub(r'[^\u0900-\u097F]', '', w).replace('\u093c', '').replace('\u0901', '\u0902')


def main():
    args = sys.argv[1:]; start = 0.0
    if '--start' in args: i = args.index('--start'); start = float(args[i + 1]); del args[i:i + 2]   # drop a false start the model sometimes makes
    lines_p, out = args
    lines = json.load(open(lines_p, encoding='utf-8'))
    a = speak('\n'.join(L['text'] for L in lines), os.path.join(out, '.cache'))[int(start * SR):]
    from faster_whisper import WhisperModel
    wm = WhisperModel('small', device='cpu', compute_type='int8')
    a16 = np.interp(np.linspace(0, len(a) - 1, int(len(a) * 16000 / SR)), np.arange(len(a)), a).astype(np.float32)
    segs, _ = wm.transcribe(a16, language='hi', word_timestamps=True, beam_size=5)
    heard = [(w.word.strip(), w.start, w.end) for s in segs for w in s.words if w.word.strip()]
    sw = [(i, w) for i, L in enumerate(lines) for w in L['text'].split()]
    A, B = [norm(w) for _, w in sw], [norm(w) for w, _, _ in heard]
    times = [None] * len(sw); sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ('equal', 'replace') and j2 > j1:
            s0, s1 = heard[j1][1], heard[j2 - 1][2]
            for kk, ii in enumerate(range(i1, i2)): times[ii] = (s0 + (s1 - s0) * kk / (i2 - i1), s0 + (s1 - s0) * (kk + 1) / (i2 - i1))
    dur = len(a) / SR
    for ii in range(len(times)):
        if times[ii] is None:
            prv = next((times[j] for j in range(ii - 1, -1, -1) if times[j]), None); nxt = next((times[j] for j in range(ii + 1, len(times)) if times[j]), None)
            s0 = prv[1] if prv else 0.0; s1 = nxt[0] if nxt else dur; times[ii] = (s0, max(s0 + .05, s1))
    print(f'words matched {sum(b.size for b in sm.get_matching_blocks())}/{len(A)}')
    env = np.sqrt(np.convolve(a ** 2, np.ones(480) / 480, mode='same'))
    first = {i: min(t[0] for (li, _), t in zip(sw, times) if li == i) for i in range(len(lines))}
    last = {i: max(t[1] for (li, _), t in zip(sw, times) if li == i) for i in range(len(lines))}
    # Cut each boundary in the middle of the real pause (≥ 0.2 s below −40 dB) nearest the aligned estimate: Whisper's word ends can be early
    quiet = 20 * np.log10(env + 1e-9) < -40; gaps, j = [], 0
    while j < len(quiet):
        if quiet[j]:
            k = j
            while k < len(quiet) and quiet[k]: k += 1
            if k - j >= .2 * SR: gaps.append(((j + k) // 2, j, k))
            j = k
        else: j += 1
    cuts = [0]
    for i in range(len(lines) - 1):
        est = (last[i] + first[i + 1]) / 2 * SR
        near = [g for g in gaps if abs(g[0] - est) < SR and g[0] > cuts[-1]]
        cuts.append(min(near, key=lambda g: abs(g[0] - est))[0] if near else int(est))
    cuts.append(len(a))
    os.makedirs(out, exist_ok=True); durs, words = {}, {}
    for i, L in enumerate(lines):
        seg = a[cuts[i]:cuts[i + 1]]; nz = np.flatnonzero(np.abs(seg) > .01)
        # keep 50 ms before the first sound and 150 ms after the last (soft nasal endings like हूँ fall below the threshold), then fade
        lead = max(0, (nz[0] if len(nz) else 0) - int(.05 * SR)); end = min(len(seg), ((nz[-1] + 1) if len(nz) else len(seg)) + int(.15 * SR))
        seg = seg[lead:end].copy(); f = min(len(seg), int(.06 * SR)); seg[-f:] *= np.linspace(1, 0, f)
        off = (cuts[i] + lead) / SR
        sf.write(os.path.join(out, L['id'] + '.wav'), seg, SR)
        durs[L['id']] = round(len(seg) / SR, 3)
        words[L['id']] = [(w, round(max(0, t[0] - off), 3), round(max(0, t[1] - off), 3)) for (li, w), t in zip(sw, times) if li == i]
        print(f"{L['id']:4s} {durs[L['id']]:5.2f}s  {L['text']}")
    json.dump(durs, open(os.path.join(out, 'dur.json'), 'w', encoding='utf-8'), indent=1)
    json.dump(words, open(os.path.join(out, 'words.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
