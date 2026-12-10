"""The source text: a Wikipedia article as plain text (the writer may only state what is in it; the checker matches numbers and
quotes against it). Usage: python engine/wiki.py "Emu War" -> prints the text"""
import json, re, sys, urllib.parse, urllib.request
from commons import UA


def article(title, lang='en'):
    q = {'action': 'query', 'prop': 'extracts|info', 'explaintext': 1, 'exsectionformat': 'plain', 'titles': title, 'redirects': 1,
         'inprop': 'url', 'format': 'json', 'formatversion': '2'}
    req = urllib.request.Request(f'https://{lang}.wikipedia.org/w/api.php?' + urllib.parse.urlencode(q), headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=60) as r: p = json.loads(r.read())['query']['pages'][0]
    txt = p.get('extract') or ''
    txt = re.split(r'\n(See also|References|Notes|Further reading|External links|Citations|Sources|Bibliography)\n', txt)[0]
    return {'title': p.get('title', title), 'url': p.get('fullurl', ''), 'text': re.sub(r'\n{3,}', '\n\n', txt).strip()}


if __name__ == '__main__':
    a = article(sys.argv[1]); print(a['title'], a['url'], len(a['text'])); print(a['text'][:3000])
