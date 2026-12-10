"""Hindi speech check (core/tts/asr_check.py compares non-CJK languages by Latin words only, so Devanagari would always pass).
Usage (from the library root): .venv/bin/python films/emu-war/tools/asr_hi.py films/emu-war/lines.json films/emu-war/voices [--threshold 0.85] [--model small]
Transcribes each <id>.wav with faster-whisper (language hi) and compares by Devanagari character similarity after normalisation
(punctuation, spaces, nukta and chandrabindu/anusvara variants removed). An "asr" field in a line overrides the expected text.
Writes asr_words.json (word timings as Whisper heard them). Exit 0 all pass, 1 some differ."""
import sys, os, re, json, argparse, unicodedata, difflib
import numpy as np, soundfile as sf, soxr


def norm(s):
    s = unicodedata.normalize('NFC', s)
    s = s.replace('़', '')                 # nukta
    s = s.replace('ँ', 'ं')           # chandrabindu → anusvara
    s = re.sub(r'[^ऀ-ॿ]', '', s)      # Devanagari only
    s = s.replace('।', '').replace('॥', '')   # danda
    return s


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('lines'); ap.add_argument('voices')
    ap.add_argument('--threshold', type=float, default=.72)   # Whisper-small spells Hindi loosely (ऋ→रि, ढ़→द, aspirates): .72 still fails a wrong or missing word
    ap.add_argument('--model', default=os.environ.get('WHISPER_MODEL', 'small'))
    a = ap.parse_args()
    from faster_whisper import WhisperModel
    m = WhisperModel(a.model, device='cpu', compute_type='int8')
    lines = json.load(open(a.lines, encoding='utf-8')); bad = 0; words = {}
    for L in lines:
        y, sr = sf.read(os.path.join(a.voices, L['id'] + '.wav'))
        if y.ndim > 1: y = y.mean(1)
        y = soxr.resample(y, sr, 16000, quality='HQ'); pad = np.zeros(int(.6 * 16000))
        segs, _ = m.transcribe(np.concatenate([pad, y, pad]).astype(np.float32), beam_size=5, language='hi', word_timestamps=True)
        segs = list(segs); got = ' '.join(s.text.strip() for s in segs)
        words[L['id']] = [(w.word.strip(), round(w.start - .6, 3), round(w.end - .6, 3)) for s in segs for w in s.words]
        want = L.get('asr', L['text'])
        r = difflib.SequenceMatcher(None, norm(want), norm(got)).ratio()
        if r < a.threshold:
            # Whisper sometimes drops a whole clause of a short Hindi line: transcribe the two halves, split at the longest pause
            hop = 800; e = np.array([np.sqrt((y[i:i + hop] ** 2).mean()) for i in range(0, len(y) - hop, hop)])
            lo, hi = int(len(e) * .3), int(len(e) * .7); k = lo + int(np.argmin(e[lo:hi])); cut = k * hop + hop // 2
            parts = []
            for part in (y[:cut], y[cut:]):
                s2, _ = m.transcribe(np.concatenate([pad, part, pad]).astype(np.float32), beam_size=5, language='hi', condition_on_previous_text=False)
                parts.append(' '.join(s.text.strip() for s in s2))
            got2 = ' '.join(parts); r2 = difflib.SequenceMatcher(None, norm(want), norm(got2)).ratio()
            if r2 > r: r, got = r2, got2 + '  [halves]'
        ok = r >= a.threshold; bad += not ok
        print(('OK  ' if ok else 'DIFF'), L['id'], f'{r:.3f}', '|', want, '→', got)
    json.dump(words, open(os.path.join(a.voices, 'asr_words.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('mismatches:', bad, f'(lang=hi, model={a.model}, threshold={a.threshold})')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
