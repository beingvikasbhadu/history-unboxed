"""History Unboxed generic mix (format v1). Usage: python engine/mix.py <episode dir>
Mix: the score (cut from two Kevin MacLeod recordings in engine/music, CC BY 3.0), the light table's hum and room, foley at the
page's own events (events.json), and the narrator (voices/, placed by timeline.json) -> <episode>/out/mix.wav.
Music plan: see the comment above place() calls below. "Waterford" (solo piano) carries the ending."""
import sys, os, json, numpy as np, soundfile as sf, soxr
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.abspath(sys.argv[1])   # the episode folder
ROOT = os.environ.get('LIB') or os.path.abspath(os.path.join(HERE, '../../lemo-opuscar')); sys.path.insert(0, ROOT)
from core.audio.sfx import SR, t_, env_exp, bp, lp, hp, noise, norm, brown, click, clack, whoosh, thump, compress, limit, add
from scipy.signal import fftconvolve
from scipy.ndimage import uniform_filter1d

EVJ = json.load(open(os.path.join(D, 'events.json'), encoding='utf-8')); DUR = EVJ['dur']; ev = EVJ.get('ev') or EVJ.get('events')
TL = json.load(open(os.path.join(D, 'timeline.json'), encoding='utf-8')); T = TL; VO = TL['VO']
N = int(DUR * SR) + SR
fx = np.zeros((N, 2)); vo = np.zeros((N, 2)); amb = np.zeros((N, 2)); mus = np.zeros((N, 2))
rng = np.random.default_rng(11)
rms = lambda x: np.sqrt((x ** 2).mean() + 1e-12)
fit = lambda x, n: np.pad(x, (0, max(0, n - len(x))))[:n]

def room_ir(d=.6, damp=3500):
    n = int(d * SR); e = np.exp(-np.arange(n) / SR / (d / 6.9)); ir = np.stack([lp(rng.standard_normal(n), damp) * e, lp(rng.standard_normal(n), damp) * e], 1)
    ir[0] = 1; return ir / np.abs(ir).sum(0) * 6
def verb(x, ir, mix=.2):
    return x * (1 - mix) + np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], 1) * mix

# —— foley: glass, paper, pen, the light's ballast ——
def glass(v=1., p=1.):            # the loupe set down on glass: a clack and a short high ring
    d = .5; tt = t_(d)
    ring = sum(a * np.sin(2 * np.pi * f * p * tt + rng.random() * 6) * env_exp(d, tau) for f, a, tau in [(3150, .5, .12), (4870, .35, .08), (6620, .2, .05)])
    return norm(hp(noise(d), 2000) * env_exp(d, .003) + ring * .6 + np.sin(2 * np.pi * 240 * tt) * env_exp(d, .015) * .5) * v
def sweep(d=.6, v=1.):            # paper sliding under the camera: soft band noise, swelling and dying
    tt = t_(d); return norm(bp(noise(d), 900, 5200) * np.sin(np.pi * tt / d) ** 2 * (1 + .25 * np.sin(2 * np.pi * 11 * tt))) * v
def tick(v=1.):
    d = .05; tt = t_(d); return norm(hp(noise(d), 2500) * env_exp(d, .002) + np.sin(2 * np.pi * 2600 * tt) * env_exp(d, .005) * .6) * v
def pen(d=.4, v=1.):              # a felt pen stroke
    tt = t_(d); e = np.minimum(1, tt / .03) * np.minimum(1, (d - tt) / .06)
    return norm(bp(noise(d), 1800, 7000) * e * (1 + .4 * np.sin(2 * np.pi * 37 * tt))) * v
def stamp(v=1.):                  # a rubber stamp on a desk: dull thump, wood knock, a little metal
    d = .45; tt = t_(d)
    return norm(fit(thump(1, 85), len(tt)) * 1.0 + bp(noise(d), 300, 2500) * env_exp(d, .012) * .9 + np.sin(2 * np.pi * 1850 * tt) * env_exp(d, .03) * .15) * v
def counter(d, v=1.):             # a counter ticking fast, then slowing as it lands
    out = np.zeros(int(d * SR) + SR // 5); n = max(4, int(d * 14))
    for i in range(n):
        u = i / (n - 1); s = int(d * (1 - (1 - u) ** 2) * SR); tk = tick(.5 + .5 * u); out[s:s + len(tk)] += tk[:len(out) - s]
    return out * v
def rattle(d, v=1.):              # the truck on a rough track: low knocks at random, a loose metal rattle, engine grumble
    n = int(d * SR); out = np.zeros(n); tt = np.arange(n) / SR; t0 = 0.
    while t0 < d - .1:
        s0 = int(t0 * SR); k = fit(thump(.6 + .4 * rng.random(), 55 + 30 * rng.random()), int(.3 * SR)); out[s0:s0 + len(k)] += k[:n - s0] * (.5 + .5 * rng.random())
        t0 += .09 + .16 * rng.random()
    rat = bp(noise(d), 2500, 7000)[:n] * (lp(rng.random(n), 18) > .5) * .35
    eng = np.sin(2 * np.pi * (38 + 4 * np.sin(2 * np.pi * .7 * tt)) * tt) * .25 + lp(noise(d), 180)[:n] * .5
    e = np.minimum(1, tt / .15) * np.minimum(1, (d - tt) / .3)
    return norm((out + rat + eng) * e) * v
def starter(v=1.):                # fluorescent starter: a click and a little buzz
    d = .18; tt = t_(d); return norm(fit(click(.6, 1), len(tt)) + np.sin(2 * np.pi * 100 * tt) * env_exp(d, .05) * .6) * v
def clunk(v=1.):                  # the panel switched off
    d = .5; tt = t_(d); return norm(fit(thump(1, 60), len(tt)) + bp(noise(d), 500, 3000) * env_exp(d, .01) + np.sin(2 * np.pi * 900 * tt) * env_exp(d, .02) * .3) * v

G = dict(starter=.22, loupe_drop=.30, loupe_lift=.16, glide=.16, lit=.10, tick=.12, count=.11, pen=.22, stamp=.62, stamp_soft=.30, paper=.18, rattle=.30, switch_off=.5, title=.0)
for e in ev:
    ty, t = e['type'], e['t']
    if ty == 'starter': add(fx, starter(), t, G[ty], -.2)
    elif ty == 'loupe_drop': add(fx, glass(1, 1 + .04 * rng.standard_normal()), t, G[ty])
    elif ty == 'loupe_lift': add(fx, glass(.6, 1.1), t, G[ty]); add(fx, whoosh(.25, 1), t, .05)
    elif ty == 'glide': add(fx, sweep(max(.4, e.get('d', .8)), 1), t, G[ty], .15 * rng.standard_normal())
    elif ty == 'lit': add(fx, sweep(.35, 1), t, G[ty]); add(fx, glass(.3, 1.5), t + .3, .05)
    elif ty == 'tick': add(fx, tick(1), t, G[ty], .2)
    elif ty == 'count': add(fx, counter(e.get('d', .8)), t, G[ty], .1)
    elif ty == 'pen': add(fx, pen(.35, 1), t + .05, G[ty])
    elif ty == 'stamp': add(fx, stamp(1), t, G[ty])
    elif ty == 'stamp_soft': add(fx, stamp(1), t, G[ty])
    elif ty == 'paper': add(fx, sweep(.7, 1), t, G[ty])
    elif ty == 'rattle': add(fx, rattle(e.get('d', 1.5)), t, G[ty])
    elif ty == 'switch_off': add(fx, clunk(1), t, G[ty]); add(fx, starter(.6), t + .18, .12)

# —— beds: ballast hum (100 Hz + harmonics, following the light), room tone, and wind while we are in the field ——
tt = np.arange(N) / SR
def light(t):
    lo, fo = T['lightOn'], t - T['off']
    if fo > 0: return .35 if fo < .1 else .8 if fo < .18 else .06 if fo < .3 else .3 if fo < .42 else 0.
    return 0. if t < .12 else .55 if t < .22 else .08 if t < .32 else .8 if t < .45 else .45 if t < lo else 1.
L = np.array([light(x) for x in np.arange(0, N / SR, .01)]); L = np.interp(tt, np.arange(len(L)) * .01, L); L = uniform_filter1d(L, int(.02 * SR))
hum = (np.sin(2 * np.pi * 100 * tt) * .6 + np.sin(2 * np.pi * 200 * tt + 1) * .3 + np.sin(2 * np.pi * 300 * tt + 2) * .15 + np.sin(2 * np.pi * 500 * tt) * .05) * (1 + .03 * np.sin(2 * np.pi * .3 * tt))
field = np.zeros(N)   # no field wind in the generic film
hum *= L * (1 - .6 * field)
room = lp(brown(N / SR), 300)[:N] * .5
wind = bp(noise(N / SR), 250, 1600)[:N] * (.35 + lp(rng.random(N), 2) * 1.2) * field
amb[:, 0] += hum * .02 + room * .012 + wind * .03; amb[:, 1] += hum * .02 + room * .012 + wind * .027

# —— voice: one narrator, gentle compression, a small room ——
vo_env = np.zeros(N)
for v in VO:
    y, sr = sf.read(os.path.join(D, 'voices', v['id'] + '.wav'))
    if y.ndim > 1: y = y.mean(1)
    y = soxr.resample(y, sr, SR); y = compress(norm(y, .9), .32, 2.6)
    buf = np.zeros((N, 2)); add(buf, y, v['t'], 1.0, 0); vo += buf
    s = int(v['t'] * SR); vo_env[s:s + len(y)] = 1
vo = verb(vo, room_ir(.5), .08)
vrms = rms(vo[vo_env > 0])

# —— score ——
def track(name):
    y, sr = sf.read(os.path.join(HERE, 'music', name))
    if y.ndim == 1: y = np.stack([y, y], 1)
    return soxr.resample(y, sr, SR)
INV, WAT = track('investigations.mp3'), track('waterford.ogg')
def place(src, s0, t0, t1, fin=.5, fout=.6, gain=1.):
    """src from second s0 into film time t0..t1, with fades (fout ≤ 0.1 s = a dead stop)"""
    a, b = int(t0 * SR), min(N, int(t1 * SR)); n = b - a; i = int(s0 * SR)
    x = src[i:i + n].copy(); n = len(x)
    e = np.ones(n); fi, fo = int(fin * SR), int(fout * SR)
    if fi: e[:fi] = np.linspace(0, 1, fi) ** 2
    if fo: e[-fo:] *= np.linspace(1, 0, fo) ** (1.5 if fout > .1 else 1)
    mus[a:a + n] += x * e[:, None] * gain
BEAT = 1.202                                   # a strong beat of "Investigations" (measured), placed on the reveal
# music plan (format v1): "Investigations" enters on the reveal and stops dead on the first stamp (the joke); it picks up on the
# next line and drops out under the quote (a silence); it returns lower after the quote and stops a little before the ending
rv, pull = T['reveal'], T['pull']
S = sorted(T['S'].values())
nxt = lambda t: next((x for x in S if x > t + .3), t + 1.5)
cut = [x for x in T['stamps'] if rv + 3 < x < pull - 3][:1]
q = T.get('quote')
segs, a0 = [], rv
for x in cut: segs.append((a0, x + .06, .06)); a0 = nxt(x) - .15
if q and a0 < q[0]: segs.append((a0, q[0] + .5, 1.0)); a0 = q[1] + .3
if a0 < pull - 1.5: segs.append((a0, pull - .9, .5))
src = BEAT
for j, (t0, t1, fo) in enumerate(segs):
    place(INV, src, t0, t1, fin=.8 if j == 0 else .35, fout=fo, gain=1.0 if (not q or t0 < q[0]) else .8)
    src += t1 - t0 + 1.0
place(WAT, 0.0, T['pull'] - .3, DUR, fin=1.2, fout=2.6, gain=1.1)                              # the ending
# level: music about 10 dB under the voice, ducked a further ~6 dB while the narrator speaks
mrms = rms(mus[np.abs(mus).sum(1) > 1e-4]); mus *= 10 ** (-10 / 20) * vrms / mrms
k = np.clip(uniform_filter1d(vo_env, int(.3 * SR)) * 1.6, 0, 1)
mus *= (10 ** (-6 * k / 20))[:, None]
fx = verb(fx, room_ir(.45), .12)
fx *= (10 ** (-3 * k / 20))[:, None]

# the silences: only the hum and the room inside them
mix = mus + fx + amb + vo
mix = np.stack([hp(mix[:, c], 35) for c in range(2)], 1)
# bus: 16 kHz low-pass (keeps AAC from overshooting), +2 dB into a look-ahead limiter at −3.3 dBFS so loudnorm can reach −14 LUFS
mix = np.stack([limit(lp(mix[:, c], 16000, 4) * 10 ** (2.0 / 20), .68) for c in range(2)], 1)[:int(DUR * SR)]
os.makedirs(os.path.join(D, 'out', 'stems'), exist_ok=True)
sf.write(os.path.join(D, 'out', 'mix.wav'), mix.astype(np.float32), SR, subtype='FLOAT')
for nm, x in (('music', mus), ('fx', fx), ('amb', amb), ('voice', vo)): sf.write(os.path.join(D, 'out', 'stems', nm + '.wav'), x[:int(DUR * SR)].astype(np.float32), SR, subtype='FLOAT')
db = lambda x: 20 * np.log10(rms(x) + 1e-12)
print(f'mix {DUR:.2f}s  voice {db(vo[vo_env > 0]):.1f} dB  music {db(mus[np.abs(mus).sum(1) > 1e-4]):.1f} dB  fx {db(fx):.1f}  amb {db(amb):.1f}  peak {np.abs(mix).max():.2f}')
