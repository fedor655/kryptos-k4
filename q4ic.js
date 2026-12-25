'use strict';
// Two-stage solver for Quagmire IV with TWO ARBITRARY alphabets and a periodic key (all Vig/Beau/VarBeau forms
// are equivalent when both alphabets are arbitrary).  Model: b[c_i] = a[p_i] + k[i % L] (mod 26).
// Stage 1: anneal cipher alphabet b and key k so that z_i = b[c_i] - k[i%L] becomes MONOALPHABETIC:
//          maximise IC + bigram coincidences of z, with the cribs forcing equal/unequal z.
// Stage 2: anneal the simple substitution z -> plaintext with quadgrams (cribs fixed).
// Stage 3: joint polish of b, k and the substitution with quadgrams.
// usage: node q4ic.js <ct> <L> <restarts> <iters1> <iters3> <seed> [beta]
const fs = require('fs');
const path = require('path');
const raw = fs.readFileSync(path.join(__dirname, 'quadgrams_big.f32'));
const QG = new Float32Array(raw.length / 4);
for (let i = 0; i < QG.length; i++) QG[i] = raw.readFloatLE(i * 4);

const [ctStr, Ls, restartsS, it1S, it3S, seedS, betaS, reheatS] = process.argv.slice(2);
const REHEAT = reheatS === undefined ? 0 : +reheatS;
const ct = Array.from(ctStr, ch => ch.charCodeAt(0) - 65);
const n = ct.length, L = +Ls, RESTARTS = +restartsS, IT1 = +it1S, IT3 = +it3S;
const BETA = betaS === undefined ? 0.5 : +betaS;
const crib = new Array(n).fill(-1);
'EASTNORTHEAST'.split('').forEach((ch, t) => { crib[21 + t] = ch.charCodeAt(0) - 65; });
'BERLINCLOCK'.split('').forEach((ch, t) => { crib[63 + t] = ch.charCodeAt(0) - 65; });
const cpos = []; for (let i = 0; i < n; i++) if (crib[i] >= 0) cpos.push(i);
const cpairs = [];
for (let x = 0; x < cpos.length; x++) for (let y = x + 1; y < cpos.length; y++)
  cpairs.push([cpos[x], cpos[y], crib[cpos[x]] === crib[cpos[y]]]);

let s = (+seedS >>> 0) || 0x9e3779b9;
const R = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
const ri = m => Math.floor(R() * m);
const mod = x => ((x % 26) + 26) % 26;

const z = new Int32Array(n), cnt = new Int32Array(26), bg = new Int32Array(676);
function stage1Score(b, k) {
  cnt.fill(0); bg.fill(0);
  for (let i = 0; i < n; i++) { z[i] = mod(b[ct[i]] - k[i % L]); cnt[z[i]]++; }
  for (let i = 0; i + 1 < n; i++) bg[z[i] * 26 + z[i + 1]]++;
  let ic = 0, bc = 0, viol = 0;
  for (let v = 0; v < 26; v++) ic += cnt[v] * (cnt[v] - 1);
  for (let v = 0; v < 676; v++) bc += bg[v] * (bg[v] - 1);
  for (const [i, j, same] of cpairs) if ((z[i] === z[j]) !== same) viol++;
  return { f: ic + BETA * bc - 40 * viol, viol };
}

function anneal1() {
  const b = Array.from({ length: 26 }, (_, i) => i);
  for (let i = 25; i > 0; i--) { const j = ri(i + 1); [b[i], b[j]] = [b[j], b[i]]; }
  const k = Array.from({ length: L }, () => ri(26));
  let cur = stage1Score(b, k).f, best = cur, bb = b.slice(), bk = k.slice();
  const T0 = 6, T1 = 0.2;
  for (let it = 0; it < IT1; it++) {
    const T = T0 * Math.pow(T1 / T0, it / IT1);
    if (R() < 0.5) {
      const y1 = ri(26), y2 = ri(26); if (y1 === y2) continue;
      [b[y1], b[y2]] = [b[y2], b[y1]];
      const f = stage1Score(b, k).f;
      if (f >= cur || R() < Math.exp((f - cur) / T)) { cur = f; } else { [b[y1], b[y2]] = [b[y2], b[y1]]; }
    } else {
      const sl = ri(L), old = k[sl]; k[sl] = ri(26);
      const f = stage1Score(b, k).f;
      if (f >= cur || R() < Math.exp((f - cur) / T)) { cur = f; } else { k[sl] = old; }
    }
    if (cur > best) { best = cur; bb = b.slice(); bk = k.slice(); }
  }
  return { b: bb, k: bk, f: best };
}

function qscore(p) {
  let sc = 0;
  for (let i = 0; i + 3 < n; i++) sc += QG[((p[i] * 26 + p[i + 1]) * 26 + p[i + 2]) * 26 + p[i + 3]];
  return sc;
}

// full joint anneal: plaintext p_i = g[ b[c_i] - k[i%L] ]; cribs enforced by penalty
function anneal3(b, k, g, iters, T0) {
  const p = new Int32Array(n);
  const evalAll = () => {
    let pen = 0;
    for (let i = 0; i < n; i++) { p[i] = g[mod(b[ct[i]] - k[i % L])]; if (crib[i] >= 0 && p[i] !== crib[i]) pen++; }
    return qscore(p) - 25 * pen;
  };
  let cur = evalAll(), best = cur, sb = b.slice(), sk = k.slice(), sg = g.slice();
  const T1 = 0.05;
  for (let it = 0; it < iters; it++) {
    const T = T0 * Math.pow(T1 / T0, it / iters);
    const r = R();
    let undo;
    if (r < 0.4) { const x = ri(26), y = ri(26); [g[x], g[y]] = [g[y], g[x]]; undo = () => { [g[x], g[y]] = [g[y], g[x]]; }; }
    else if (r < 0.8) { const x = ri(26), y = ri(26); [b[x], b[y]] = [b[y], b[x]]; undo = () => { [b[x], b[y]] = [b[y], b[x]]; }; }
    else { const sl = ri(L), old = k[sl]; k[sl] = ri(26); undo = () => { k[sl] = old; }; }
    const f = evalAll();
    if (f >= cur || R() < Math.exp((f - cur) / T)) cur = f; else undo();
    if (cur > best) { best = cur; sb = b.slice(); sk = k.slice(); sg = g.slice(); }
  }
  return { b: sb, k: sk, g: sg, f: best };
}

// stage 2 = anneal only g (substitution) with b, k fixed; cribs fixed where consistent
function stage2(b, k) {
  const zz = Array.from({ length: n }, (_, i) => mod(b[ct[i]] - k[i % L]));
  const g = new Array(26).fill(-1), used = new Array(26).fill(false);
  for (const i of cpos) if (g[zz[i]] < 0 && !used[crib[i]]) { g[zz[i]] = crib[i]; used[crib[i]] = true; }
  const fixed = g.map(v => v >= 0);
  const freeL = []; for (let l = 0; l < 26; l++) if (!used[l]) freeL.push(l);
  for (let v = 0; v < 26; v++) if (g[v] < 0) g[v] = freeL.pop();
  const freeZ = []; for (let v = 0; v < 26; v++) if (!fixed[v]) freeZ.push(v);
  const p = new Int32Array(n);
  const ev = () => { for (let i = 0; i < n; i++) p[i] = g[zz[i]]; return qscore(p); };
  let cur = ev(), best = cur, bg2 = g.slice();
  for (let it = 0; it < 40000; it++) {
    const T = 3 * Math.pow(0.02 / 3, it / 40000);
    const x = freeZ[ri(freeZ.length)], y = freeZ[ri(freeZ.length)]; if (x === y) continue;
    [g[x], g[y]] = [g[y], g[x]];
    const f = ev();
    if (f >= cur || R() < Math.exp((f - cur) / T)) cur = f; else [g[x], g[y]] = [g[y], g[x]];
    if (cur > best) { best = cur; bg2 = g.slice(); }
  }
  return { g: bg2, f: best };
}

let overall = null;
for (let r = 0; r < RESTARTS; r++) {
  const s1 = anneal1();
  const s2 = stage2(s1.b, s1.k);
  let s3 = anneal3(s1.b.slice(), s1.k.slice(), s2.g.slice(), IT3, 2.0);
  for (let h = 0; h < REHEAT; h++) {
    const t = anneal3(s3.b.slice(), s3.k.slice(), s3.g.slice(), IT3, 0.8);
    if (t.f > s3.f) s3 = t;
  }
  const pt = Array.from({ length: n }, (_, i) => String.fromCharCode(65 + s3.g[mod(s3.b[ct[i]] - s3.k[i % L])])).join('');
  const viol = stage1Score(s1.b, s1.k).viol;
  const rec = { stage1: s1.f, viol1: viol, s2: s2.f, s3: s3.f, pt };
  if (!overall || rec.s3 > overall.s3) overall = rec;
  console.log(JSON.stringify(rec));
}
console.log('BEST ' + JSON.stringify(overall));
