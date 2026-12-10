"""Fonts for the film, from Google Fonts (all SIL OFL 1.1, named in CREDITS): IBM Plex Mono 400/500 (identifiers, dates, readings),
Inter 400/500/600 (labels, subtitles), Libre Caslon Text 400 / 400 italic / 700 (the title and the quote). Latin subsets.
Files already there are kept. usage: python tools/fonts.py"""
import os, re, urllib.request, urllib.parse
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts'); os.makedirs(D, exist_ok=True)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=60).read()
TXT = ''.join(chr(c) for c in range(32, 127)) + '·×→−—–’‘“”…≈>'
for fam, spec, out in (('IBM Plex Mono', 'wght@400', 'PlexMono-400.woff2'), ('IBM Plex Mono', 'wght@500', 'PlexMono-500.woff2'),
                       ('Inter', 'wght@400', 'Inter-400.woff2'), ('Inter', 'wght@500', 'Inter-500.woff2'), ('Inter', 'wght@600', 'Inter-600.woff2'),
                       ('Inter', 'wght@800', 'Inter-800.woff2'),
                       ('Libre Caslon Text', 'wght@400', 'Caslon-400.woff2'), ('Libre Caslon Text', 'ital,wght@1,400', 'Caslon-400i.woff2'),
                       ('Libre Caslon Text', 'wght@700', 'Caslon-700.woff2')):
    p = os.path.join(D, out)
    if os.path.exists(p) and os.path.getsize(p) > 0: continue
    css = get('https://fonts.googleapis.com/css2?family=' + urllib.parse.quote(fam) + ':' + spec + '&text=' + urllib.parse.quote(TXT)).decode()
    urls = re.findall(r'url\((https://[^)]+)\)', css); assert len(urls) == 1, css[:300]
    open(p, 'wb').write(get(urls[0])); print('fonts/' + out)
for fam, out in (('ibmplexmono', 'OFL-IBMPlexMono.txt'), ('inter', 'OFL-Inter.txt'), ('librecaslontext', 'OFL-LibreCaslonText.txt')):
    p = os.path.join(D, out)
    if not os.path.exists(p): open(p, 'wb').write(get(f'https://raw.githubusercontent.com/google/fonts/main/ofl/{fam}/OFL.txt')); print('fonts/' + out)
