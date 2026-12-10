"""Cut the one-take narration (voices/.cache/gemini_*.wav, made by tts_gemini.py) into lines, with word timings.
Whisper (small, Hindi) transcribes the whole take with word timestamps (cached in voices/take_words.json); script words are aligned
to heard words by a loose sound skeleton (Whisper spells loan words its own way: एमू → इमु, दो → तो, मशीन गन → मशींगन) with a
Needleman–Wunsch alignment; each line boundary is cut in the longest real pause (≥ 0.18 s under −40 dB) between the last word of one
line and the first word of the next. Writes voices/<id>.wav, voices/dur.json, voices/words.json ([word, start, end] per line).
Usage: python engine/split.py <episode dir>"""
import os, re, sys, json, glob, difflib, unicodedata
import numpy as np, soundfile as sf

D = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()   # the episode folder
V = os.path.join(D, 'voices')
lines = json.load(open(os.path.join(D, 'lines.json'), encoding='utf-8'))
take = sorted([f for f in glob.glob(os.path.join(V, '.cache', 'gemini_*.wav')) if '.tmp' not in f], key=os.path.getmtime)[-1]
TEMPO = 1.07                        # the take is a touch slow: each cut line is sped up (ffmpeg atempo, pitch kept), word times scaled
a, SR = sf.read(take, dtype='float32')
if a.ndim > 1: a = a.mean(1)

tw = os.path.join(V, 'take_words.json')
if not os.path.exists(tw) or os.path.getmtime(tw) < os.path.getmtime(take):
    import soxr
    from faster_whisper import WhisperModel
    m = WhisperModel('small', device='cpu', compute_type='int8')
    a16 = soxr.resample(a, SR, 16000).astype(np.float32)
    def tr(x, off=0.0):
        segs, _ = m.transcribe(x, language='hi', word_timestamps=True, beam_size=5, condition_on_previous_text=False)   # carry-over context made Whisper skip 8 s once
        return [(w.word.strip(), round(w.start + off, 2), round(w.end + off, 2)) for s in segs for w in s.words]
    hw = tr(a16)
    # Whisper sometimes drops a stretch of speech (16 s once). Find holes > 2.5 s where the audio is not quiet, transcribe each alone
    edges = [0.0] + [x for w in hw for x in (w[1], w[2])] + [len(a16) / 16000]
    for g0, g1 in [(edges[i], edges[i + 1]) for i in range(0, len(edges) - 1, 2)]:
        if g1 - g0 < 2.5: continue
        seg = a16[int(g0 * 16000):int(g1 * 16000)]
        if 20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9) < -38: continue      # a real silence
        extra = tr(seg, g0); print(f'Whisper skipped {g0:.1f}-{g1:.1f}s: re-heard {len(extra)} words')
        hw = sorted(hw + extra, key=lambda w: w[1])
    json.dump(hw, open(tw, 'w', encoding='utf-8'), ensure_ascii=False)
heard = json.load(open(tw, encoding='utf-8'))

# a loose sound skeleton: consonants by place of articulation, aspiration and voicing merged, vowels and marks dropped
GROUPS = ['कखगघ', 'चछजझ', 'टठडढतथदध', 'पफबभ', 'मनणङञं', 'य', 'रड़ढ़', 'लळ', 'वब', 'शषस', 'ह', 'क़ख़ग़ज़फ़']
CMAP = {ch: str(i) for i, g in enumerate(GROUPS) for ch in g}
def skel(wd):
    wd = unicodedata.normalize('NFC', wd).replace('़', '')
    s = ''.join(CMAP.get(ch, '') for ch in wd)
    return s or 'V'                     # a word of vowels only (एमू, ये, और) still counts as something
def sim(x, y): return difflib.SequenceMatcher(None, skel(x), skel(y)).ratio()

sw = [(i, w) for i, L in enumerate(lines) for w in L['text'].split()]
A, B = [w for _, w in sw], [h[0] for h in heard]
n, m = len(A), len(B); GAP = -0.45
sc = np.zeros((n + 1, m + 1)); bt = np.zeros((n + 1, m + 1), int)
sc[1:, 0] = GAP * np.arange(1, n + 1); sc[0, 1:] = GAP * np.arange(1, m + 1); bt[1:, 0] = 1; bt[0, 1:] = 2
for i in range(1, n + 1):
    for j in range(1, m + 1):
        opts = (sc[i - 1, j - 1] + (sim(A[i - 1], B[j - 1]) * 2 - 0.8), sc[i - 1, j] + GAP, sc[i, j - 1] + GAP)
        k = int(np.argmax(opts)); sc[i, j] = opts[k]; bt[i, j] = k
pair = [None] * n; i, j = n, m
while i > 0 and j > 0:
    if bt[i, j] == 0: pair[i - 1] = j - 1; i -= 1; j -= 1
    elif bt[i, j] == 1: i -= 1
    else: j -= 1
# a script word that got no partner (Whisper merged it into a neighbour) takes its time between its neighbours
st = [heard[p][1] if p is not None else None for p in pair]
en = [heard[p][2] if p is not None else None for p in pair]
for k in range(n):
    if st[k] is None:
        prv = next((en[q] for q in range(k - 1, -1, -1) if en[q] is not None), 0.0)
        nxt = next((st[q] for q in range(k + 1, n) if st[q] is not None), len(a) / SR)
        st[k], en[k] = prv, max(prv + .05, nxt)
print(f'aligned {sum(p is not None for p in pair)}/{n} script words')

env = np.sqrt(np.convolve(a ** 2, np.ones(480) / 480, mode='same')); quiet = 20 * np.log10(env + 1e-9) < -40
gaps, j = [], 0
while j < len(quiet):
    if quiet[j]:
        k = j
        while k < len(quiet) and quiet[k]: k += 1
        if k - j >= .18 * SR: gaps.append((j / SR, k / SR))
        j = k
    else: j += 1
# Whisper often starts a word at the start of the silence before it (a held beat before a punchline): move such a start to the
# end of the silence, so beats anchored to the word land when it is heard
for k in range(n):
    inside = [g for g in gaps if st[k] - .05 <= g[0] and g[1] < en[k] - .1]
    if inside: st[k] = max(g[1] for g in inside)
first = {i: min(st[k] for k, (li, _) in enumerate(sw) if li == i) for i in range(len(lines))}
last = {i: max(max(st[k] + .12, en[k] - .3) for k, (li, _) in enumerate(sw) if li == i) - .12 for i in range(len(lines))}
cuts = [0.0]
for i in range(len(lines) - 1):
    lo, hi = last[i] + .12, first[i + 1] + .35
    cand = [g for g in gaps if lo < (g[0] + g[1]) / 2 < hi]
    if not cand:   # the narrator ran the lines together: cut at the quietest 20 ms around the boundary
        a0, a1 = int(max(0, min(lo, hi) - .25) * SR), int(min(len(a) / SR, max(lo, hi) + .25) * SR)
        k = a0 + int(np.argmin(env[a0:a1])) if a1 > a0 else int(lo * SR)
        print(f'no pause between {lines[i]["id"]} and {lines[i + 1]["id"]}: cut at the quietest point {k / SR:.2f}s')
        cuts.append(k / SR); continue
    g = max(cand, key=lambda g: g[1] - g[0]); cuts.append((g[0] + g[1]) / 2)
cuts.append(len(a) / SR)

durs, words = {}, {}
for i, L in enumerate(lines):
    seg = a[int(cuts[i] * SR):int(cuts[i + 1] * SR)]; nz = np.flatnonzero(np.abs(seg) > .01)
    lead = max(0, (nz[0] if len(nz) else 0) - int(.05 * SR)); end = min(len(seg), ((nz[-1] + 1) if len(nz) else len(seg)) + int(.15 * SR))
    seg = seg[lead:end].copy(); f = min(len(seg), int(.06 * SR)); seg[-f:] *= np.linspace(1, 0, f)
    off = cuts[i] + lead / SR
    out = os.path.join(V, L['id'] + '.wav'); sf.write(out, seg, SR)
    if TEMPO != 1:
        import subprocess
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-af', f'atempo={TEMPO}', out + '.tmp.wav'], check=True)
        os.replace(out + '.tmp.wav', out); seg, _ = sf.read(out, dtype='float32')
    durs[L['id']] = round(len(seg) / SR, 3)
    words[L['id']] = [(w, round(max(0, st[k] - off) / TEMPO, 3), round(max(0, en[k] - off) / TEMPO, 3)) for k, (li, w) in enumerate(sw) if li == i]
    print(f"{L['id']:4s} {cuts[i]:6.2f}–{cuts[i + 1]:6.2f}  {durs[L['id']]:5.2f}s  " + ' '.join(f'{w}@{s:.2f}' for w, s, e in words[L['id']][:6]) + ' …')
bad = [k for k, v in durs.items() if v < 0.6]
if bad: raise SystemExit(f'the cut went wrong: lines {bad} are (almost) empty; check voices/take_words.json against lines.json')
json.dump(durs, open(os.path.join(V, 'dur.json'), 'w', encoding='utf-8'), indent=1)
json.dump(words, open(os.path.join(V, 'words.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
