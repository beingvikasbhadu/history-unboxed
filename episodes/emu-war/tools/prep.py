"""Archive scans (sources/) -> textures the page reads (assets/tex/). Nothing is drawn or generated: the small 1932 prints get
a gentle black/white-point level (STYLE.md §3: a weak positive may be levelled) and a 2x Lanczos resample so the GPU's bilinear
filter doesn't show the scan's pixel grid when the lens opens them up; the Campion plan (RGBA) is flattened onto its own paper tone.
Writes assets/tex/<name>.jpg and assets/tex/sizes.json. Run: python films/emu-war/tools/prep.py"""
import os, json
from PIL import Image, ImageOps
import numpy as np

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, OUT = os.path.join(D, 'sources'), os.path.join(D, 'assets', 'tex')
os.makedirs(OUT, exist_ok=True)

ITEMS = {   # name: (file, upscale, level (black, white percentiles) or None)
    'gould':  ('gould_emu_1848.jpg', 1, None),
    'campion': ('campion_1929.png', 1, None),
    'fallow': ('fallow.jpg', 2, (0.5, 99.6)),
    'pearce': ('pearce.jpg', 2, (0.3, 99.8)),
    'lewis':  ('lewis_gun.jpg', 2, (0.5, 99.5)),
    'dam':    ('soldiers_resting.jpg', 2, (0.5, 99.5)),
    'emus':   ('emus_drink.jpg', 2, (0.5, 99.5)),
    'truck':  ('mcmurray_ohalloran.jpg', 2, (0.5, 99.5)),
    'lyons':  ('lyons_1931.jpg', 1, (0.2, 99.8)),
    'dead':   ('dead_emu_land_1932.jpg', 2, (0.3, 99.7)),
}
sizes = {}
for name, (f, up, lv) in ITEMS.items():
    im = Image.open(os.path.join(SRC, f))
    if im.mode == 'RGBA':
        bg = Image.new('RGB', im.size, (236, 230, 214)); bg.paste(im, mask=im.split()[3]); im = bg
    im = im.convert('RGB')
    if lv:
        a = np.asarray(im).astype(np.float32); g = a.mean(2)
        lo, hi = np.percentile(g, lv[0]), np.percentile(g, lv[1])
        a = np.clip((a - lo) / max(1, hi - lo) * 255, 0, 255); im = Image.fromarray(a.astype(np.uint8))
    if up > 1: im = im.resize((im.width * up, im.height * up), Image.LANCZOS)
    im.save(os.path.join(OUT, name + '.jpg'), quality=92)
    sizes[name] = [im.width, im.height, up]   # texture size and the factor from scan px
    print(name, im.size)
json.dump(sizes, open(os.path.join(OUT, 'sizes.json'), 'w'), indent=1)
