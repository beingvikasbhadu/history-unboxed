// History Unboxed: the generic Archive Light Table film (format v1). Everything it shows comes from episode.js
// (written by engine/plan.py from the checked script, the vetted archive images and the voice's word timings):
// the items on the table, one shot per run of lines (hold or loupe dive), the marks (readings, notes, stamps, a quote),
// labels with crop corners, subtitles, the opening inside the loupe on the hero image and the switch-off ending.
// Its shader, loupe and marks come from the Emu War film (episodes/emu-war/film.js).
import { EP } from './episode.js';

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

// ---------------- the table (from episode.js) ----------------
const IT = EP.items, ORDER = EP.order, HERO = EP.hero, TABLE = EP.table, DUR = EP.DUR;
const toW = (it, p) => { const o = rot([(p[0] - it.size[0] / 2) * it.k, (p[1] - it.size[1] / 2) * it.k], it.r * Math.PI / 180); return [it.c[0] + o[0], it.c[1] + o[1]]; };
const LENS_RW = 450, MAG = 2.5, Z_DIVE = 0.88, Z_FAR = 0.42;
const itW = it => it.size[0] * it.k, itH = it => it.size[1] * it.k;
const boxC = it => toW(it, [(it.box[0] + it.box[2]) / 2, (it.box[1] + it.box[3]) / 2]);
const boxWH = it => [(it.box[2] - it.box[0]) * it.k, (it.box[3] - it.box[1]) * it.k];
const fitZ = it => Math.min(960 / itW(it), 820 / itH(it));
const sFor = (it, R) => clamp(1.45 * R / Math.max(...boxWH(it), 260), 0.45, 1.6 / it.k);   // lens scale that frames the key detail

// ---------------- camera ----------------
// fr(p, z, y): the camera centre that puts world point p at screen (540, y) at zoom z
const fr = (p, z, y = 960, dx = 0) => [p[0] - dx / z, p[1] + (960 - y) / z];
const hero = IT[HERO], zPlate = fitZ(hero) * 0.92, PLATE = fr(hero.c, zPlate, 820);
const O = EP.open, EN = EP.ending, SH = EP.shots;
const CAM = [[0, boxC(hero), 1.55, 0], [O.rise, boxC(hero), 1.55, 0], [O.rise + 1.3, PLATE, zPlate, -1.0]];
const DIVES = [];
let camAt = null;
function dive(lw, tDrop, tLift, keysS, keysC, mag = MAG) {
  const LW = typeof lw === 'function' ? lw : () => lw;
  return { LW, tDrop, tLift, mag, keysS, keysC, ph: t => camAt(t).z * mag };
}
SH.forEach((s, i) => {
  const it = IT[s.item], roll = (i % 2 ? 1 : -1) * 1.4;
  s.A = s.t0 + Math.min(1.0, Math.max(0.7, (s.t1 - s.t0) * 0.22));         // the glide in
  if (s.type === 'dive') {
    CAM.push([s.A, fr(it.c, Z_FAR, 930), Z_FAR, roll], [s.A + 1.45, fr(it.c, Z_DIVE, 930), Z_DIVE, roll * 0.7],
             [s.t1 - 0.55, fr(it.c, Z_DIVE, 930), Z_DIVE, roll * 0.6], [s.t1 - 0.02, fr(it.c, Z_FAR + 0.02, 950), Z_FAR + 0.02, roll * 0.2]);
    const sf = sFor(it, LENS_RW * Z_DIVE), bc = boxC(it);
    s.dv = dive(it.c, s.A, s.t1 - 0.05, [[s.A + 0.45, sf * 1.35], [s.A + 1.45, sf], [s.t1 - 0.55, sf * 1.04]],
                [[s.A + 0.45, it.c], [s.A + 1.45, bc], [s.t1 - 0.55, add2(bc, [25, 0])]]);
    DIVES.push(s.dv);
  } else {
    const z = fitZ(it);
    CAM.push([s.A, fr(it.c, z, 1000), z, roll], [s.t1 - 0.02, fr(it.c, z * 1.05, 1000), z * 1.05, roll * 1.3]);
  }
});
const zAll = Math.min(1000 / (TABLE[2] - TABLE[0]), 1800 / (TABLE[3] - TABLE[1]));
const tableC = [(TABLE[0] + TABLE[2]) / 2, (TABLE[1] + TABLE[3]) / 2];
CAM.push([EN.pull + 2.3, tableC, zAll, 0], [EN.back, add2(tableC, [0, -100]), zAll * 1.02, 0], [EN.back + 2.6, PLATE, zPlate, -1.0], [DUR, add2(PLATE, [0, -20]), zPlate * 1.04, -1.0]);
CAM.sort((a, b) => a[0] - b[0]);
const camC = track2(CAM.map(k => [k[0], k[1]]));
const camLZ = track(CAM.map(k => [k[0], Math.log(k[2])]));
const camR = track(CAM.map(k => [k[0], k[3]]));
camAt = t => ({ c: camC(t), z: Math.exp(camLZ(t)), th: camR(t) * Math.PI / 180 });
function w2s(w, cam) { const d = rot([(w[0] - cam.c[0]) * cam.z, (w[1] - cam.c[1]) * cam.z], cam.th); return [W / 2 + d[0], H / 2 + d[1]]; }

// ---------------- the loupe ----------------
// the opening: the loupe already on the hero's key detail; it rises on the reveal and lifts off
const sOpen = sFor(hero, LENS_RW * 1.55);
const D1 = dive(boxC(hero), -1, O.lift, [[0, sOpen], [O.rise, sOpen * 1.12]], [[0, boxC(hero)], [O.rise, boxC(hero)]]);
DIVES.unshift(D1);
for (const d of DIVES) {        // interior tracks start and end at the physical loupe (S = zoom × mag)
  d.S = track([[d.tDrop, d.ph(Math.max(0, d.tDrop))], ...d.keysS, [d.tLift, d.ph(d.tLift)]]);
  d.C = track2([[d.tDrop, d.LW(d.tDrop)], ...d.keysC, [d.tLift, d.LW(d.tLift)]]);
}
function shot(t) {
  const cam = camAt(t);
  let dv = null; for (const d of DIVES) if (t >= d.tDrop - 0.4 && t <= d.tLift + 0.4) dv = d;
  const st = { cam, t, on: 0, A: 0, lift: 1, ls: [0, 0], R: 0, S: 1, ic: [0, 0], k: 0.16, dive: dv };
  if (dv) {
    const inn = seg(t, dv.tDrop - 0.4, dv.tDrop), out = seg(t, dv.tLift, dv.tLift + 0.4);
    st.on = 1; st.A = eo(inn) * (1 - ss(out)); st.lift = 1 + 0.35 * (1 - eo(inn)) + 0.35 * eo(out);
    const tt = clamp(t, dv.tDrop, dv.tLift), lw = dv.LW(tt);
    st.ls = w2s(lw, cam); st.R = LENS_RW * cam.z * st.lift;
    st.S = dv.S(tt); st.ic = dv.C(tt);
    if (t < dv.tDrop || t > dv.tLift) { st.S = cam.z * dv.mag * st.lift; st.ic = lw; }
    const push = dv === D1 ? 1 - ss(seg(t, O.rise + 0.2, O.lift)) : ss(seg(t, dv.tDrop + 0.5, dv.tDrop + 1.3)) * (1 - ss(seg(t, dv.tLift - 0.7, dv.tLift)));
    st.k = 0.16 * (1 - 0.75 * push);
  }
  return st;
}
function int2s(w, st) { const q = [(w[0] - st.ic[0]) * st.S, (w[1] - st.ic[1]) * st.S]; const r = rot(q, st.cam.th); return [st.ls[0] + r[0], st.ls[1] + r[1]]; }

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
      vec3 Li = ${n === HERO ? 'max(L, keepLight(w))' : 'L'};
      float lit = 0.;
      float dim = 0.;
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
float heroDist(vec2 w){ vec2 sz = vec2(textureSize(t_${HERO}, 0)); vec2 lp = rot(w - u_${HERO}.xy, -u_${HERO}.z) / u_${HERO}.w; vec2 q = abs(lp) - sz*0.5; return max(q.x, q.y) * u_${HERO}.w; }
vec3 keepLight(vec2 w){ return vec3(0.955, 0.962, 0.972) * uKeep * (1. - 0.05*vn(w*0.004)); }
vec3 lightTable(vec2 w){
  vec2 lo = vec2(${TABLE[0]}., ${TABLE[1]}.), hi = vec2(${TABLE[2]}., ${TABLE[3]}.);
  vec2 d = min(w - lo, hi - w); float e = min(d.x, d.y);
  vec2 cd = (w - (lo + hi)*0.5) / (hi - lo);
  float L = (1. - 0.18*dot(cd, cd)) + (vn(w*0.02) - 0.5)*0.010 + (vn(w*0.0028) - 0.5)*0.014;
  vec3 lit = vec3(0.966, 0.975, 0.986)*L*uLight + vec3(0.032, 0.034, 0.037)*(1. - uLight);
  if (uKeep > 0.) { float g = heroDist(w); lit += vec3(0.42, 0.43, 0.45) * exp(-max(g, 0.) / 230.) * uKeep * (1. - uLight) * 0.55; }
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
  for (const q of EP.subs) {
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
    const x0 = clamp(align === 'left' ? b[0] - 6 : b[0] - wmax + 6, 24, W - 24 - wmax), y0 = dir < 0 ? b[1] - hh : b[1];   // never off screen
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

// catalogue tags ride on the table (passing text); a tag steps aside while its item carries a label
function tableTags(c, t, st) {
  const cam = st.cam;
  ORDER.forEach(n => {
    const it = IT[n];
    let a = eo(seg(t, it.tagAt, it.tagAt + 0.6)) * (n === HERO ? 1 : 1 - seg(t, EP.off, EP.off + 0.4));
    for (const s of SH) if (s.item === n && s.label) a *= 1 - vis(t, s.A - 0.15, s.t1 - 0.45, 0.3, 0.4);
    if (a <= 0) return;
    const p = w2s(toW(it, [0, -34 / it.k]), cam);
    c.save(); c.translate(p[0], p[1]); c.rotate(cam.th + it.r * Math.PI / 180);
    const sc = clamp(cam.z / 0.34, 0.42, 1.5); c.scale(sc, sc); c.globalAlpha = a;
    if (!(st.on && Math.hypot(p[0] - st.ls[0], p[1] - st.ls[1]) < st.R * 1.32)) {
      text(c, `tag-${n}a`, it.tag.no, 0, 0, '500 24px PM', ORANGE, { pass: true });
      text(c, `tag-${n}b`, it.tag.title, 44, 0, '500 22px PM', INK, { pass: true });
      if (it.tag.date) text(c, `tag-${n}c`, it.tag.date, 44 + tw(c, it.tag.title, '500 22px PM') + 18, 0, '400 22px PM', 'rgba(21,23,26,0.66)', { pass: true });
    }
    c.restore();
  });
}
const SLOT = { L: [50, 190, false], R: [1030, 190, true], L2: [50, 440, false] };
function numParts(v) { const m = /^(\D*)([\d,]*\d)(.*)$/.exec(v || ''); return m ? [m[1], +m[2].replace(/,/g, ''), m[3]] : null; }
function stamp(c, t, m, i) {
  const k = seg(t, m.t0, m.t0 + 0.16), out = seg(t, m.t1, m.t1 + 0.3); if (k <= 0 || out >= 1) return;
  c.save(); c.globalAlpha = (1 - out) * Math.min(1, k * 2);
  c.translate(540, 1180); c.rotate(i % 2 ? 0.09 : -0.12); const sc = 1.45 - 0.45 * eo(k); c.scale(sc, sc);
  const F = '800 76px IN', w = Math.min(980, tw(c, m.text, F) + 90);
  c.strokeStyle = ORANGE; c.lineWidth = 8; c.beginPath(); c.roundRect(-w / 2, -74, w, 128, 10); c.stroke();
  c.lineWidth = 3; c.beginPath(); c.roundRect(-w / 2 + 14, -60, w - 28, 100, 6); c.stroke();
  text(c, k >= 1 ? `st${i}` : null, m.text, 0, 22, F, ORANGE, { align: 'center' });
  c.restore();
}
function quote(c, t, m) {
  const k = vis(t, m.t0, m.t1, 0.5, 0.4); if (k <= 0) return;
  c.save(); c.globalAlpha = k;
  // the quote is re-wrapped to the plate; the type shrinks until it fits 6 lines
  const x = 60, y = 300, w = 960, words = m.lines.join(' ');
  let fs = 66, ql = [];
  for (; fs >= 40; fs -= 4) { ql = wrap(c, words, `italic 400 ${fs}px CS`, w - 90); if (ql.length <= 6) break; }
  const F = `italic 400 ${fs}px CS`, lh = Math.round(fs * 1.27), h = 190 + ql.length * lh;
  plate(c, x, y, w, h, 1.15); c.fillStyle = ORANGE; c.fillRect(x, y, 5, h);
  text(c, 'q-h', m.who, x + 40, y + 62, '500 22px PM', ORANGE);
  ql.forEach((s, i) => text(c, `q${i}`, s, x + 40, y + 150 + i * lh, F, PAPER));
  if (m.source) text(c, 'q-s', m.source, x + 40, y + h - 30, '400 22px PM', 'rgba(250,250,247,0.55)');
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
  // the hero's key detail, as the loupe lifts off it
  corners(c, t, O.lift - 0.3, O.heroOut, onTable(hero, cam), hero.box);
  // shots: crop corners on the key detail (in the lens or on the table) and the label of a named item
  SH.forEach((s, i) => {
    const it = IT[s.item];
    if (s.type === 'dive') { if (st.dive === s.dv) corners(c, t, s.A + 1.45, s.t1 - 0.7, inLens(it, st), it.box); }
    else {
      const map = onTable(it, cam);
      corners(c, t, s.A, s.t1 - 0.45, map, it.box);
      if (s.label && t > s.A && t < s.t1) {
        const a = map(topMid(it.box)), lines = [['600 50px IN', PAPER, s.label.title]];
        if (s.label.sub) lines.push(['400 32px IN', 'rgba(250,250,247,0.85)', s.label.sub]);
        annot(c, t, s.A + 0.15, s.t1 - 0.45, `lb${i}`, a, Math.max(40, a[1] - 330), a[0] > 540 ? 'right' : 'left', lines);   // label block ends at y 330: the band below (y 440) is for marks
      }
    }
  });
  // marks
  EP.marks.forEach((m, i) => {
    if (m.type === 'reading') {
      const [x, y, right] = SLOT[m.slot || 'L'], np = numParts(m.value), cnt = np && np[1] >= 10;
      const val = cnt ? np[0] + fmt(np[1] * eio(seg(t, m.t0, m.t0 + 0.8))) + np[2] : m.value;
      reading(c, t, `r${i}`, x, y, m.label, val, m.unit || '', m.source || '', m.t0 - 0.1, m.t1, { right, final: m.value, counting: cnt && t < m.t0 + 0.8 });
    } else if (m.type === 'note') {
      const [x, y] = SLOT[m.slot || 'L'];
      note(c, t, `n${i}`, x, y, [['500 26px PM', DIMP, m.small], ['600 48px IN', PAPER, m.big]].filter(l => l[2]), m.t0, m.t1);
    } else if (m.type === 'stamp') stamp(c, t, m, i);
    else if (m.type === 'quote') quote(c, t, m);
  });
  // the title, under the last lit object
  {
    const k = eo(seg(t, EP.titleT, EP.titleT + 0.7));
    if (k > 0) {
      const yb = Math.min(1440, 820 + itH(hero) * zPlate / 2 + 150);
      c.save(); c.globalAlpha = k;
      let fs = 100; while (fs > 52 && tw(c, EP.title, `700 ${fs}px CS`) > 980) fs -= 4; const F = `700 ${fs}px CS`;
      text(c, 'title', EP.title, W / 2, yb, F, 'rgba(250,250,247,0.98)', { align: 'center' });
      c.fillStyle = ORANGE; c.fillRect(W / 2 - 180 * k, yb + 34, 360 * k, 3);
      text(c, 'title2', EP.place, W / 2, yb + 90, '500 28px PM', 'rgba(250,250,247,0.72)', { align: 'center' });
      c.restore();
    }
  }
  subtitles(c, t);
}

// ---------------- sound events (exported by events.mjs for mix.py) ----------------
const EV = [];
const ev = (t, type, o = {}) => EV.push({ t: +t.toFixed(3), type, ...o });
[0.12, 0.32, 0.45].forEach(x => ev(x, 'starter')); ev(EP.lightOn, 'hum_on');
for (const d of DIVES) { if (d.tDrop > 0) ev(d.tDrop, 'loupe_drop'); ev(d.tLift, 'loupe_lift'); }
ev(O.rise + 0.1, 'glide', { d: 1.2 }); ev(O.lift - 0.3, 'tick');
SH.forEach(s => { ev(s.t0, 'glide', { d: s.A - s.t0 + 0.1 }); if (s.label) ev(s.A + 0.15, 'tick'); });
EP.marks.forEach(m => {
  if (m.type === 'reading') { ev(m.t0 - 0.1, 'tick'); const np = numParts(m.value); if (np && np[1] >= 10) ev(m.t0, 'count', { d: 0.8 }); }
  else if (m.type === 'note') ev(m.t0, 'tick');
  else if (m.type === 'stamp') ev(m.t0, 'stamp');
  else if (m.type === 'quote') ev(m.t0, 'paper');
});
ev(EN.pull, 'glide', { d: 2.3 }); ev(EN.back, 'glide', { d: 2.6 }); ev(EP.off, 'switch_off'); ev(EP.titleT, 'title');
window.EV = EV;

// ---------------- page contract ----------------
function setU(st, t) {
  const cam = st.cam;
  gl.uniform2f(U('uCam'), ...cam.c); gl.uniform1f(U('uZ'), cam.z); gl.uniform1f(U('uRot'), cam.th); gl.uniform1f(U('uT'), t);
  const lo = EP.lightOn, fo = t - EP.off;
  let fl = t < 0.12 ? 0.0 : t < 0.22 ? 0.55 : t < 0.32 ? 0.08 : t < 0.45 ? 0.8 : t < lo ? 0.45 : 1.0;
  if (fo > 0) fl = fo < 0.1 ? 0.35 : fo < 0.18 ? 0.8 : fo < 0.3 ? 0.06 : fo < 0.42 ? 0.3 : 0.0;
  gl.uniform1f(U('uLight'), fl); gl.uniform1f(U('uKeep'), fo > 0 ? 1 : 0);
  gl.uniform2f(U('uLensC'), ...st.ls); gl.uniform1f(U('uLensR'), st.R); gl.uniform1f(U('uLensOn'), st.on); gl.uniform1f(U('uLensA'), st.A); gl.uniform1f(U('uLift'), st.lift);
  gl.uniform2f(U('uIntC'), ...st.ic); gl.uniform1f(U('uS'), st.S); gl.uniform1f(U('uK'), st.k);
  gl.uniform3f(U('uLitC'), 0, 0, 0); gl.uniform1f(U('uDimC'), 0);
  const q = EP.marks.find(m => m.type === 'quote');
  gl.uniform1f(U('uSceneDim'), q ? 0.5 * ss(seg(t, q.t0 - 0.1, q.t0 + 0.5)) * (1 - ss(seg(t, q.t1, q.t1 + 0.5))) : 0);
}
window.DUR = DUR;
window.render = t => { const st = shot(t); gl.viewport(0, 0, W, H); setU(st, t); gl.drawArrays(gl.TRIANGLES, 0, 3); overlay(t, st); gl.finish(); };
window.TEXTS = t => { window.render(t); return TXT; };
window.SHOT = t => { const s = shot(t); return { ls: s.ls, R: s.R, S: s.S, ic: s.ic, z: s.cam.z, c: s.cam.c, on: s.on, A: s.A }; };
async function load() {
  for (const f of ['400 20px PM', '500 20px PM', '400 20px IN', '500 20px IN', '600 20px IN', '800 20px IN', '400 20px CS', 'italic 400 20px CS', '700 20px CS']) await document.fonts.load(f);
  const ims = await Promise.all(ORDER.map(n => img(IT[n].tex)));
  ims.forEach((im, i) => {
    tex(i, im); gl.uniform1i(U('t_' + ORDER[i]), i);
    const it = IT[ORDER[i]];
    if (im.width !== it.size[0] || im.height !== it.size[1]) throw new Error(`${ORDER[i]}: texture ${im.width}x${im.height}, expected ${it.size}`);
    gl.uniform4f(U('u_' + ORDER[i]), it.c[0], it.c[1], it.r * Math.PI / 180, it.k);
  });
}
load().then(() => { window.render(0); window.READY = true; });
