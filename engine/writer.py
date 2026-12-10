"""Write one episode script from a Wikipedia article and a set of vetted archive images (Gemini), then check it strictly.

Format v1 storytelling (VERSIONS.md): a hook that states the paradox, the people and the stakes, three escalating
failures or surprises, one real quote, the numbers, a twist ending. Hinglish narration in Devanagari (for the voice)
with Roman-script subtitles phrase by phrase.

The checker rejects a script (and the writer gets its errors back, up to 3 tries) when: a number on screen or in a subtitle
is not in the article; a quote is not word for word in the article; an image index is unknown; the shape is off
(lines, words, marks). Only what passes is filmed."""
import json, re
import gemini

SHAPE = dict(lines=(9, 13), words=(140, 240), readings=(2, 4), stamps=(1, 3), quotes=(0, 1), images=(3, 12))

PROMPT = """You write scripts for "History Unboxed" (Instagram @history_.unboxed): 75-95 second vertical documentary reels about
hidden, true, surprising stories from history, narrated in natural spoken HINGLISH (Hindi with everyday English words) by one
storyteller, like a friend telling an unbelievable true story. The picture is real archive images on a light table with a
magnifying loupe; numbers, labels, stamps and one quote appear on screen.

STORY SHAPE (follow it):
1. HOOK (line 1): the paradox or the most surprising true fact, in one or two short sentences. No greetings, no "aaj hum".
2. REVEAL (line 2): a short question and its answer, with a beat ("..." before the punch).
3. PEOPLE AND STAKES: who, where, when, and why it mattered to them.
4. THREE ESCALATING TURNS: three failures, surprises or twists, each bigger than the last. Use "..." before each punchline.
5. ONE REAL QUOTE from someone at the time, only if the article contains a quote word for word (else no quote).
6. THE NUMBERS: the hard figures that show the scale.
7. TWIST ENDING: what happened after, an ironic or surprising last fact, and a punchy final line.

LANGUAGE: casual spoken Hinglish, the way young Indians talk on Instagram: everyday Hindi grammar with plenty of English words
(army, machine gun, tank, report, minister, record, scene). NEVER formal or literary Hindi (no वर्णन, दृश्य, अभियान, दुर्घटना, तत्पश्चात,
उपरांत): say "scene", "accident", "kaam", "baad mein" instead. The "en" subtitle is the SAME Hinglish sentence in Roman letters,
never an English translation. Example lines from an approved episode (the Emu War), copy this voice:
  hi: "उन्नीस सौ बत्तीस। ऑस्ट्रेलिया की आर्मी, मशीन गन्स लेकर जंग पर उतरी... और हार गई।"  en: "1932. Australia ki army, machine guns lekar jung par utri... aur haar gayi."
  hi: "दुश्मन कौन था? ये... एमू।"  en: "Dushman kaun tha? Yeh... emu."
  hi: "तो मेजर ने गन, ट्रक पर लगा दी। पर ट्रक, एमूज़ को पकड़ ही नहीं पाया।"  en: "To Major ne gun, truck par laga di. Par truck, emus ko pakad hi nahi paaya."
  hi: "पुराने सोल्जर्स ने, पुराना तरीका चुना। ... और मिनिस्टर बोले... बिल्कुल!"  en: "Purane soldiers ne, purana tareeka chuna. ... Aur minister bole... bilkul!"

RULES:
- Use ONLY facts stated in the SOURCE ARTICLE below. Every number you use (dates, counts, money, distances) must appear in the
  article exactly. Do not invent names, quotes, numbers or events. If unsure, leave it out.
- 9 to 13 lines; 165 to 235 Devanagari words in total (about 80-90 seconds of speech).
- Each line is a list of short phrases. Each phrase has "hi" (Devanagari, for the voice; write English words in Devanagari the
  way Indians say them, e.g. आर्मी, मशीन गन; write numbers as words, e.g. उन्नीस सौ उन्नीस) and "en" (the same phrase as a
  Roman-script Hinglish subtitle, with numbers as digits, e.g. "1919 mein Boston ki ek tank,"). 3-9 words per phrase.
- Every line shows ONE image ("image": its index from the IMAGES list) and a "shot": "dive" (a loupe lands and pushes in on the
  image's key detail) or "hold" (the camera holds the whole image; use for portraits, documents, maps). Use 5 to 9 different
  images; the same image may serve two lines in a row. Never use an image whose description does not fit the line.
- "label" (optional, on a "hold" shot of a portrait or a named object): {"title": "Name or object", "sub": "role or date"}.
- "marks" put things on screen, each attached to the phrase (index) where it appears:
  {"phrase": i, "type": "reading", "label": "SHORT CAPS LABEL", "value": "digits as in the article, e.g. 2,300,000 or 21", "unit": "SHORT CAPS UNIT", "source": "short source, e.g. Boston Globe, 1919"}
  {"phrase": i, "type": "note", "small": "CAPS CONTEXT, e.g. BOSTON · 15 JAN 1919", "big": "3-5 English words"}
  {"phrase": i, "type": "stamp", "text": "1-3 CAPS WORDS, a verdict on a punchline, e.g. TANK BURST"}
  {"phrase": i, "type": "quote", "lines": ["the exact English words, split into 3-5 short lines"], "who": "NAME · ROLE", "source": "where it was said or printed"}
  2-4 readings, 1-3 stamps, at most 1 quote, notes as needed; at most one mark per phrase and at most two per line.
- "beat": true on a line that ends in a punchline (a short silence follows).
- The last line ends the story with a punch; never ask to like or follow.

Also give:
- "title": the episode title in English CAPS, 2-5 words (e.g. "THE GREAT MOLASSES FLOOD"),
- "place_year": "PLACE, COUNTRY · YEAR" in CAPS,
- "hero": the index of the most striking image (the film opens and ends on it),
- "caption": an Instagram caption in Hinglish (Roman script): 2-3 short lines with a hook, no hashtags,
- "hashtags": 8-12 hashtags without #,
- "facts": every factual claim in the script, each {"claim": "...", "source_sentence": "the sentence from the article that states it, copied exactly"}.

OUTPUT: one JSON object: {"title", "place_year", "hero", "caption", "hashtags", "lines": [{"phrases": [{"hi","en"}], "image", "shot", "label", "marks", "beat"}], "facts"}.

IMAGES (index: kind, what it shows, date):
{images}

SOURCE ARTICLE ({source_title}):
{article}
"""


def norm(s):
    """letters, digits and single spaces only: punctuation and quote marks don't count when matching words"""
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', ' ', s.replace('’', "'").replace("'", ''))).strip().lower()


MULT = {'thousand': 1e3, 'hazaar': 1e3, 'hazar': 1e3, 'hajar': 1e3, 'lakh': 1e5, 'lakhs': 1e5, 'crore': 1e7, 'crores': 1e7,
        'million': 1e6, 'millions': 1e6, 'billion': 1e9, 'billions': 1e9}


def values(s):
    """numbers with their scale words: '2.3 million' -> 2300000, '23 lakh' -> 2300000, '9,860' -> 9860"""
    out = set()
    for m in re.finditer(r'(\d[\d,]*(?:\.\d+)?)(?:\s*(thousand|hazaa?r|hajar|lakhs?|crores?|millions?|billions?))?', s, re.I):
        v = float(m.group(1).replace(',', '')); u = (m.group(2) or '').lower()
        out.add(round(v * MULT.get(u, 1)))
    return out


def numbers(s):
    """digit groups as written (1,000+ -> 1000; 9,860 -> 9860; 1932 -> 1932)"""
    return [n.replace(',', '') for n in re.findall(r'\d[\d,]*\d|\d', s)]


HINDI_WORDS = set('ka ki ke ko ne se mein me par pe hai hain tha thi the aur ya yeh ye woh wo jo kya kyun kaise ek do bhi hi nahi na toh to '
                  'kar kiya kiye gaya gayi gaye raha rahi rahe diya di liya li ho hua hui hue sab bahut phir lekin par jab tak baad pehle '
                  'unka unki unke uska uski uske apna apni apne log logon wala wali wale jaisa jaise kuch koi bas yaani matlab'.split())
FORMAL = ['वर्णन', 'दृश्य', 'अभियान', 'दुर्घटना', 'तत्पश्चात', 'उपरांत', 'अत्यंत', 'प्रतीत', 'विशाल', 'निवासी', 'उपयोग', 'प्राप्त']


def shape_errors(sc):
    """the JSON must have the right structure before anything else is checked"""
    if not isinstance(sc, dict): return ['the answer must be one JSON object']
    L = sc.get('lines')
    if not isinstance(L, list) or not L: return ['"lines" must be a list of line objects']
    errs = []
    for i, l in enumerate(L):
        if not isinstance(l, dict): errs.append(f'line {i + 1} must be an object with "phrases", "image", "shot", "marks"'); continue
        ph = l.get('phrases')
        if not isinstance(ph, list) or not all(isinstance(p, dict) for p in ph): errs.append(f'line {i + 1}: "phrases" must be a list of {{"hi","en"}} objects')
        if not isinstance(l.get('marks') or [], list) or not all(isinstance(m, dict) for m in l.get('marks') or []): errs.append(f'line {i + 1}: "marks" must be a list of objects')
    return errs


def check(sc, article, n_images):
    errs = shape_errors(sc)
    if errs: return errs
    A_nums, A_vals = set(numbers(article)), values(article)
    ok_num = lambda txt: all(v in A_vals for v in values(txt)) or all(n in A_nums for n in numbers(txt))
    L = sc.get('lines') or []
    if not SHAPE['lines'][0] <= len(L) <= SHAPE['lines'][1]: errs.append(f'{len(L)} lines; need {SHAPE["lines"]}')
    words = sum(len(p['hi'].split()) for l in L for p in l.get('phrases', []))
    if not SHAPE['words'][0] <= words <= SHAPE['words'][1]: errs.append(f'{words} Devanagari words; need {SHAPE["words"]}')
    imgs = {l.get('image') for l in L}
    if not all(isinstance(i, int) and 0 <= i < n_images for i in imgs): errs.append('an image index is not in the IMAGES list')
    if not SHAPE['images'][0] <= len(imgs) <= SHAPE['images'][1]: errs.append(f'{len(imgs)} different images; need {SHAPE["images"]}')
    if not isinstance(sc.get('hero'), int) or not 0 <= sc['hero'] < n_images: errs.append('hero is not an image index')
    cnt = {'reading': 0, 'stamp': 0, 'quote': 0, 'note': 0}
    for li, l in enumerate(L):
        ph = l.get('phrases') or []
        if not ph: errs.append(f'line {li + 1} has no phrases')
        for p in ph:
            if not p.get('hi') or not p.get('en'): errs.append(f'line {li + 1}: a phrase lacks hi or en')
            if re.search(r'[A-Za-z0-9]', p.get('hi', '')): errs.append(f'line {li + 1}: "hi" must be Devanagari only (numbers as words): {p.get("hi")}')
            if not ok_num(p.get('en', '')): errs.append(f'line {li + 1}: a number in subtitle "{p["en"]}" is not in the article')
        en_words = re.findall(r"[a-z]+", ' '.join(p.get('en', '') for p in ph).lower())
        if len(en_words) >= 6 and sum(w in HINDI_WORDS for w in en_words) / len(en_words) < 0.18:
            errs.append(f'line {li + 1}: the "en" subtitles are English, not Hinglish in Roman letters: {" / ".join(p.get("en", "") for p in ph)[:120]}')
        formal = [w for p in ph for w in FORMAL if w in p.get('hi', '')]
        if formal: errs.append(f'line {li + 1}: formal Hindi words {formal}: use casual Hinglish (English words are fine)')
        if l.get('shot') not in ('dive', 'hold'): errs.append(f'line {li + 1}: shot must be dive or hold')
        marks = l.get('marks') or []
        if len(marks) > 2: errs.append(f'line {li + 1}: more than two marks')
        for m in marks:
            t = m.get('type'); cnt[t] = cnt.get(t, 0) + 1
            if not isinstance(m.get('phrase'), int) or not 0 <= m['phrase'] < len(ph): errs.append(f'line {li + 1}: mark phrase index out of range')
            if t == 'reading':
                if not ok_num(m.get('value', '') + ' ' + m.get('unit', '')): errs.append(f'line {li + 1}: reading value {m.get("value")} is not in the article')
                if not numbers(m.get('value', '')): errs.append(f'line {li + 1}: reading value must contain digits')
            if t == 'stamp' and len(m.get('text', '').split()) > 3: errs.append(f'line {li + 1}: stamp longer than 3 words')
            if t == 'quote':
                q = norm(' '.join(m.get('lines', [])))
                if not q or q not in norm(article): errs.append(f'line {li + 1}: the quote is not word for word in the article: {q[:80]}')
            if t == 'note':
                if not ok_num(m.get('small', '') + ' ' + m.get('big', '')): errs.append(f'line {li + 1}: a number in a note is not in the article')
    for t in ('readings', 'stamps', 'quotes'):
        k = t[:-1]; lo, hi = SHAPE[t]
        if not lo <= cnt.get(k, 0) <= hi: errs.append(f'{cnt.get(k, 0)} {t}; need {lo}-{hi}')
    for f in sc.get('facts') or []:
        if norm(f.get('source_sentence', ''))[:60] not in norm(article): errs.append(f'fact source not found in the article: {f.get("source_sentence", "")[:80]}')
    return errs


def repair(sc, article):
    """last try: take out a quote that is not word for word, and readings beyond the fourth (the story still stands without them)"""
    n = 0
    for l in sc.get('lines') or []:
        keep = []
        for m in l.get('marks') or []:
            if m.get('type') == 'quote' and norm(' '.join(m.get('lines', []))) not in norm(article): continue
            if m.get('type') == 'reading':
                n += 1
                if n > SHAPE['readings'][1]: continue
            keep.append(m)
        l['marks'] = keep
    return sc


def write(article, images, tries=4):
    """images: [{'kind','what','date'}] in index order. Returns the checked script, or raises with the last errors."""
    lst = '\n'.join(f'{i}: {im["kind"]}, {im["what"]}, {im.get("date") or "date unknown"}' for i, im in enumerate(images))
    base = PROMPT.replace('{images}', lst).replace('{source_title}', article['title']).replace('{article}', article['text'][:30000])
    prompt, errs = base, []
    for k in range(tries):
        sc, model = gemini.text(prompt, temperature=0.85 if k == 0 else 0.6)
        errs = check(sc, article['text'], len(images))
        if errs and k == tries - 1: errs = check(repair(sc, article['text']), article['text'], len(images))
        print(f'  writer try {k + 1} ({model}): {len(errs)} problems', *errs[:12], sep='\n    ')
        if not errs: sc['model'] = model; return sc
        prompt = base + '\n\nYOUR PREVIOUS SCRIPT:\n' + json.dumps(sc, ensure_ascii=False) + '\n\nIT HAS THESE PROBLEMS, FIX ALL OF THEM AND RETURN THE WHOLE CORRECTED JSON:\n- ' + '\n- '.join(errs)
    raise RuntimeError('script failed the checks: ' + '; '.join(errs[:6]))
