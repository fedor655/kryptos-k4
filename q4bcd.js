'use strict';
// Quagmire IV (two arbitrary alphabets, period L) by BLOCK-COORDINATE optimisation + iterated local search:
//   (1) SA over g (value -> plaintext letter) with b, k fixed     (a simple substitution problem)
//   (2) SA over b (cipher letter -> value) with g, k fixed
//   (3) exhaustive per-slot key: for each slot try all 26 shifts (best kept), twice
// then perturb (random slot keys / swaps) and repeat; keep the best.  Cribs by penalty.
// usage: node q4bcd.js <ct> <L> <rounds> <innerSteps> <seed> [quadfile]
const fs = require('fs');
const path = require('path');
const [ctS, Ls, roundsS, innerS, seedS, qf] = process.argv.slice(2);
const raw = fs.readFileSync(path.join(__dirname, qf || 'quadgrams_wiki.f32'));
const QG = new Float32Array(raw.length / 4);
for (let i = 0; i < QG.length; i++) QG[i] = raw.readFloatLE(i * 4);
const ct = Int32Array.from(Array.from(ctS, ch => ch.charCodeAt(0) - 65));
const n = ct.length, L = +Ls, ROUNDS = +roundsS, INNER = +innerS, LAMBDA = 30;
const crib = new Int32Array(n).fill(-1);
'EASTNORTHEAST'.split('').forEach((ch, t) => { crib[21 + t] = ch.charCodeAt(0) - 65; });
'BERLINCLOCK'.split('').forEach((ch, t) => { crib[63 + t] = ch.charCodeAt(0) - 65; });
let s = (+seedS >>> 0) || 0x9e3779b9;
const R = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
const ri = m => Math.floor(R() * m);
const p = new Int32Array(n);
function E(st) {
  let pen = 0;
  for (let i = 0; i < n; i++) { const v = st.b[ct[i]] - st.k[i % L]; p[i] = st.g[v < 0 ? v + 26 : v]; if (crib[i] >= 0 && p[i] !== crib[i]) pen++; }
  let sc = 0;
  for (let i = 0; i + 3 < n; i++) sc += QG[((p[i] * 26 + p[i + 1]) * 26 + p[i + 2]) * 26 + p[i + 3]];
  return -sc + LAMBDA * pen;
}
function saPerm(st, arr, steps, T0) {
  let cur = E(st);
  for (let it = 0; it < steps; it++) {
    const T = T0 * Math.pow(0.02 / T0, it / steps);
    const a = ri(26), b2 = ri(26); if (a === b2) continue;
    [arr[a], arr[b2]] = [arr[b2], arr[a]];
    const e = E(st);
    if (e <= cur || R() < Math.exp((cur - e) / T)) cur = e; else [arr[a], arr[b2]] = [arr[b2], arr[a]];
  }
  return cur;
}
function keySweep(st) {
  let cur = E(st);
  for (let rep = 0; rep < 2; rep++) for (let sl = 0; sl < L; sl++) {
    let bestv = st.k[sl], beste = cur;
    for (let v = 0; v < 26; v++) { st.k[sl] = v; const e = E(st); if (e < beste) { beste = e; bestv = v; } }
    st.k[sl] = bestv; cur = beste;
  }
  return cur;
}
const st = { b: Int32Array.from({ length: 26 }, (_, i) => i), g: Int32Array.from({ length: 26 }, (_, i) => i), k: new Int32Array(L) };
for (let i = 25; i > 0; i--) { let j = ri(i + 1); [st.b[i], st.b[j]] = [st.b[j], st.b[i]]; j = ri(i + 1); [st.g[i], st.g[j]] = [st.g[j], st.g[i]]; }
for (let sl = 0; sl < L; sl++) st.k[sl] = ri(26);
let best = { e: Infinity }, cur = E(st);
for (let round = 0; round < ROUNDS; round++) {
  const T0 = round === 0 ? 3 : 1.2;
  saPerm(st, st.g, INNER, T0);
  saPerm(st, st.b, INNER, T0);
  cur = keySweep(st);
  saPerm(st, st.g, INNER / 2, 0.6);
  cur = E(st);
  if (cur < best.e) best = { e: cur, b: st.b.slice(), g: st.g.slice(), k: st.k.slice() };
  else { st.b.set(best.b); st.g.set(best.g); st.k.set(best.k); }      // return to best, then perturb
  const kind = R();
  if (kind < 0.5) { for (let t = 0; t < 2; t++) st.k[ri(L)] = ri(26); }
  else { const arr = kind < 0.75 ? st.b : st.g; for (let t = 0; t < 3; t++) { const a = ri(26), c = ri(26); [arr[a], arr[c]] = [arr[c], arr[a]]; } }
}
st.b.set(best.b); st.g.set(best.g); st.k.set(best.k); E(st);
console.log(JSON.stringify({ e: best.e, pt: Array.from(p, x => String.fromCharCode(65 + x)).join('') }));
