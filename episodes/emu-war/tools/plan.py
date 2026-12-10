"""The voice drives the timeline: line starts come from voices/dur.json + each line's pause, and every beat is anchored to a spoken
word (voices/words.json). Writes timing.js (imported by film.js), timeline.json (read by mix.py) and cues.json (subtitles).
Run from anywhere: python films/emu-war/tools/plan.py"""
import os, json
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lines = json.load(open(os.path.join(D, 'lines.json'), encoding='utf-8'))
dur = json.load(open(os.path.join(D, 'voices', 'dur.json'), encoding='utf-8'))
words = json.load(open(os.path.join(D, 'voices', 'words.json'), encoding='utf-8'))

S, E, t = {}, {}, 1.25                       # the light table flickers on first
for L in lines:
    S[L['id']] = round(t, 3); E[L['id']] = round(t + dur[L['id']], 3); t = E[L['id']] + L.get('pause', .4)


def w(lid, prefix, n=1, end=False):
    """start (or end) of the n-th spoken word of line lid that begins with prefix"""
    k = 0
    for txt, s, e in words[lid]:
        if txt.startswith(prefix):
            k += 1
            if k == n: return round(S[lid] + (e if end else s), 3)
    raise SystemExit(f'word {prefix!r} #{n} not found in {lid}')


T = {}
T['lightOn'] = 0.75
# 1 — the eye in the lens; the loupe rises on "ye…", lifts on "emu"
T['rise1'] = w('L2', 'ये') - .15; T['lift1'] = max(w('L2', 'एमू') + .05, T['rise1'] + 1.0); T['emuLbl'] = T['lift1'] + .25
# 2 — Campion: who got the land, where; the Depression and falling wheat prices
T['drop2'] = S['L3'] + .5; T['dive2'] = T['drop2'] + .45; T['settle'] = w('L3', 'सोल्जर्स') - .1
T['lit2'] = w('L3', 'कैम्पियन') - .1; T['dep'] = w('L3', 'मंदी') - .1; T['fall'] = w('L3', 'गिरते') - .1
T['rise2'] = E['L3'] - .2; T['lift2'] = T['rise2'] + .7
T['fallow'] = S['L4'] + .1
# 3 — 20,000 emus; the crops eaten, the fences broken
T['c20k'] = w('L4', 'बीस'); T['c20kEnd'] = w('L4', 'एमू', end=True); T['crop'] = w('L4', 'फ़सलें') - .1; T['wheat'] = w('L4', 'चट')
T['fence'] = w('L4', 'बाड़ें') - .1
# 4 — old soldiers, the old way: the minister says yes
T['pearce'] = w('L5', 'डिफ़ेंस') - 1.1; T['pearceLbl'] = w('L5', 'डिफ़ेंस') - .1; T['haan'] = w('L5', 'बिल्कुल')
# 5 — the guns (the Lewis-gun print through the loupe)
T['drop4'] = S['L6'] + .65; T['dive4'] = T['drop4'] + .45
T['guns'] = w('L6', 'लुईस') - .2; T['rounds'] = w('L6', 'दस'); T['nov2'] = w('L6', 'दो', 3)
T['rise4'] = E['L6'] + .2; T['lift4'] = T['rise4'] + .5
# 6 — the ambush: 1,000 against 12; the gun jams
T['drop5'] = T['lift4'] + .9; T['dive5'] = T['drop5'] + .45
T['c1000'] = w('L7', 'हज़ार') - .1; T['c12'] = w('L7', 'बारह') - .1; T['jam'] = w('L7', 'जाम')
T['rise5'] = E['L7'] + 1.55; T['lift5'] = T['rise5'] + .45
# 7 — the truck: the gunners' print in the loupe; on the rough road the picture bounces under a sight that can't hold
T['drop7'] = T['lift5'] + 1.0; T['dive7'] = T['drop7'] + .45; T['truck'] = w('L8', 'ट्रक') - .1; T['chase'] = w('L8', 'पकड़') - .1
T['bump'] = w('L8', 'ऊबड़') - .1; T['bumpEnd'] = E['L8'] + .1; T['shots'] = w('L8', 'गोली') - .1
T['rise7'] = E['L8'] + 1.2; T['lift7'] = T['rise7'] + .5
# 8 — guerrilla: the emus at the water, nothing to aim at; the lookout, in the paper's own words
T['emus'] = T['lift7'] + .8; T['hunt0'] = S['L9'] + .3; T['guer'] = w('L9', 'गुरिल्ला') - .1
T['look'] = w('L9', 'कहते') - .2; T['flee'] = w('L9', 'फ़रार') - .1
# 9 — the major's own words: the quote comes up on "Major ne khud maana" so it can be read in full
T['quote'] = S['L10'] - .15; T['quoteOut'] = E['L10'] + .7
# 10 — parliament
T['lyons'] = T['quoteOut'] - .2; T['lyonsLbl'] = S['L11'] + .2; T['medal'] = w('L11', 'मेडल') - .1
# 11 — the recall and the report: 986 emus, 9,860 rounds, 10 a bird
T['dead'] = S['L12'] - .1; T['deadLbl'] = S['L12'] + .3; T['rep'] = w('L12', 'रिपोर्ट') - .2
T['c986'] = [w('L12', 'नौ', 1), w('L12', 'एमू', 1, end=True)]
T['c9860'] = [w('L12', 'नौ', 2), w('L12', 'गोलियाँ', 1, end=True)]
T['verdict'] = w('L12', 'यानी'); T['ten'] = w('L12', 'दस', 2)
# 12 — the emus stayed: the whole table; three more requests, three refusals
T['pull'] = S['L13'] - .3; T['ask'] = w('L13', 'तीन') - .1; T['na'] = w('L13', 'ना')
# 13 — back up the file to the emu; the light goes out on everything else
T['back'] = S['L14'] - .1; T['off'] = w('L14', 'जिसे') - .05
T['title'] = w('L14', 'एमू', 2) + .05
T['end'] = round(max(E['L14'] + 4.6, T['title'] + 5.2), 3)
T = {k: ([round(x, 3) for x in v] if isinstance(v, list) else round(v, 3)) for k, v in T.items()}

# subtitles: each line's chunks (lines.json "subs": [text, index of the spoken word it starts on])
SUBS = []
for i, L in enumerate(lines):
    ws = words[L['id']]; nxt = S[lines[i + 1]['id']] if i + 1 < len(lines) else T['end']
    ch = L['subs']
    for c, (txt, k) in enumerate(ch):
        t0 = S[L['id']] + (0 if c == 0 else ws[k][1])
        t1 = S[L['id']] + ws[ch[c + 1][1]][1] - .05 if c + 1 < len(ch) else min(E[L['id']] + .6, nxt - .2)
        if c + 1 == len(ch) and t1 - t0 < 1.8: t1 = min(t0 + 1.8, nxt - .1)
        SUBS.append({'t0': round(t0, 3), 't1': round(t1, 3), 'text': txt})
DUR = T['end']
VO = [{'id': L['id'], 't': S[L['id']]} for L in lines]
open(os.path.join(D, 'timing.js'), 'w', encoding='utf-8').write(
    '// Generated by tools/plan.py from voices/dur.json + voices/words.json — do not edit by hand.\n'
    f'export const T = {json.dumps(T)};\nexport const S = {json.dumps(S)};\nexport const E = {json.dumps(E)};\n'
    f'export const SUBS = {json.dumps(SUBS, ensure_ascii=False)};\nexport const DUR = {DUR};\n')
json.dump({'T': T, 'S': S, 'E': E, 'VO': VO, 'DUR': DUR}, open(os.path.join(D, 'timeline.json'), 'w', encoding='utf-8'), indent=1)
json.dump(SUBS, open(os.path.join(D, 'cues.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'DUR {DUR:.2f}s')
for k, v in T.items(): print(f'  {k:10s} {v}')
for q in SUBS: print(f"  {q['t0']:6.2f}-{q['t1']:6.2f} {q['text']}")
