'use strict';
// Crib-constrained annealing for Quagmire IV (two unknown alphabets, periodic key).
// State = plain alphabet P, key K, and the order of the cipher letters that do NOT occur in the cribs.
// The cipher-alphabet positions of the 14 crib cipher letters are DERIVED: C(c) = P(p) + K[r]
// (Beaufort: K[r] - P(p)); conflicts are penalised.  usage: node q4c_sa.js <ct> <L> <V|B> <steps> <seed>
const fs = require('fs');
const path = require('path');
const buf = fs.readFileSync(path.join(__dirname, 'quadgrams_big.f32'));
const QG = new Float32Array(buf.length / 4);
for (let i = 0; i < QG.length; i++) QG[i] = buf.readFloatLE(i * 4);

const [ctStr, Ls, form, stepsS, seedS] = process.argv.slice(2);
const ct = Array.from(ctStr, c => c.charCodeAt(0) - 65);
const n = ct.length, L = +Ls, steps = +stepsS, isV = form === 'V';
const cribs = [];
'EASTNORTHEAST'.split('').forEach((ch, i) => cribs.push([21 + i, ch.charCodeAt(0) - 65]));
'BERLINCLOCK'.split('').forEach((ch, i) => cribs.push([63 + i, ch.charCodeAt(0) - 65]));
const cribInfo = cribs.map(([i, p]) => [i, p, ct[i], i % L]);
const isCribCipher = new Array(26).fill(false);
for (const [, , c] of cribInfo) isCribCipher[c] = true;
const freeLetters = []; for (let l = 0; l < 26; l++) if (!isCribCipher[l]) freeLetters.push(l);
const LAMBDA = 30;

function rng(seed) {
  let s = (seed >>> 0) || 0x9e3779b9;
  return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}
const R = rng(+seedS || 1);
const P = Array.from({ length: 26 }, (_, i) => i);
for (let i = 25; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [P[i], P[j]] = [P[j], P[i]]; }
const Pinv = new Int32Array(26); for (let l = 0; l < 26; l++) Pinv[P[l]] = l;
const K = Array.from({ length: L }, () => Math.floor(R() * 26));
const order = freeLetters.slice();
for (let i = order.length - 1; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
const C = new Int32Array(26), used = new Uint8Array(26), pt = new Int32Array(n);

function evaluate() {
  C.fill(-1); used.fill(0);
  let conflicts = 0;
  for (const [, p, c, r] of cribInfo) {
    const v = isV ? (P[p] + K[r]) % 26 : (K[r] - P[p] + 26) % 26;
    if (C[c] === -1) C[c] = v; else if (C[c] !== v) conflicts++;
  }
  for (let l = 0; l < 26; l++) if (C[l] !== -1) { if (used[C[l]]) conflicts++; else used[C[l]] = 1; }
  let pos = 0;
  for (const l of order) { while (pos < 26 && used[pos]) pos++; C[l] = pos < 26 ? pos : 0; if (pos < 26) used[pos] = 1; }
  for (let i = 0; i < n; i++) {
    const y = C[ct[i]], k = K[i % L];
    pt[i] = Pinv[isV ? (y - k + 26) % 26 : (k - y + 26) % 26];
  }
  let s = 0;
  for (let i = 0; i + 3 < n; i++) s += QG[((pt[i] * 26 + pt[i + 1]) * 26 + pt[i + 2]) * 26 + pt[i + 3]];
  return [s - LAMBDA * conflicts, conflicts];
}

let [cur, cc] = evaluate();
let best = { score: cur, conflicts: cc, pt: String.fromCharCode(...Array.from(pt, x => x + 65)) };
const T0 = 8, T1 = 0.2;
for (let t = 0; t < steps; t++) {
  const T = T0 * Math.pow(T1 / T0, t / steps);
  const r = R();
  let undo;
  if (r < 0.45) {
    const a = Math.floor(R() * 26); let b = Math.floor(R() * 25); if (b >= a) b++;
    [P[a], P[b]] = [P[b], P[a]]; Pinv[P[a]] = a; Pinv[P[b]] = b;
    undo = () => { [P[a], P[b]] = [P[b], P[a]]; Pinv[P[a]] = a; Pinv[P[b]] = b; };
  } else if (r < 0.65) {
    const j = Math.floor(R() * L), old = K[j];
    K[j] = Math.floor(R() * 26);
    undo = () => { K[j] = old; };
  } else {
    const a = Math.floor(R() * order.length); let b = Math.floor(R() * (order.length - 1)); if (b >= a) b++;
    [order[a], order[b]] = [order[b], order[a]];
    undo = () => { [order[a], order[b]] = [order[b], order[a]]; };
  }
  const [nx, nc] = evaluate();
  if (nx >= cur || R() < Math.exp((nx - cur) / T)) {
    cur = nx; cc = nc;
    if (cur > best.score) best = { score: cur, conflicts: cc, pt: String.fromCharCode(...Array.from(pt, x => x + 65)) };
  } else undo();
}
console.log(JSON.stringify(best));
