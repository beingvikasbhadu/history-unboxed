// The Emu War (1932) — Archive Light Table, vertical 1080×1920. render(t) for the whole film.
// One continuous camera over one long light table laid out like a case file, top to bottom in story order.
// World units: 100 per centimetre of the real object; every item sits on the table with a centre, a rotation and a scale
// (texture px -> world). Picture: one WebGL2 fragment shader (the table, backlit prints and paper, the loupe);
// marks, readings, subtitles and the title on a 2D canvas above it. Timing comes from the voice (timing.js, tools/plan.py).
import { T, S, E, SUBS, DUR } from './timing.js';

const W = 1080, H = 1920;
const ORANGE = '#ff5a1f', INK = '#15171a', PAPER = 'rgba(250,250,247,0.97)', DIMP = 'rgba(250,250,247,0.62)';

// ---------------- helpers ----------------
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a), 0, 1);
const ss = x => x * x * (3 - 2 * x);
const eio = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const eo = x => 1 - Math.pow(1 - x, 3);
const lerp = (a, b, x) => a + (b - a) * x;
const add2 = (a, b) => [a[0] + b[0], a[1] + b[1]];
function track(keys) {                              // monotone cubic (Fritsch–Carlson) through [t, v]
  keys = keys.slice().sort((a, b) => a[0] - b[0]);
  const n = keys.length, d = [], m = [];
  for (let i = 0; i < n - 1; i++) d.push((keys[i + 1][1] - keys[i][1]) / Math.max(1e-6, keys[i + 1][0] - keys[i][0]));
  for (let i = 0; i < n; i++) m.push(i === 0 || i === n - 1 ? 0 : (d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2));
  for (let i = 0; i < n - 1; i++) {
    if (d[i] === 0) { m[i] = m[i + 1] = 0; continue; }
    const a = m[i] / d[i], b = m[i + 1] / d[i], s = a * a + b * b;
    if (s > 9) { const k = 3 / Math.sqrt(s); m[i] = k * a * d[i]; m[i + 1] = k * b * d[i]; }
  }
  return t => {
    if (t <= keys[0][0]) return keys[0][1];
    if (t >= keys[n - 1][0]) return keys[n - 1][1];
    let i = 0; while (t > keys[i + 1][0]) i++;
    const h = keys[i + 1][0] - keys[i][0], u = (t - keys[i][0]) / h, u2 = u * u, u3 = u2 * u;
    return (2 * u3 - 3 * u2 + 1) * keys[i][1] + (u3 - 2 * u2 + u) * h * m[i] + (-2 * u3 + 3 * u2) * keys[i + 1][1] + (u3 - u2) * h * m[i + 1];
  };
}
const track2 = keys => { const x = track(keys.map(k => [k[0], k[1][0]])), y = track(keys.map(k => [k[0], k[1][1]])); return t => [x(t), y(t)]; };
const rot = (v, a) => { const c = Math.cos(a), s = Math.sin(a); return [c * v[0] - s * v[1], s * v[0] + c * v[1]]; };
const fmt = n => Math.round(n).toLocaleString('en-US');

// ---------------- the table ----------------
// c: centre (world), r: rotation (deg), k: world units per texture px, size: texture px (tools/prep.py; small prints are 2× resampled)
const IT = {
  gould:   { c: [0, 0], r: -2, k: 1.0, size: [4694, 2948] },            // Gould, The Birds of Australia, 1848: 47 × 29.5 cm
  campion: { c: [250, 3750], r: 2.5, k: 0.8925, size: [5826, 4548] },   // Townsite of Campion, 1929: 52 × 40.6 cm
  fallow:  { c: [-1750, 6150], r: -6, k: 1000 / 900, size: [900, 598] },
  pearce:  { c: [1500, 6950], r: 3, k: 1100 / 1306, size: [1306, 1828] },
  lewis:   { c: [-1150, 7550], r: -3, k: 1150 / 960, size: [960, 720] },
  dam:     { c: [800, 8900], r: 2, k: 1400 / 1800, size: [1800, 1044] },
  emus:    { c: [-1200, 9850], r: -4, k: 1100 / 900, size: [900, 598] },
  truck:   { c: [1000, 10000], r: 2.5, k: 1000 / 900, size: [900, 540] },   // Sgt McMurray and Gnr O'Halloran with a Lewis gun
  lyons:   { c: [1150, 11900], r: 2, k: 1250 / 1864, size: [1864, 2610] },
  dead:    { c: [-1050, 13200], r: -3, k: 1050 / 1424, size: [1424, 1712] },
};
const ORDER = Object.keys(IT);
const TABLE = [-3000, -3000, 3000, 14700];               // the light panel (world)
const toW = (it, p) => { const o = rot([(p[0] - it.size[0] / 2) * it.k, (p[1] - it.size[1] / 2) * it.k], it.r * Math.PI / 180); return [it.c[0] + o[0], it.c[1] + o[1]]; };

// places on the objects (texture px)
const G_HEAD = [2760, 430], G_EYE = [2840, 345], G_BODY = [1500, 1350];
const C_TITLE = [1320, 3300];
const C_BANDS = [[860, 2905, 1735, 3110], [1075, 3190, 1270, 3305], [560, 3335, 2070, 3675]];   // TOWNSITE / OF / CAMPION
const P_FACE = [770, 800], LY_FACE = [1100, 330];
// boxes (texture px: x0, y0, x1, y1) that the crop corners close on, measured on the textures
const G_HEADBOX = [2570, 150, 3110, 520], P_BOX = [235, 130, 1005, 1135], LY_BOX = [945, 60, 1335, 565], LEWIS_BOX = [275, 160, 720, 290];
const TRUCK_GUN = [560, 175];
const LENS_RW = 450, MAG = 2.5;

// ---------------- camera ----------------
// fr(p, z, y): the camera centre that puts world point p at screen (540, y) at zoom z
const fr = (p, z, y = 960, dx = 0) => [p[0] - dx / z, p[1] + (960 - y) / z];
const gHead = toW(IT.gould, G_HEAD), gEye = toW(IT.gould, G_EYE);
const cTitle = toW(IT.campion, C_TITLE);
const pFace = toW(IT.pearce, P_FACE), lyFace = toW(IT.lyons, LY_FACE);
const PLATE = fr(IT.gould.c, 0.215, 800);
const CAM = [
  // t, centre, zoom, roll (deg)
  [0.0, gHead, 1.55, 0],
  [T.rise1, gHead, 1.55, 0],
  [T.rise1 + 1.3, PLATE, 0.215, -1.0],
  [T.drop2 - 0.95, add2(PLATE, [0, 40]), 0.218, -0.8],
  [T.drop2, fr(cTitle, 0.30, 980), 0.30, 1.2],
  [T.dive2 + 1.0, fr(cTitle, 1.0, 900), 1.0, 1.6],
  [T.rise2, fr(cTitle, 1.0, 900), 1.0, 1.6],
  [T.lift2, fr(cTitle, 0.30, 980), 0.30, 1.0],
  [T.fallow + 1.0, fr(IT.fallow.c, 0.62, 1080), 0.62, -2.5],
  [T.pearce, fr(IT.fallow.c, 0.645, 1080, 12), 0.645, -2.9],
  [T.pearce + 1.1, fr(pFace, 0.56, 860), 0.56, 1.5],
  [T.haan + 0.5, fr(pFace, 0.66, 840), 0.66, 2.0],
  [T.drop4 - 0.95, fr(pFace, 0.675, 836), 0.675, 2.1],
  [T.drop4, fr(IT.lewis.c, 0.40, 930), 0.40, -1.5],
  [T.dive4 + 1.0, fr(IT.lewis.c, 0.9, 930), 0.9, -1.0],
  [T.rise4, fr(IT.lewis.c, 0.9, 930), 0.9, -0.8],
  [T.lift4, fr(IT.lewis.c, 0.40, 930), 0.40, -0.2],
  [T.drop5, fr(IT.dam.c, 0.36, 930), 0.36, 1.2],
  [T.dive5 + 1.0, fr(IT.dam.c, 0.9, 930), 0.9, 1.0],
  [T.rise5, fr(IT.dam.c, 0.9, 930), 0.9, 0.8],
  [T.lift5, fr(IT.dam.c, 0.40, 960), 0.40, 0],
  [T.drop7, fr(IT.truck.c, 0.40, 930), 0.40, 1.2],
  [T.dive7 + 1.0, fr(IT.truck.c, 0.9, 930), 0.9, 1.0],
  [T.rise7, fr(IT.truck.c, 0.9, 930), 0.9, 0.8],
  [T.lift7, fr(IT.truck.c, 0.40, 960), 0.40, 0],
  [T.emus, fr(IT.emus.c, 0.80, 900), 0.80, -2.0],
  [T.quote, fr(IT.emus.c, 0.88, 900), 0.88, -2.6],
  [T.quote + 0.8, fr(IT.emus.c, 0.50, 1040), 0.50, -1.0],
  [T.lyons, fr(add2(IT.emus.c, [900, 900]), 0.38, 1000), 0.38, 0],
  [T.lyons + 1.3, fr(lyFace, 0.5, 820), 0.5, 1.5],
  [T.medal + 0.9, fr(lyFace, 0.58, 800), 0.58, 2.0],
  [T.dead - 1.0, fr(lyFace, 0.595, 796), 0.595, 2.1],
  [T.dead, fr(IT.dead.c, 0.55, 1010), 0.55, -2.0],
  [T.verdict, fr(IT.dead.c, 0.62, 1010), 0.62, -2.6],
  [T.pull, fr(IT.dead.c, 0.63, 1010), 0.63, -2.7],
  [T.pull + 2.3, [0, 5850], 0.105, 0],
  [T.back, [0, 5750], 0.107, 0],
  [T.back + 2.6, PLATE, 0.215, -1.0],
  [DUR, add2(PLATE, [0, -20]), 0.224, -1.0],
];
const camC = track2(CAM.map(k => [k[0], k[1]]));
const camLZ = track(CAM.map(k => [k[0], Math.log(k[2])]));
const camR = track(CAM.map(k => [k[0], k[3]]));
const camAt = t => ({ c: camC(t), z: Math.exp(camLZ(t)), th: camR(t) * Math.PI / 180 });
function w2s(w, cam) { const d = rot([(w[0] - cam.c[0]) * cam.z, (w[1] - cam.c[1]) * cam.z], cam.th); return [W / 2 + d[0], H / 2 + d[1]]; }

// ---------------- the loupe ----------------
// each dive: where the loupe sits (a world point, or a track for the hunt), when it lands / lifts, and the inside of the lens
// (scale S in screen px per world unit, centre C in world) as tracks that start and end at the physical loupe (S = zoom × 2.5)
function dive(lw, tDrop, tLift, keysS, keysC, mag = MAG) {
  const LW = typeof lw === 'function' ? lw : () => lw;
  const ph = t => camAt(t).z * mag;
  return { LW, tDrop, tLift, mag, S: track([[tDrop, ph(tDrop)], ...keysS, [tLift, ph(tLift)]]), C: track2([[tDrop, LW(tDrop)], ...keysC, [tLift, LW(tLift)]]) };
}
const D1 = dive(gHead, -1, T.lift1, [[0, 1.42], [T.rise1, 1.62]], [[0, gHead], [T.rise1, gEye]]);
const D2 = dive(cTitle, T.drop2, T.lift2, [[T.dive2, 0.75], [T.dive2 + 1.0, 0.55], [T.rise2, 0.57]], [[T.dive2, cTitle], [T.rise2, add2(cTitle, [40, 0])]]);
const D4 = dive(IT.lewis.c, T.drop4, T.lift4, [[T.dive4, 0.9], [T.dive4 + 1.0, 0.62], [T.rise4, 0.65]], [[T.dive4, IT.lewis.c], [T.rise4, add2(IT.lewis.c, [-60, 10])]]);
const D5 = dive(IT.dam.c, T.drop5, T.lift5, [[T.dive5, 0.85], [T.dive5 + 1.0, 0.58], [T.rise5, 0.60]], [[T.dive5, IT.dam.c], [T.rise5, add2(IT.dam.c, [50, 0])]]);
// the truck: the sight stays put in the lens while the print bounces under it, as on the rough road
const truckGun = toW(IT.truck, TRUCK_GUN);
const D7 = dive(truckGun, T.drop7, T.lift7, [[T.dive7, 0.85], [T.dive7 + 1.0, 0.60], [T.rise7, 0.62]], [[T.dive7, truckGun], [T.chase, add2(truckGun, [-20, 0])], [T.rise7, add2(truckGun, [-40, 0])]]);
const bumpAmt = t => ss(seg(t, T.bump, T.bump + 0.25)) * (1 - ss(seg(t, T.bumpEnd - 0.35, T.bumpEnd)));
const bounce = t => { const a = bumpAmt(t), P2 = 2 * Math.PI; return [a * (22 * Math.sin(P2 * 3.1 * t + 2) + 9 * Math.sin(P2 * 7.7 * t)), a * (58 * Math.sin(P2 * 4.3 * t) + 30 * Math.sin(P2 * 9.1 * t + 1) + 14 * Math.sin(P2 * 13.3 * t + 2.5))]; };
{ const base = D7.C; D7.C = t => add2(base(t), bounce(t)); }
const DIVES = [D1, D2, D4, D5, D7];

function shot(t) {
  const cam = camAt(t);
  let dv = null; for (const d of DIVES) if (t >= d.tDrop - 0.4 && t <= d.tLift + 0.4) dv = d;
  const st = { cam, t, on: 0, A: 0, lift: 1, ls: [0, 0], R: 0, S: 1, ic: [0, 0], k: 0.16, dive: dv };
  if (dv) {
    const inn = seg(t, dv.tDrop - 0.4, dv.tDrop), out = seg(t, dv.tLift, dv.tLift + 0.4);
    st.on = 1; st.A = eo(inn) * (1 - ss(out)); st.lift = 1 + 0.35 * (1 - eo(inn)) + 0.35 * eo(out);
    const tt = clamp(t, dv.tDrop, dv.tLift);
    const lw = dv.LW(tt);
    st.ls = w2s(lw, cam); st.R = LENS_RW * cam.z * st.lift;
    st.S = dv.S(tt); st.ic = dv.C(tt);
    if (t < dv.tDrop || t > dv.tLift) { st.S = cam.z * dv.mag * st.lift; st.ic = lw; }
    // the lens flattens (k → 0) while we are pushed in, so straight lines read straight
    const push = dv === D1 ? 1 - ss(seg(t, T.rise1 + 0.2, T.lift1)) : ss(seg(t, dv.tDrop + 0.5, dv.tDrop + 1.3)) * (1 - ss(seg(t, dv.tLift - 0.7, dv.tLift)));
    st.k = 0.16 * (1 - 0.75 * push);
  }
  return st;
}
// inside the lens: world point -> screen
function int2s(w, st) {
  const q = [(w[0] - st.ic[0]) * st.S, (w[1] - st.ic[1]) * st.S];
  const r = rot(q, st.cam.th); return [st.ls[0] + r[0], st.ls[1] + r[1]];
}

// ---------------- WebGL ----------------
const cv = document.getElementById('gl');
const gl = cv.getContext('webgl2', { preserveDrawingBuffer: true, antialias: false });
const ov = document.getElementById('ov').getContext('2d');
const VS = `#version 300 es
in vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }`;
const itemCode = ORDER.map(n => `
  { vec2 sz = vec2(textureSize(t_${n}, 0)); vec2 lp = rot(w - u_${n}.xy, -u_${n}.z) / u_${n}.w;
    vec2 q = abs(lp) - sz * 0.5; float d = max(q.x, q.y) * u_${n}.w;
    if (d > 0. && d < 70.) { float s = 1. - d / 70.; col *= 1. - 0.13 * s * s * uLight; }
    if (d <= 0.) {
      vec2 uv = (lp + sz * 0.5) / sz; vec3 tx = tg(t_${n}, uv, fp / u_${n}.w).rgb;
      vec3 Li = ${n === 'gould' ? 'max(L, keepLight(w))' : 'L'};
      float lit = ${n === 'campion' ? `max(band(uv * sz, vec4(${C_BANDS[0].join('.,')}.), uLitC.x, 26.), max(band(uv * sz, vec4(${C_BANDS[1].join('.,')}.), uLitC.y, 22.), band(uv * sz, vec4(${C_BANDS[2].join('.,')}.), uLitC.z, 30.)))` : '0.'};
      float dim = ${n === 'campion' ? 'uDimC' : '0.'};
      col = printed(Li, tx, d, lit, dim);
    } }`).join('');
const FS = `#version 300 es
precision highp float;
uniform sampler2D ${ORDER.map(n => 't_' + n).join(', ')};
uniform vec4 ${ORDER.map(n => 'u_' + n).join(', ')};
uniform vec2 uCam; uniform float uZ, uRot, uT, uLight, uKeep;
uniform vec2 uLensC; uniform float uLensR, uLensOn, uLensA, uLift;
uniform vec2 uIntC; uniform float uS, uK, uSceneDim, uDimC;
uniform vec3 uLitC;
out vec4 o;
float h21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x), f.y); }
vec2 rot(vec2 v, float a){ float c=cos(a), s=sin(a); return vec2(c*v.x-s*v.y, s*v.x+c*v.y); }
vec4 tg(sampler2D t, vec2 uv, float fpx){ vec2 sz = vec2(textureSize(t, 0)); vec2 f = vec2(fpx)/sz; return textureGrad(t, uv, vec2(f.x, 0.), vec2(0., f.y)); }
float band(vec2 px, vec4 b, float p, float fe){                 // a line of lettering lit left to right up to progress p
  float ex = smoothstep(b.x - 40., b.x + 10., px.x) * (1. - smoothstep(mix(b.x, b.z, p) - 10., mix(b.x, b.z, p) + 50., px.x));
  float ey = smoothstep(b.y - fe, b.y + fe*0.33, px.y) * (1. - smoothstep(b.w - fe*0.33, b.w + fe, px.y));
  return ex * ey * step(0.001, p);
}
float gouldDist(vec2 w){ vec2 sz = vec2(textureSize(t_gould, 0)); vec2 lp = rot(w - u_gould.xy, -u_gould.z) / u_gould.w; vec2 q = abs(lp) - sz*0.5; return max(q.x, q.y) * u_gould.w; }
vec3 keepLight(vec2 w){ return vec3(0.955, 0.962, 0.972) * uKeep * (1. - 0.05*vn(w*0.004)); }
vec3 lightTable(vec2 w){
  vec2 lo = vec2(${TABLE[0]}., ${TABLE[1]}.), hi = vec2(${TABLE[2]}., ${TABLE[3]}.);
  vec2 d = min(w - lo, hi - w); float e = min(d.x, d.y);
  vec2 cd = (w - (lo + hi)*0.5) / (hi - lo);
  float L = (1. - 0.18*dot(cd, cd)) + (vn(w*0.02) - 0.5)*0.010 + (vn(w*0.0028) - 0.5)*0.014;
  vec3 lit = vec3(0.966, 0.975, 0.986)*L*uLight + vec3(0.032, 0.034, 0.037)*(1. - uLight);
  if (uKeep > 0.) { float g = gouldDist(w); lit += vec3(0.42, 0.43, 0.45) * exp(-max(g, 0.) / 230.) * uKeep * (1. - uLight) * 0.55; }
  vec3 frame = vec3(0.33, 0.34, 0.35) + 0.05*vn(vec2(w.x*0.4, w.y*0.002)) - 0.14*smoothstep(0., 200., e + 200.);
  vec3 desk = vec3(0.055, 0.058, 0.062) + 0.012*vn(w*0.003);
  return e > 0. ? lit : (e > -200. ? frame : desk);
}
// a print or a sheet of paper on the light: its colour is transmission (scan × light); paper glows warm at the edge, a thin darker
// rim where the edge is cut; a lit line of lettering gets darker ink and brighter paper, the rest can dim
vec3 printed(vec3 L, vec3 tx, float d, float lit, float dim){
  vec3 base = L * tx * 0.985 + vec3(0.012);
  float edge = smoothstep(-26., 0., d);
  base *= mix(vec3(1.), vec3(1.035, 0.99, 0.92), edge * 0.7);
  base *= 1. - 0.22 * smoothstep(-5., 0., d);
  vec3 ink = L * pow(tx, vec3(1.7)) * 1.16;
  return mix(base * mix(1., 0.6, dim), ink, lit);
}
float speck(vec2 p, float cell, float thr){
  vec2 g = floor(p/cell), f = p/cell - g;
  if (h21(g) < thr) return 0.;
  vec2 c = vec2(.2) + .6*vec2(h21(g+3.1), h21(g+7.7)); float r = .05 + .12*h21(g+1.3);
  return smoothstep(r, r*.35, length(f - c));
}
vec3 scene(vec2 w, bool interior, float fp){
  vec3 L = lightTable(w), col = L;
  ${itemCode}
  float dd = speck(w, 60., 0.955)*0.5 + speck(w + 31., 17., 0.975)*0.35;
  col *= 1. - dd*(interior ? 0.5 : 0.75)*0.55;
  return col;
}
void main(){
  vec2 res = vec2(${W}., ${H}.);
  vec2 s = vec2(gl_FragCoord.x, res.y - gl_FragCoord.y);
  vec2 w = uCam + rot(s - res*0.5, -uRot) / uZ;
  vec2 dl = s - uLensC; float r = length(dl), rho = r / max(uLensR, 1.);
  vec3 table = scene(w, false, 1. / uZ);
  vec3 col = table * (1. - uSceneDim);
  if (uLensOn > .5){
    vec2 sd = s - (uLensC + vec2(26., 34.)*(uLift - 1.)*uLensR/120.);
    float sr = length(sd)/uLensR;
    vec3 under = col * (1. - 0.22*(uLift - 1.)/0.35*uLensA*smoothstep(1.55, 1.05, sr));
    vec3 lc;
    if (rho < 1.0){
      vec3 c3;
      for (int i=0;i<3;i++){
        float k = uK*(1. + float(i-1)*0.10);
        vec2 q = dl / (1. + k*rho*rho) * (1. - float(i-1)*0.004*uK/0.16);
        vec2 wi = uIntC + rot(q, -uRot) / uS;
        c3[i] = scene(wi, true, 1. / uS)[i];
      }
      lc = c3;
      lc *= 1. - 0.30*smoothstep(0.78, 1.0, rho);
      vec2 hp = dl/uLensR - vec2(-0.38, -0.46); lc += vec3(0.06)*exp(-dot(hp,hp)*7.);
      vec2 hp2 = dl/uLensR - vec2(0.42, 0.50); lc += vec3(0.025)*exp(-dot(hp2,hp2)*14.);
      lc *= 1. - uSceneDim;
    } else if (rho < 1.065){
      float u = (rho - 1.0)/0.065; vec2 nd = dl / max(r, 1.);
      float lit = max(0., dot(nd, normalize(vec2(-0.55, -0.83))));
      float bev = exp(-pow((u - 0.18)/0.09, 2.))*0.9 + exp(-pow((u - 0.85)/0.07, 2.))*0.5;
      lc = vec3(0.040, 0.042, 0.046) + vec3(0.62, 0.64, 0.66)*pow(lit, 5.)*bev + 0.05*bev + vn(vec2(atan(dl.y, dl.x)*180., u*4.))*0.02;
    } else if (rho < 1.30){
      float u = (rho - 1.065)/0.235;
      vec2 s2 = uLensC + dl*(0.955 + 0.045*u);
      vec2 w2 = uCam + rot(s2 - res*0.5, -uRot) / uZ;
      lc = scene(w2, false, 1. / uZ)*0.93*(1. - uSceneDim) + 0.035*uLight;
      lc *= 1. - 0.45*exp(-pow(u/0.05, 2.));
      lc += vec3(0.20, 0.21, 0.22)*exp(-pow((u - 0.93)/0.035, 2.))*uLight;
      lc *= 1. - 0.25*exp(-pow((u - 1.0)/0.015, 2.));
    } else {
      lc = under * (1. - (0.07*exp(-pow((rho - 1.31)/0.05, 2.)) + 0.03*exp(-pow((rho - 1.3)/0.25, 2.)))*(2. - uLift));
    }
    col = mix(under, lc, uLensA);
  }
  vec2 sv = (s - res*0.5) / vec2(760., 1250.);
  col *= 1. - 0.10*dot(sv, sv);
  float g = h21(s + fract(uT*24.*0.6180339)*vec2(311.7, 217.3)) - 0.5;
  col += g*0.016;
  o = vec4(clamp(col, 0., 1.), 1.);
}`;
function shd(type, src) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; }
const prog = gl.createProgram();
gl.attachShader(prog, shd(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, shd(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog);
if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
gl.useProgram(prog);
gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
const aLoc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(aLoc); gl.vertexAttribPointer(aLoc, 2, gl.FLOAT, false, 0, 0);
const U = n => gl.getUniformLocation(prog, n);
function tex(unit, src) {
  const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const ext = gl.getExtension('EXT_texture_filter_anisotropic'); if (ext) gl.texParameterf(gl.TEXTURE_2D, ext.TEXTURE_MAX_ANISOTROPY_EXT, 8);
  return t;
}
const img = src => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error('missing ' + src)); i.src = src; });

// ---------------- overlay ----------------
let TXT = [];                                       // text registry for readcheck (id, text, box)
function text(c, id, s, x, y, font, color, opt = {}) {
  c.font = font; c.fillStyle = color; c.textBaseline = 'alphabetic'; c.textAlign = opt.align || 'left';
  c.fillText(s, x, y);
  if (id && c.globalAlpha > 0.6) {
    const m = c.measureText(s), wdt = m.width, x0 = opt.align === 'right' ? x - wdt : opt.align === 'center' ? x - wdt / 2 : x;
    const tf = c.getTransform(), p0 = tf.transformPoint({ x: x0, y: y - m.actualBoundingBoxAscent }), p1 = tf.transformPoint({ x: x0 + wdt, y: y + m.actualBoundingBoxDescent });
    TXT.push({ id, text: opt.full || s, pass: !!opt.pass, x0: Math.min(p0.x, p1.x), y0: Math.min(p0.y, p1.y), x1: Math.max(p0.x, p1.x), y1: Math.max(p0.y, p1.y) });
  }
  c.textAlign = 'left';
}
const tw = (c, s, font) => { c.font = font; return c.measureText(s).width; };
function wipe(c, x, y, w, h, k) { c.beginPath(); c.rect(x, y, w * k, h); c.clip(); }
function ring(c, p, r, k, lw = 3, col = ORANGE) { c.strokeStyle = col; c.lineWidth = lw; c.beginPath(); c.arc(p[0], p[1], r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * k); c.stroke(); }
function dot(c, p, r = 4, col = ORANGE) { c.fillStyle = col; c.beginPath(); c.arc(p[0], p[1], r, 0, Math.PI * 2); c.fill(); }
function plate(c, x, y, w, h, a = 1) { c.fillStyle = `rgba(14,15,17,${0.78 * a})`; c.beginPath(); c.roundRect(x, y, w, h, 4); c.fill(); }
const vis = (t, t0, t1, fi = 0.35, fo = 0.3) => eo(seg(t, t0, t0 + fi)) * (1 - seg(t, t1, t1 + fo));

// subtitles: the caption strip, bottom centre, clear of the phone's own interface
const NOSUBS = /nosubs=1/.test(location.search);
function wrap(c, s, font, maxW) {
  c.font = font; const ws = s.split(' '), out = []; let cur = '';
  for (const w of ws) { const n = cur ? cur + ' ' + w : w; if (c.measureText(n).width > maxW && cur) { out.push(cur); cur = w; } else cur = n; }
  if (cur) out.push(cur); return out;
}
function subtitles(c, t) {
  if (NOSUBS) return;
  for (const q of SUBS) {
    if (t < q.t0 || t >= q.t1) continue;
    const a = Math.min(seg(t, q.t0, q.t0 + 0.1), 1 - seg(t, q.t1 - 0.1, q.t1));
    const F = '600 46px IN', ls = wrap(c, q.text, F, 900), lh = 60;
    const wm = Math.max(...ls.map(s => tw(c, s, F))) + 64, hh = ls.length * lh + 34, x0 = (W - wm) / 2, y0 = 1560 - hh;
    c.save(); c.globalAlpha = a;
    plate(c, x0, y0, wm, hh, 1.05);
    c.fillStyle = ORANGE; c.fillRect(x0, y0, 4, hh);
    ls.forEach((s, i) => text(c, null, s, W / 2, y0 + 17 + 46 + i * lh, F, 'rgba(252,252,249,0.99)', { align: 'center' }));
    c.restore();
  }
}

// world-anchored tags: catalogue number, title, date — they ride on the table, so they are marked as passing text
const TAGS = [
  ['gould', '01', 'EMU · J. GOULD, BIRDS OF AUSTRALIA', '1848', 0.8],
  ['campion', '02', 'TOWNSITE OF CAMPION · LANDS & SURVEYS W.A.', '1929', T.lift1],
  ['fallow', '03', 'FALLOW CAUSED BY EMUS', '1932', T.rise2],
  ['pearce', '04', 'SIR GEORGE PEARCE', 'c.1915', T.pearce],
  ['lewis', '05', 'LEWIS GUN CREW', 'NOV–DEC 1932', T.haan],
  ['dam', '06', 'SOLDIERS AT A DAM', 'NOV–DEC 1932', T.rise4],
  ['truck', '07', 'SGT McMURRAY & GNR O’HALLORAN', 'NOV–DEC 1932', T.rise5],
  ['emus', '08', 'EMUS COMING TO DRINK', 'NOV–DEC 1932', T.rise7],
  ['lyons', '09', 'JOSEPH LYONS', '1931', T.quote],
  ['dead', '10', 'THE LAND', '25.11.1932', T.medal],
];
// while a portrait carries its own label, its catalogue tag steps aside (the leader would cut through it)
const TAG_OFF = { pearce: () => [T.pearceLbl - 0.35, T.drop4 - 1.0], lyons: () => [T.lyonsLbl - 0.35, T.dead - 1.05] };
function tableTags(c, t, st) {
  const cam = st.cam;
  for (const [n, no, title, date, t0] of TAGS) {
    const it = IT[n];
    let a = eo(seg(t, t0, t0 + 0.6)) * (n === 'gould' ? 1 : 1 - seg(t, T.off, T.off + 0.4));
    if (TAG_OFF[n]) { const [h0, h1] = TAG_OFF[n](); a *= 1 - vis(t, h0, h1, 0.3, 0.4); }
    if (a <= 0) continue;
    const p = w2s(toW(it, [0, -34 / it.k]), cam);
    c.save(); c.translate(p[0], p[1]); c.rotate(cam.th + it.r * Math.PI / 180);
    const sc = clamp(cam.z / 0.34, 0.42, 1.5); c.scale(sc, sc); c.globalAlpha = a;
    const lit = st.on && Math.hypot(p[0] - st.ls[0], p[1] - st.ls[1]) < st.R * 1.32;
    if (!lit) {
      text(c, `tag-${n}a`, no, 0, 0, '500 24px PM', ORANGE, { pass: true });
      text(c, `tag-${n}b`, title, 44, 0, '500 22px PM', INK, { pass: true });
      text(c, `tag-${n}c`, date, 44 + tw(c, title, '500 22px PM') + 18, 0, '400 22px PM', 'rgba(21,23,26,0.66)', { pass: true });
    }
    c.restore();
  }
}

// a label pinned to a point: anchor dot and ring, a leader, then the text block (above, or below with dir = 1)
function annot(c, t, t0, tOut, id, a, rise, align, lines, dir = -1) {
  const k = seg(t, t0, t0 + 0.45), out = seg(t, tOut, tOut + 0.3); if (k <= 0 || out >= 1) return;
  c.save(); c.globalAlpha = 1 - out;
  const pr = 12 * eo(seg(t, t0, t0 + 0.25)); ring(c, a, pr, 1, 2.5); dot(c, a, 4);
  const b = [a[0], a[1] + dir * rise], lk = eo(seg(t, t0 + 0.08, t0 + 0.4));
  c.strokeStyle = ORANGE; c.lineWidth = 2.5; c.beginPath(); c.moveTo(a[0], a[1] + dir * pr); c.lineTo(a[0], lerp(a[1] + dir * pr, b[1], lk)); c.stroke();
  const tk = eo(seg(t, t0 + 0.35, t0 + 0.85));
  if (tk > 0) {
    const sizes = lines.map(l => parseFloat(l[0].split(' ')[1])), widths = lines.map(l => tw(c, l[2], l[0]));
    const hh = sizes.reduce((s, z) => s + z * 1.18, 0) + 30, wmax = Math.max(...widths) + 40;
    const x0 = align === 'left' ? b[0] - 6 : b[0] - wmax + 6, y0 = dir < 0 ? b[1] - hh : b[1];
    c.beginPath(); c.rect(align === 'left' ? x0 : x0 + wmax * (1 - tk), y0 - 4, wmax * tk, hh + 8); c.clip();
    plate(c, x0, y0, wmax, hh, 1);
    let y = y0 + 14;
    lines.forEach(([f, col, s, pass], j) => { y += sizes[j] * 1.0; text(c, `${id}${j}`, s, x0 + 20, y, f, col, { full: s, pass: !!pass }); y += sizes[j] * 0.18; });
  }
  c.restore();
}

// crop corners that close on a box (texture px) of an object; map: texture px -> screen (on the table or inside the lens)
function corners(c, t, t0, tOut, map, box, o = {}) {
  const k = eo(seg(t, t0, t0 + 0.45)), out = seg(t, tOut, tOut + 0.3); if (k <= 0 || out >= 1) return;
  const [x0, y0, x1, y1] = box, P = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(map);
  const cx = P.reduce((a, p) => a + p[0], 0) / 4, cy = P.reduce((a, p) => a + p[1], 0) / 4, sp = 1 + 0.3 * (1 - k);
  const Q = P.map(p => [cx + (p[0] - cx) * sp, cy + (p[1] - cy) * sp]);
  const arm = Math.max(22, 0.2 * Math.min(Math.hypot(Q[1][0] - Q[0][0], Q[1][1] - Q[0][1]), Math.hypot(Q[3][0] - Q[0][0], Q[3][1] - Q[0][1])));
  c.save(); c.globalAlpha = Math.min(1, k * 1.6) * (1 - out); c.strokeStyle = o.col || ORANGE; c.lineWidth = o.lw || 3.5; c.lineCap = 'square';
  c.beginPath();
  for (let i = 0; i < 4; i++) {
    const p = Q[i], a = Q[(i + 1) % 4], b = Q[(i + 3) % 4];
    const ua = [a[0] - p[0], a[1] - p[1]], ub = [b[0] - p[0], b[1] - p[1]], la = Math.hypot(...ua), lb = Math.hypot(...ub);
    c.moveTo(p[0] + ua[0] / la * arm, p[1] + ua[1] / la * arm); c.lineTo(p[0], p[1]); c.lineTo(p[0] + ub[0] / lb * arm, p[1] + ub[1] / lb * arm);
  }
  c.stroke(); c.restore();
}
const onTable = (it, cam) => p => w2s(toW(it, p), cam);
const inLens = (it, st) => p => int2s(toW(it, p), st);
const topMid = b => [(b[0] + b[2]) / 2, b[1]];

// a reading: label above, a big value, unit beside it, the source under it — in a dark plate, screen-anchored.
// o.right: x is the plate's right edge; o.final: the widest the value gets (a counter keeps its plate still)
function reading(c, t, id, x, y, lab, val, unit, src, t0, tOut, o = {}) {
  const k = vis(t, t0, tOut); if (k <= 0) return 0;
  const VF = '500 100px PM', UF = '600 38px IN';
  const vw = tw(c, o.final || val, VF), uw = unit ? tw(c, unit, UF) + 14 : 0;
  const w = Math.max(tw(c, lab, '500 26px PM'), vw + uw, src ? tw(c, src, '400 22px PM') : 0) + 52, h = src ? 228 : 192;
  if (o.right) x -= w;
  c.save(); c.globalAlpha = Math.min(1, k * 1.4); wipe(c, x - 4, y - 4, w + 8, h + 8, eo(k));
  plate(c, x, y, w, h, 1);
  text(c, `${id}-l`, lab, x + 26, y + 46, '500 26px PM', DIMP);
  text(c, null, val, x + 22, y + 150, VF, o.col || ORANGE);
  if (unit) text(c, `${id}-u`, unit, x + 26 + vw + 14, y + 148, UF, PAPER);
  if (src) text(c, `${id}-s`, src, x + 26, y + 200, '400 22px PM', 'rgba(250,250,247,0.5)');
  c.restore();
  if (k > 0.6 && !o.counting) TXT.push({ id: `${id}-v`, text: val, x0: x + 22, y0: y + 76, x1: x + 22 + vw, y1: y + 152 });
  return k;
}
// a small plate with one or two lines, screen-anchored
function note(c, t, id, x, y, lines, t0, tOut) {
  const k = vis(t, t0, tOut); if (k <= 0) return;
  const sizes = lines.map(l => parseFloat(l[0].split(' ').find(p => p.endsWith('px')))), w = Math.max(...lines.map(l => tw(c, l[2], l[0]))) + 52;
  const h = sizes.reduce((a, z) => a + z * 1.25, 0) + 26;
  c.save(); c.globalAlpha = Math.min(1, k * 1.4); wipe(c, x - 4, y - 4, w + 8, h + 8, eo(k));
  plate(c, x, y, w, h, 1);
  let yy = y + 13; lines.forEach(([f, col, s], j) => { yy += sizes[j] * 1.02; text(c, `${id}${j}`, s, x + 26, yy, f, col); yy += sizes[j] * 0.23; });
  c.restore();
}

function overlay(t, st) {
  const c = ov; TXT = [];
  c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, W, H);
  const cam = st.cam;
  c.save();
  if (st.on && st.A > 0.5) { c.beginPath(); c.rect(0, 0, W, H); c.arc(st.ls[0], st.ls[1], st.R * 1.31, 0, Math.PI * 2, true); c.clip('evenodd'); }
  tableTags(c, t, st);
  c.restore();

  // 1 — the enemy, named (below the plate, while the camera holds)
  if (t > T.lift1 - 0.4 && t < T.drop2) {
    const feet = w2s(toW(IT.gould, [1900, 2680]), cam);
    corners(c, t, T.lift1 - 0.3, T.drop2 - 1.05, onTable(IT.gould, cam), G_HEADBOX);
    annot(c, t, T.lift1 - 0.3, T.drop2 - 0.5, 'emu', feet, 130, 'left', [
      ['500 26px PM', DIMP, 'DROMAIUS NOVAEHOLLANDIAE', true],
      ['600 72px IN', PAPER, 'The emu'],
    ], 1);
  }
  // 2 — Campion: the plan's lettering lit and underlined; where it is; who farmed it
  if (st.dive === D2) {
    const k = vis(t, T.lit2 + 0.7, T.rise2 - 0.2);
    if (k > 0) {
      const b0 = C_BANDS[2], u = eo(seg(t, T.lit2 + 0.7, T.lit2 + 1.2));
      const a = int2s(toW(IT.campion, [b0[0], b0[3] + 40]), st), b = int2s(toW(IT.campion, [lerp(b0[0], b0[2], u), b0[3] + 40]), st);
      c.save(); c.globalAlpha = k; c.strokeStyle = ORANGE; c.lineWidth = 5; c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.stroke(); c.restore();
    }
  }
  note(c, t, 'wa', 60, 196, [['500 30px PM', PAPER, 'WHEATBELT · WESTERN AUSTRALIA']], T.lit2 + 0.3, T.lift2 + 0.45);
  note(c, t, 'set', 60, 292, [['500 26px PM', DIMP, 'AFTER 1918 · SOLDIER SETTLEMENT'], ['600 48px IN', PAPER, 'Land for ex-soldiers']], T.settle, T.lift2 + 0.45);
  note(c, t, 'dep', 60, 432, [['500 26px PM', DIMP, '1929–32 · THE GREAT DEPRESSION'], ['600 48px IN', PAPER, 'Wheat prices falling']], T.dep, T.lift2 + 0.45);
  if (t > T.fall && t < T.lift2 + 0.8) {                     // a falling line under the note, drawn as the voice says it
    const k = eo(seg(t, T.fall, T.fall + 0.6)), a = 1 - seg(t, T.lift2 + 0.45, T.lift2 + 0.75);
    c.save(); c.globalAlpha = a; c.strokeStyle = ORANGE; c.lineWidth = 4; c.lineJoin = 'round'; c.beginPath();
    const pts = [[640, 452], [680, 464], [712, 458], [752, 488], [786, 482], [830, 522]]; const n = 1 + (pts.length - 1) * k;
    c.moveTo(...pts[0]); for (let i = 1; i < n; i++) c.lineTo(...pts[Math.min(i, pts.length - 1)]);
    const f = n - Math.floor(n), i0 = Math.floor(n) - 1; if (f > 0 && i0 + 1 < pts.length) c.lineTo(lerp(pts[i0][0], pts[i0 + 1][0], f), lerp(pts[i0][1], pts[i0 + 1][1], f));
    c.stroke(); c.restore();
  }
  // 3 — 20,000 emus; the wheat
  reading(c, t, 'r20k', 60, 200, 'ARRIVED · 1932', '≈' + fmt(20000 * eio(seg(t, T.c20k, T.c20kEnd + 0.1))), 'EMUS', 'Johnson 2006', T.c20k - 0.3, T.pearce + 0.2, { final: '≈20,000', counting: t < T.c20kEnd + 0.1 });
  const struck = (id, y, t0, tS, label, verdict) => {             // a dark row: the thing, struck through, and what happened to it
    if (t < t0 - 0.2 || t > T.pearce + 1.0) return;
    const k = vis(t, t0, T.pearce + 0.6);
    c.save(); c.globalAlpha = k; const x = 60;
    plate(c, x, y, 600, 92, 1);
    text(c, id, label, x + 26, y + 62, '600 44px IN', PAPER);
    const sk = eo(seg(t, tS, tS + 0.3)), lw = tw(c, label, '600 44px IN') + 16;
    c.strokeStyle = ORANGE; c.lineWidth = 7; c.beginPath(); c.moveTo(x + 18, y + 46); c.lineTo(x + 18 + lw * sk, y + 46); c.stroke();
    if (sk >= 1) text(c, id + '2', verdict, x + 40 + lw, y + 60, '500 38px PM', ORANGE);
    c.restore();
  };
  struck('wheat', 446, T.crop, T.wheat + 0.1, 'WHEAT CROP', 'EATEN');
  struck('fence', 552, T.fence, T.fence + 0.35, 'FENCES', 'BROKEN');
  // 4 — the minister says yes
  if (t > T.pearceLbl - 0.1 && t < T.drop4) {
    const map = onTable(IT.pearce, cam), a = map(topMid(P_BOX));
    corners(c, t, T.pearceLbl - 0.15, T.drop4 - 1.0, map, P_BOX);
    annot(c, t, T.pearceLbl, T.drop4 - 1.0, 'pea', a, Math.max(40, a[1] - 440), 'right', [
      ['600 50px IN', PAPER, 'Sir George Pearce'],
      ['400 32px IN', 'rgba(250,250,247,0.85)', 'Minister for Defence'],
    ]);
    const tk = seg(t, T.haan, T.haan + 0.35);
    if (tk > 0) {                                     // pinned to the portrait (upper right, over its dark ground), so it travels with it
      const q = w2s(toW(IT.pearce, [1150, 640]), cam);
      c.save(); c.globalAlpha = 1 - seg(t, T.drop4 - 0.45, T.drop4 - 0.15);
      c.strokeStyle = ORANGE; c.lineWidth = 12; c.lineCap = 'round'; c.beginPath();
      const p1 = [q[0] - 90, q[1]], p2 = [q[0] - 40, q[1] + 52], p3 = [q[0] + 80, q[1] - 80];
      c.moveTo(...p1); if (tk < 0.35) c.lineTo(lerp(p1[0], p2[0], tk / 0.35), lerp(p1[1], p2[1], tk / 0.35)); else { c.lineTo(...p2); c.lineTo(lerp(p2[0], p3[0], (tk - 0.35) / 0.65), lerp(p2[1], p3[1], (tk - 0.35) / 0.65)); }
      c.stroke(); c.lineCap = 'butt';
      if (tk >= 1) { plate(c, q[0] - 150, q[1] + 82, 236, 56, 1); text(c, 'haan', 'APPROVED', q[0] - 130, q[1] + 122, '500 34px PM', ORANGE); }
      c.restore();
    }
  }
  // 5 — the guns
  if (st.dive === D4) {
    corners(c, t, T.guns, T.rise4 - 0.3, inLens(IT.lewis, st), LEWIS_BOX);
  }
  reading(c, t, 'guns', 50, 190, 'ARMED WITH', '2', 'LEWIS GUNS', '', T.guns, T.nov2 - 0.15);
  note(c, t, 'nov2', 50, 190, [['500 26px PM', DIMP, 'OPEN FIRE'], ['500 58px PM', PAPER, '2 NOV 1932']], T.nov2, T.rise4 + 0.1);
  reading(c, t, 'rnds', 1030, 190, 'AMMUNITION', fmt(10000 * eio(seg(t, T.rounds, T.rounds + 0.8))), 'ROUNDS', '', T.rounds - 0.1, T.rise4 + 0.1, { right: true, final: '10,000', counting: t < T.rounds + 0.8 });
  // 6 — the ambush: two readings held side by side, then the jam
  reading(c, t, 'r1000', 50, 190, 'SIGHTED · 4 NOV 1932', '1,000+', '', 'emus, heading for the dam', T.c1000, T.rise5 + 0.1, { col: PAPER });
  reading(c, t, 'r12', 1030, 190, 'BROUGHT DOWN', '12', '', 'then…', T.c12, T.rise5 + 0.1, { right: true });
  {
    const k = seg(t, T.jam, T.jam + 0.16), out = seg(t, T.rise5, T.rise5 + 0.3);
    if (k > 0 && out < 1) {
      c.save(); c.globalAlpha = (1 - out) * Math.min(1, k * 2);
      c.translate(540, 1150); c.rotate(-0.13); const sc = 1.45 - 0.45 * eo(k); c.scale(sc, sc);
      c.strokeStyle = ORANGE; c.lineWidth = 8; c.beginPath(); c.roundRect(-300, -74, 600, 128, 10); c.stroke();
      c.lineWidth = 3; c.beginPath(); c.roundRect(-286, -60, 572, 100, 6); c.stroke();
      text(c, k >= 1 ? 'jam' : null, 'GUN JAMMED', 0, 22, '800 78px IN', ORANGE, { align: 'center' });
      c.restore();
    }
  }
  // 7 — the truck: a sight fixed in the lens; the picture bounces under it; not one shot
  if (st.dive === D7) {
    const k = vis(t, T.truck, T.rise7 - 0.1);
    if (k > 0) {
      c.save(); c.globalAlpha = k; c.strokeStyle = ORANGE; c.lineWidth = 3;
      const p = st.ls, r = st.R * 0.34, g = r * 0.3, sk = eo(seg(t, T.truck, T.truck + 0.4));
      c.beginPath(); c.moveTo(p[0] - r * sk, p[1]); c.lineTo(p[0] - g, p[1]); c.moveTo(p[0] + g, p[1]); c.lineTo(p[0] + r * sk, p[1]);
      c.moveTo(p[0], p[1] - r * sk); c.lineTo(p[0], p[1] - g); c.moveTo(p[0], p[1] + g); c.lineTo(p[0], p[1] + r * sk); c.stroke();
      c.lineWidth = 2; c.beginPath(); c.arc(p[0], p[1], r * 0.62 * sk, 0, Math.PI * 2); c.stroke();
      c.restore();
    }
  }
  note(c, t, 'trk', 50, 190, [['500 26px PM', DIMP, 'THE NEXT IDEA'], ['600 50px IN', PAPER, 'A Lewis gun on a truck']], T.truck, T.shots - 0.45);
  reading(c, t, 'shots', 50, 190, 'SHOTS FIRED', '0', '', 'too bumpy', T.shots, T.rise7 + 0.2);
  // 8 — guerrilla: nothing in range; the lookout, in the observers' own words
  reading(c, t, 'tgt', 60, 200, 'IN RANGE', '0', 'TARGETS', '', T.hunt0, T.look - 0.1, { col: PAPER });
  {
    const k = vis(t, T.look, T.quote - 0.1, 0.4, 0.35);
    if (k > 0) {
      c.save(); c.globalAlpha = Math.min(1, k * 1.4); wipe(c, 46, 186, 988, 420, eo(k));
      const x = 50, y = 190, w = 980, h = 408, ql = ['“Each pack seems to have', 'its own leader now — a big', 'black-plumed bird which', 'stands fully six feet …”'];
      plate(c, x, y, w, h, 1.1); c.fillStyle = ORANGE; c.fillRect(x, y, 5, h);
      text(c, 'lk-h', 'THE LOOKOUT · AS ARMY OBSERVERS DESCRIBED IT', x + 36, y + 52, '500 24px PM', ORANGE);
      ql.forEach((s, i) => text(c, `lk${i}`, s, x + 36, y + 130 + i * 66, 'italic 400 54px CS', PAPER));
      text(c, 'lk-s', 'Sunday Herald, Sydney, 5 July 1953', x + 36, y + h - 24, '400 22px PM', 'rgba(250,250,247,0.55)');
      c.restore();
    }
  }
  note(c, t, 'guer', 60, 1222, [['italic 400 50px CS', PAPER, '“guerrilla tactics”'], ['400 22px PM', 'rgba(250,250,247,0.55)', 'D. L. SERVENTY, ORNITHOLOGIST']], T.guer, T.quote);
  // 8 — the major's own words
  {
    const k = vis(t, T.quote, T.quoteOut, 0.5, 0.4);
    if (k > 0) {
      c.save(); c.globalAlpha = k;
      const x = 80, y = 520, w = 920, ql = ['“They can face', 'machine guns with', 'the invulnerability', 'of tanks.”'];
      plate(c, x, y, w, 640, 1.15);
      c.fillStyle = ORANGE; c.fillRect(x, y, 5, 640);
      text(c, 'q-h', 'MAJ. G. P. W. MEREDITH · ROYAL AUSTRALIAN ARTILLERY', x + 40, y + 66, '500 22px PM', ORANGE);
      ql.forEach((s, i) => text(c, `q${i}`, s, x + 40, y + 170 + i * 92, 'italic 400 74px CS', PAPER));
      text(c, 'q-s', 'quoted in the Sunday Herald, Sydney, 5 July 1953', x + 40, y + 590, '400 23px PM', 'rgba(250,250,247,0.55)');
      c.restore();
    }
  }
  // 9 — parliament
  if (t > T.lyonsLbl - 0.1 && t < T.dead + 0.3) {
    const map = onTable(IT.lyons, cam), a = map(topMid(LY_BOX));
    corners(c, t, T.lyonsLbl - 0.15, T.dead - 1.05, map, LY_BOX);
    annot(c, t, T.lyonsLbl, T.dead - 1.05, 'ly', a, Math.max(40, a[1] - 470), 'right', [
      ['600 48px IN', PAPER, 'Joseph Lyons'],
      ['400 30px IN', 'rgba(250,250,247,0.85)', 'Prime Minister'],
    ]);
  }
  note(c, t, 'hor', 60, 196, [['500 30px PM', PAPER, 'HOUSE OF REPRESENTATIVES · NOV 1932']], T.lyonsLbl - 0.2, T.dead - 0.5);
  {
    const m = seg(t, T.medal, T.medal + 0.25), mo = seg(t, T.dead - 0.3, T.dead);
    if (m > 0 && mo < 1) {
      c.save(); c.globalAlpha = (1 - mo) * Math.min(1, m * 2); c.translate(810, 420); c.rotate(0.08); const sc = 1.3 - 0.3 * eo(m); c.scale(sc, sc);
      text(c, m >= 1 ? 'medal' : null, 'MEDAL?', 0, 0, '700 92px CS', ORANGE, { align: 'center' });
      c.restore();
    }
  }
  // 10 — the report
  {
    const k = vis(t, T.rep - 0.2, T.pull + 0.1);
    if (k > 0) {
      c.save(); c.globalAlpha = Math.min(1, k * 1.4); wipe(c, 50, 180, 980, 470, eo(k));
      const x = 60, y = 190, VF = '500 110px PM';
      plate(c, x, y, 960, 452, 1.1);
      text(c, 'rep-h', 'MAJOR MEREDITH’S REPORT · 10 DEC 1932', x + 28, y + 52, '500 26px PM', DIMP);
      const n1 = 986 * eio(seg(t, T.c986[0], T.c986[1] + 0.15)), n2 = 9860 * eio(seg(t, T.c9860[0], T.c9860[1] + 0.15));
      if (t > T.c986[0] - 0.1) { text(c, null, fmt(n1), x + 26, y + 168, VF, PAPER); text(c, 'rep-e', 'EMUS', x + 46 + tw(c, '986', VF), y + 164, '600 40px IN', PAPER); }
      if (t > T.c9860[0] - 0.1) { text(c, null, fmt(n2), x + 26, y + 300, VF, PAPER); text(c, 'rep-r', 'ROUNDS', x + 46 + tw(c, '9,860', VF), y + 296, '600 40px IN', PAPER); }
      const v = seg(t, T.verdict, T.verdict + 0.4);
      if (v > 0) {
        c.strokeStyle = ORANGE; c.lineWidth = 4; c.beginPath(); c.moveTo(x + 26, y + 336); c.lineTo(x + 26 + 900 * eo(v), y + 336); c.stroke();
        const v2 = seg(t, T.ten - 0.1, T.ten + 0.25);
        if (v2 > 0) { c.globalAlpha = Math.min(1, k * 1.4) * v2; text(c, 'rep-v', '= 10 ROUNDS PER EMU', x + 26, y + 412, '500 58px PM', ORANGE); }
      }
      text(c, null, 'figures as reported · via M. Johnson, J. Australian Studies 2006', x + 28, y + 444 - 8, '400 18px PM', 'rgba(250,250,247,0.45)');
      c.restore();
      if (k > 0.6) { if (t > T.c986[1] + 0.2) TXT.push({ id: 'rep-n1', text: '986', x0: 86, y0: 278, x1: 290, y1: 360 }); if (t > T.c9860[1] + 0.2) TXT.push({ id: 'rep-n2', text: '9,860', x0: 86, y0: 410, x1: 430, y1: 492 }); }
    }
  }
  // 12 — three more requests, three refusals
  {
    const k = vis(t, T.ask - 0.1, T.back + 0.2, 0.35, 0.4);
    if (k > 0) {
      c.save(); c.globalAlpha = Math.min(1, k * 1.4); wipe(c, 96, 296, 888, 420, eo(k));
      const x = 100, y = 300, w = 880, h = 410;
      plate(c, x, y, w, h, 1.1);
      text(c, 'ask-h', 'FARMERS ASK FOR THE ARMY AGAIN', x + 32, y + 56, '500 28px PM', DIMP);
      ['1934', '1943', '1948'].forEach((yr, i) => {
        const a = seg(t, T.ask + i * 0.32, T.ask + i * 0.32 + 0.25); if (a <= 0) return;
        const yy = y + 150 + i * 100; c.globalAlpha = Math.min(1, k * 1.4) * a;
        text(c, `ask${i}`, yr, x + 32, yy, '500 80px PM', PAPER);
        const r = seg(t, T.na + i * 0.12, T.na + i * 0.12 + 0.18);
        if (r > 0) {
          c.save(); c.translate(x + 560, yy - 28); c.rotate(-0.06); const sc = 1.35 - 0.35 * eo(r); c.scale(sc, sc); c.globalAlpha = Math.min(1, k * 1.4) * Math.min(1, r * 2);
          c.strokeStyle = ORANGE; c.lineWidth = 4; c.beginPath(); c.roundRect(-150, -38, 300, 76, 8); c.stroke();
          text(c, r >= 1 ? `na${i}` : null, 'REFUSED', 0, 17, '700 46px IN', ORANGE, { align: 'center' });
          c.restore();
        }
      });
      c.restore();
    }
  }
  // 13 — the title, under the last lit object
  {
    const k = eo(seg(t, T.title, T.title + 0.7));
    if (k > 0) {
      c.save(); c.globalAlpha = k;
      text(c, 'title', 'THE EMU WAR', W / 2, 1255, '700 104px CS', 'rgba(250,250,247,0.98)', { align: 'center' });
      c.fillStyle = ORANGE; c.fillRect(W / 2 - 180 * k, 1290, 360 * k, 3);
      text(c, 'title2', 'CAMPION, WESTERN AUSTRALIA · 1932', W / 2, 1346, '500 28px PM', 'rgba(250,250,247,0.72)', { align: 'center' });
      c.restore();
    }
  }
  subtitles(c, t);
}

// ---------------- sound events (exported by events.mjs for mix.py) ----------------
const EV = [];
const ev = (t, type, o = {}) => EV.push({ t: +t.toFixed(3), type, ...o });
[0.12, 0.32, 0.45].forEach(x => ev(x, 'starter')); ev(T.lightOn, 'hum_on');
for (const d of DIVES) { if (d.tDrop > 0) ev(d.tDrop, 'loupe_drop'); ev(d.tLift, 'loupe_lift'); }
ev(T.rise1 + 0.1, 'glide', { d: 1.2 }); ev(T.drop2 - 0.95, 'glide', { d: 0.95 }); ev(T.lift2 + 0.1, 'glide', { d: T.fallow + 1.0 - T.lift2 }); ev(T.pearce, 'glide', { d: 1.1 });
ev(T.drop4 - 0.95, 'glide', { d: 0.95 }); ev(T.lift4 - 0.1, 'glide', { d: T.drop5 - T.lift4 + 0.1 }); ev(T.lift5 - 0.1, 'glide', { d: T.drop7 - T.lift5 + 0.1 }); ev(T.lift7 - 0.1, 'glide', { d: T.emus - T.lift7 + 0.1 });
ev(T.lyons, 'glide', { d: 1.3 }); ev(T.medal + 0.9, 'glide', { d: T.dead - T.medal - 0.9 });
ev(T.pull, 'glide', { d: 2.3 }); ev(T.back, 'glide', { d: 2.6 });
[0, 1, 2].forEach(i => ev(T.lit2 + i * 0.32, 'lit'));
ev(T.lift1 - 0.3, 'tick'); ev(T.settle, 'tick'); ev(T.lit2 + 0.2, 'tick'); ev(T.dep, 'tick'); ev(T.fall, 'pen'); ev(T.pearceLbl, 'tick'); ev(T.guns, 'tick'); ev(T.nov2, 'tick');
ev(T.c1000, 'tick'); ev(T.c12, 'tick'); ev(T.truck, 'tick'); ev(T.shots, 'tick'); ev(T.hunt0, 'tick'); ev(T.lyonsLbl, 'tick'); ev(T.rep - 0.2, 'tick');
ev(T.bump, 'rattle', { d: T.bumpEnd - T.bump });
ev(T.c20k, 'count', { d: T.c20kEnd - T.c20k + 0.1 }); ev(T.rounds, 'count', { d: 0.8 }); ev(T.c986[0], 'count', { d: T.c986[1] - T.c986[0] + 0.15 }); ev(T.c9860[0], 'count', { d: T.c9860[1] - T.c9860[0] + 0.15 });
ev(T.crop, 'tick'); ev(T.wheat + 0.1, 'pen'); ev(T.fence + 0.35, 'pen'); ev(T.haan, 'pen'); ev(T.verdict, 'pen'); ev(T.jam, 'stamp'); ev(T.medal, 'stamp_soft');
[0, 1, 2].forEach(i => { ev(T.ask + i * 0.32, 'tick'); ev(T.na + i * 0.12, 'stamp_soft'); });
ev(T.look, 'paper'); ev(T.quote, 'paper'); ev(T.off, 'switch_off'); ev(T.title, 'title');
window.EV = EV;

// ---------------- page contract ----------------
function setU(st, t) {
  const cam = st.cam;
  gl.uniform2f(U('uCam'), ...cam.c); gl.uniform1f(U('uZ'), cam.z); gl.uniform1f(U('uRot'), cam.th); gl.uniform1f(U('uT'), t);
  const lo = T.lightOn, fo = t - T.off;
  let fl = t < 0.12 ? 0.0 : t < 0.22 ? 0.55 : t < 0.32 ? 0.08 : t < 0.45 ? 0.8 : t < lo ? 0.45 : 1.0;
  if (fo > 0) fl = fo < 0.1 ? 0.35 : fo < 0.18 ? 0.8 : fo < 0.3 ? 0.06 : fo < 0.42 ? 0.3 : 0.0;
  gl.uniform1f(U('uLight'), fl); gl.uniform1f(U('uKeep'), fo > 0 ? 1 : 0);
  gl.uniform2f(U('uLensC'), ...st.ls); gl.uniform1f(U('uLensR'), st.R); gl.uniform1f(U('uLensOn'), st.on); gl.uniform1f(U('uLensA'), st.A); gl.uniform1f(U('uLift'), st.lift);
  gl.uniform2f(U('uIntC'), ...st.ic); gl.uniform1f(U('uS'), st.S); gl.uniform1f(U('uK'), st.k);
  const sw = t0 => eio(seg(t, t0, t0 + 0.55));
  gl.uniform3f(U('uLitC'), sw(T.lit2), sw(T.lit2 + 0.32), sw(T.lit2 + 0.64));
  gl.uniform1f(U('uDimC'), ss(seg(t, T.lit2 - 0.2, T.lit2 + 0.5)) * (1 - ss(seg(t, T.rise2, T.lift2))));
  gl.uniform1f(U('uSceneDim'), 0.5 * ss(seg(t, T.quote - 0.1, T.quote + 0.5)) * (1 - ss(seg(t, T.quoteOut, T.quoteOut + 0.5))));
}
window.DUR = DUR;
window.render = t => {
  const st = shot(t);
  gl.viewport(0, 0, W, H); setU(st, t);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  overlay(t, st);
  gl.finish();
};
window.TEXTS = t => { window.render(t); return TXT; };
window.SHOT = t => { const s = shot(t); return { ls: s.ls, R: s.R, S: s.S, ic: s.ic, z: s.cam.z, c: s.cam.c, on: s.on, A: s.A }; };
async function load() {
  for (const f of ['400 20px PM', '500 20px PM', '400 20px IN', '500 20px IN', '600 20px IN', '800 20px IN', '400 20px CS', 'italic 400 20px CS', '700 20px CS']) await document.fonts.load(f);
  const ims = await Promise.all(ORDER.map(n => img('assets/tex/' + n + '.jpg')));
  ims.forEach((im, i) => {
    tex(i, im); gl.uniform1i(U('t_' + ORDER[i]), i);
    const it = IT[ORDER[i]];
    if (im.width !== it.size[0] || im.height !== it.size[1]) throw new Error(`${ORDER[i]}: texture ${im.width}x${im.height}, expected ${it.size}`);
    gl.uniform4f(U('u_' + ORDER[i]), it.c[0], it.c[1], it.r * Math.PI / 180, it.k);
  });
}
load().then(() => { window.render(0); window.READY = true; });
