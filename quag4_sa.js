'use strict';
// Quagmire IV (two unknown alphabets) with an unknown periodic key, annealed jointly.
// usage: node quag4_sa.js <ct> <period> <form V|B> <steps> <restarts> [seed]
// prints JSON {score, viol, pt}
const fs = require('fs');
const path = require('path');
const buf = fs.readFileSync(path.join(__dirname, 'quadgrams_big.f32'));
const QG = new Float32Array(buf.length / 4);
for (let i = 0; i < QG.length; i++) QG[i] = buf.readFloatLE(i * 4);

const [ctStr, pStr, form, stepsStr, rStr, seedStr] = process.argv.slice(2);
const ct = Array.from(ctStr, c => c.charCodeAt(0) - 65);
const n = ct.length, L = +pStr, steps = +stepsStr, restarts = +rStr;
const CRIB = {};
'EASTNORTHEAST'.split('').forEach((ch, i) => { CRIB[21 + i] = ch.charCodeAt(0) - 65; });
'BERLINCLOCK'.split('').forEach((ch, i) => { CRIB[63 + i] = ch.charCodeAt(0) - 65; });
const cribs = Object.entries(CRIB).map(([i, p]) => [+i, p]);
const isV = form === 'V';
const LAMBDA = 25;

function rng(seed) {
  let s = (seed >>> 0) || 0x9e3779b9;
  return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}

function solve(seed) {
  const R = rng(seed);
  const P = Array.from({ length: 26 }, (_, i) => i), C = P.slice();
  for (const A of [P, C]) for (let i = 25; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [A[i], A[j]] = [A[j], A[i]]; }
  const Pinv = new Int32Array(26); for (let l = 0; l < 26; l++) Pinv[P[l]] = l;
  const K = Array.from({ length: L }, () => Math.floor(R() * 26));
  const pt = new Int32Array(n);
  function evaluate() {
    for (let i = 0; i < n; i++) {
      const y = C[ct[i]], k = K[i % L];
      pt[i] = Pinv[isV ? (y - k + 26) % 26 : (k - y + 26) % 26];
    }
    let s = 0;
    for (let i = 0; i + 3 < n; i++) s += QG[((pt[i] * 26 + pt[i + 1]) * 26 + pt[i + 2]) * 26 + pt[i + 3]];
    let v = 0;
    for (const [i, p] of cribs) if (pt[i] !== p) v++;
    return [s - LAMBDA * v, v];
  }
  let [cur, cv] = evaluate();
  let best = { score: cur, viol: cv, pt: String.fromCharCode(...Array.from(pt, x => x + 65)) };
  const T0 = 6, T1 = 0.15;
  for (let t = 0; t < steps; t++) {
    const T = T0 * Math.pow(T1 / T0, t / steps);
    const r = R();
    let undo;
    if (r < 0.15) {
      const j = Math.floor(R() * L), old = K[j];
      K[j] = Math.floor(R() * 26);
      undo = () => { K[j] = old; };
    } else {
      const useP = r < 0.575;
      const A = useP ? P : C;
      const a = Math.floor(R() * 26); let b = Math.floor(R() * 25); if (b >= a) b++;
      [A[a], A[b]] = [A[b], A[a]];
      if (useP) { Pinv[P[a]] = a; Pinv[P[b]] = b; }
      undo = () => { [A[a], A[b]] = [A[b], A[a]]; if (useP) { Pinv[P[a]] = a; Pinv[P[b]] = b; } };
    }
    const [nx, nv] = evaluate();
    if (nx >= cur || R() < Math.exp((nx - cur) / T)) {
      cur = nx; cv = nv;
      if (cur > best.score) best = { score: cur, viol: cv, pt: String.fromCharCode(...Array.from(pt, x => x + 65)) };
    } else undo();
  }
  return best;
}

let best = null;
const s0 = +(seedStr || 1);
for (let r = 0; r < restarts; r++) {
  const b = solve(s0 + 7919 * r);
  if (!best || b.score > best.score) best = b;
}
console.log(JSON.stringify(best));
