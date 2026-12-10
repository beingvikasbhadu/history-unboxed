"""The voice drives the timeline. From the checked script (script.json), the vetted items (items.json) and the voice's word timings
(voices/dur.json, voices/words.json) work out: line starts and pauses (a pause grows until everything on screen can be read),
the shots (one per run of lines on the same image), the marks with their slots and times, subtitles, the opening and the ending.
Writes episode.js (read by film.js), timeline.json (read by mix.py) and cues.json (subtitles).
Usage: python engine/plan.py <episode dir>"""
import json, math, os, sys

need = lambda chars: 1.45 + 0.068 * chars + 0.35            # seconds to read a text of this many characters (readcheck's rule + margin)
FADE = 0.35


def main(D):
    sc = json.load(open(os.path.join(D, 'script.json'), encoding='utf-8'))
    items = json.load(open(os.path.join(D, 'items.json'), encoding='utf-8'))
    dur = json.load(open(os.path.join(D, 'voices', 'dur.json'), encoding='utf-8'))
    words = json.load(open(os.path.join(D, 'voices', 'words.json'), encoding='utf-8'))
    lines = sc['lines']; n = len(lines)
    ids = [f'L{i + 1}' for i in range(n)]
    pstart = []                                              # word index where each phrase starts
    for l in lines:
        k, ps = 0, []
        for p in l['phrases']: ps.append(k); k += len(p['hi'].split())
        pstart.append(ps)
    key = {int(i): f'i{int(i)}' for i in items}               # script image index -> item key
    hero = key[sc['hero']]

    S, E = {}, {}
    marks, shots, subs = [], [], []
    t = 1.25
    word_t = lambda i, w: S[ids[i]] + words[ids[i]][min(w, len(words[ids[i]]) - 1)][1]
    # the shots: lines 2 .. n-1 grouped by image (line 1 is the opening on the hero, the last line is the ending)
    groups = []
    for i in range(1, n - 1):
        img = key.get(lines[i]['image'], hero)
        if groups and groups[-1]['item'] == img and i - groups[-1]['lines'][0] < 3: groups[-1]['lines'].append(i)
        else: groups.append({'item': img, 'lines': [i], 'type': lines[i].get('shot', 'hold'), 'label': lines[i].get('label')})
    last_line_of = {g['lines'][-1]: g for g in groups}
    open_ = {}
    for i in range(n):
        S[ids[i]] = round(t, 3); E[ids[i]] = round(t + dur[ids[i]], 3)
        if i == 0:
            open_ = {'rise': E[ids[0]] + 0.1, 'lift': E[ids[0]] + 1.1}
        # marks of this line
        for m in lines[i].get('marks') or []:
            ph = max(0, min(m.get('phrase', 0), len(pstart[i]) - 1))
            m = dict(m); m['t0'] = round(word_t(i, pstart[i][ph]) - (0.25 if m['type'] == 'quote' else 0.05), 3); m['line'] = i
            marks.append(m)
        # how long the screen must stay as it is after this line: everything shown in this line must be readable
        req = E[ids[i]]
        for m in marks:
            if m['line'] != i: continue
            if m['type'] == 'reading': c = max(len(m.get('label', '')), len(m.get('value', '')) + len(m.get('unit', '')) + 1, len(m.get('source', '')))
            elif m['type'] == 'note': c = max(len(m.get('small', '')), len(m.get('big', '')))
            elif m['type'] == 'stamp': c = len(m.get('text', '')) + 4
            else: c = sum(len(x) for x in m.get('lines', [])) * 0.55 + 10      # a quote is read while it is spoken
            m['need'] = need(c); req = max(req, m['t0'] + m['need'])
        g = last_line_of.get(i)
        if g and g['label']:
            g0 = S[ids[g['lines'][0]]]
            req = max(req, g0 + 1.3 + need(max(len(g['label'].get('title', '')), len(g['label'].get('sub') or ''))))
        base = 1.15 if lines[i].get('beat') else 0.45
        if i == 0: base = 1.0                                  # the reveal: the loupe lifts off the hero
        if i < n - 1 and (i in last_line_of or i == 0): pause = max(base, req + FADE + 0.3 - E[ids[i]])
        else: pause = max(base, min(2.5, req - E[ids[i]] - 1.5))   # the shot goes on: marks can stay into the next line
        t = E[ids[i]] + round(pause, 2)
    open_['heroOut'] = round(open_['lift'] + max(1.2, S[ids[1]] - open_['lift'] - 0.2), 3)
    # shot times: from the glide start to the next shot's glide start
    for k, g in enumerate(groups):
        i0 = g['lines'][0]
        t0 = max(S[ids[i0]] - 0.3, open_['lift'] + 0.5) if k == 0 else S[ids[i0]] - 0.3
        shots.append({'item': g['item'], 'type': g['type'] if g['type'] in ('dive', 'hold') else 'hold', 't0': round(t0, 3), 'label': g['label'] or None, 'lines': g['lines']})
    last = n - 1
    pull = S[ids[last]] - 0.3
    for k, s in enumerate(shots): s['t1'] = round(shots[k + 1]['t0'] if k + 1 < len(shots) else pull, 3)
    shot_of = {i: s for s in shots for i in s['lines']}
    # marks: end times and slots
    slots = {'L': -1, 'R': -1, 'L2': -1}
    owner = {}
    for m in sorted(marks, key=lambda m: m['t0']):
        s = shot_of.get(m['line'])
        end_shot = (s['t1'] if s else (S[ids[m['line'] + 1]] if m['line'] + 1 < n else pull + 2.0)) - 0.25
        if m['type'] == 'quote': m['t1'] = round(max(E[ids[m['line']]] + 0.7, m['t0'] + m['need']), 3)
        elif m['type'] == 'stamp': m['t1'] = round(m['t0'] + max(m['need'], 2.0), 3)        # a stamp is screen-anchored: it may stay into the glide
        else:
            m['t1'] = round(max(m['t0'] + m['need'], min(end_shot, m['t0'] + m['need'] + 2.5)), 3)
            order = ['L', 'R', 'L2'] if m['type'] == 'reading' else ['L2', 'L', 'R']
            if s and s.get('label'): order = ['L2']          # the top band is the label's while it is up
            free = [o for o in order if slots[o] < m['t0'] - 0.1]
            if free: o = free[0]
            else:                                           # all busy: the one that has been up longest gives way
                o = min(order, key=lambda o: owner[o]['t0'])
                owner[o]['t1'] = round(max(owner[o]['t0'] + owner[o]['need'], m['t0'] - 0.35), 3)
            m['slot'] = o; slots[o] = m['t1']; owner[o] = m
    # the ending: the whole table, back to the hero, the light goes off on the last phrase, the title
    lp = pstart[last][-1] if len(pstart[last]) > 1 else 0
    off = word_t(last, lp) - 0.05
    back = min(S[ids[last]] + (E[ids[last]] - S[ids[last]]) * 0.4, off - 2.8)
    back = max(back, pull + 2.4)
    off = max(off, back + 2.7)
    titleT = off + 1.3
    DUR = round(max(E[ids[last]] + 4.6, titleT + 5.2), 3)
    # subtitles: one per phrase
    for i, l in enumerate(lines):
        nxt = S[ids[i + 1]] if i + 1 < n else DUR
        for k, p in enumerate(l['phrases']):
            t0 = word_t(i, pstart[i][k]) if k else S[ids[i]]
            t1 = word_t(i, pstart[i][k + 1]) - 0.05 if k + 1 < len(l['phrases']) else min(E[ids[i]] + 0.6, nxt - 0.2)
            if k + 1 == len(l['phrases']) and t1 - t0 < 1.8: t1 = min(t0 + 1.8, nxt - 0.1)
            subs.append({'t0': round(t0, 3), 't1': round(t1, 3), 'text': p['en']})
    # items on the table: the hero big at the top, the rest down the table in order of first use, zigzag
    order = [hero] + [k for k in dict.fromkeys(s['item'] for s in shots) if k != hero]
    first_use = {}
    for s in shots: first_use.setdefault(s['item'], s['t0'])
    IT, y, side = {}, 0.0, 1
    for j, kk in enumerate(order):
        it = items[kk[1:]]; w, h = it['size']
        if kk == hero: Wd = 1700 if w >= h else 1700 * w / h * 0.85
        else: Wd = 1150 if w >= h else min(1150, 1450 * w / h)
        k = Wd / w; Hd = h * k
        if j == 0: cx, cy = 0, 0; y = Hd / 2 + 330
        else:
            cx = side * 560; side = -side; cy = y + Hd / 2; y = cy + Hd / 2 + 330
        r = [-2, 2.5, -3, 2, -2.5, 3, -1.5, 2.2, -2.8][j % 9]
        IT[kk] = {'tex': f'assets/tex/{kk}.jpg', 'size': [w, h], 'c': [round(cx), round(cy)], 'r': r, 'k': round(k, 5), 'box': it['box'],
                  'tag': {'no': f'{j + 1:02d}', 'title': it['tag'], 'date': it.get('year', '')},
                  'tagAt': 0.8 if kk == hero else round(first_use.get(kk, 1) - 0.5, 3)}
    xs = [IT[k]['c'][0] for k in IT]; ys = [IT[k]['c'][1] for k in IT]
    top = -IT[hero]['size'][1] * IT[hero]['k'] / 2 - 2200
    TABLE = [min(-2000, min(xs) - 1500), round(top), max(2000, max(xs) + 1500), round(y + 1600)]
    EP = {'DUR': DUR, 'lightOn': 0.75, 'title': sc['title'], 'place': sc['place_year'], 'hero': hero, 'order': order, 'items': IT, 'table': TABLE,
          'open': {k: round(v, 3) for k, v in open_.items()}, 'shots': [{k: v for k, v in s.items() if k != 'lines'} for s in shots],
          'ending': {'pull': round(pull, 3), 'back': round(back, 3)}, 'off': round(off, 3), 'titleT': round(titleT, 3),
          'marks': [{k: v for k, v in m.items() if k not in ('line', 'need', 'phrase')} for m in sorted(marks, key=lambda m: m['t0'])], 'subs': subs}
    open(os.path.join(D, 'episode.js'), 'w', encoding='utf-8').write('// Written by engine/plan.py: do not edit by hand.\nexport const EP = ' + json.dumps(EP, ensure_ascii=False) + ';\n')
    VO = [{'id': ids[i], 't': S[ids[i]]} for i in range(n)]
    stamps = [m['t0'] for m in marks if m['type'] == 'stamp']
    q = next((m for m in marks if m['type'] == 'quote'), None)
    json.dump({'DUR': DUR, 'VO': VO, 'S': S, 'E': E, 'stamps': stamps, 'quote': [q['t0'], q['t1']] if q else None,
               'reveal': open_['rise'], 'pull': pull, 'off': off, 'lightOn': 0.75, 'first_shot': shots[0]['t0'] if shots else 5,
               'field': [shots[0]['t0'], pull] if shots else [5, pull]},
              open(os.path.join(D, 'timeline.json'), 'w', encoding='utf-8'), indent=1)
    json.dump(subs, open(os.path.join(D, 'cues.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'DUR {DUR:.1f}s  {n} lines  {len(shots)} shots  {len(marks)} marks  items {len(IT)}')


if __name__ == '__main__':
    main(sys.argv[1])
