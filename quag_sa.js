'use strict';
// Simulated annealing for Quagmire I/II/III with an UNKNOWN mixed alphabet and period L,
// Vigenere-form (y = x + k) or Beaufort-form (y = k - x); cribs as soft constraints,
// English quadgram scoring.  usage: node quag_sa.js control | k4 [steps] [restarts]
const fs = require('fs');
const path = require('path');

const buf = fs.readFileSync(path.join(__dirname, 'quadgrams.f32'));
const QG = new Float32Array(buf.length / 4);
for (let i = 0; i < QG.length; i++) QG[i] = buf.readFloatLE(i * 4);

const A2I = s => Array.from(s, ch => ch.charCodeAt(0) - 65);
const I2S = a => String.fromCharCode(...Array.from(a, x => x + 65));
const K4 = 'OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKUHUAUEKCAR';
const CRIBS = [[21, 'EASTNORTHEAST'], [63, 'BERLINCLOCK']];
const ID = Array.from({ length: 26 }, (_, i) => i);
const KA = A2I('KRYPTOSABCDEFGHIJLMNQUVWXZ');
const KAinv = new Array(26); KA.forEach((l, i) => { KAinv[l] = i; });
const LAMBDA = 12;

function rng(seed) {
  let s = (seed >>> 0) || 0x9e3779b9;
  return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}

function problem(ctStr) {
  const cribPos = [], cribLet = [];
  for (const [s, w] of CRIBS) for (let i = 0; i < w.length; i++) { cribPos.push(s + i); cribLet.push(w.charCodeAt(i) - 65); }
  return { ct: A2I(ctStr), n: ctStr.length, cribPos, cribLet };
}

function solve(prob, L, family, model, steps, seed) {
  const R = rng(seed);
  const { ct, n, cribPos, cribLet } = prob;
  const A = ID.slice();
  for (let i = 25; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [A[i], A[j]] = [A[j], A[i]]; }
  const Ainv = new Array(26); for (let i = 0; i < 26; i++) Ainv[A[i]] = i;
  const cls = Array.from({ length: n }, (_, i) => i % L);
  const hasCrib = new Array(L).fill(false); for (const p of cribPos) hasCrib[p % L] = true;
  const free = []; for (let r = 0; r < L; r++) if (!hasCrib[r]) free.push(r);
  const freeKey = Array.from({ length: L }, () => Math.floor(R() * 26));
  const counts = new Int32Array(L * 26), keys = new Int32Array(L), pt = new Int32Array(n);
  const isV = model === 'V';
  const PA = family === 'Q2' ? ID : family === 'Q2K' ? KA : A;
  const PAinv = family === 'Q2' ? ID : family === 'Q2K' ? KAinv : Ainv;
  const CAinv = family === 'Q1' ? ID : family === 'Q1K' ? KAinv : Ainv;

  function evaluate() {
    counts.fill(0);
    for (let j = 0; j < cribPos.length; j++) {
      const i = cribPos[j], y = CAinv[ct[i]], x = PAinv[cribLet[j]];
      counts[cls[i] * 26 + (isV ? (y - x + 26) % 26 : (y + x) % 26)]++;
    }
    let matched = 0;
    for (let r = 0; r < L; r++) {
      if (!hasCrib[r]) { keys[r] = freeKey[r]; continue; }
      let bk = 0, bc = -1;
      for (let k = 0; k < 26; k++) { const c = counts[r * 26 + k]; if (c > bc) { bc = c; bk = k; } }
      keys[r] = bk; matched += bc;
    }
    for (let i = 0; i < n; i++) {
      const y = CAinv[ct[i]], k = keys[cls[i]];
      pt[i] = PA[isV ? (y - k + 26) % 26 : (k - y + 26) % 26];
    }
    let s = 0;
    for (let i = 0; i + 3 < n; i++) s += QG[((pt[i] * 26 + pt[i + 1]) * 26 + pt[i + 2]) * 26 + pt[i + 3]];
    const mism = cribPos.length - matched;
    return { score: s - LAMBDA * mism, qg: s, mism };
  }

  let cur = evaluate();
  let best = { ...cur, pt: I2S(pt), alpha: I2S(A), keys: Array.from(keys) };
  const T0 = 12, T1 = 0.4;
  for (let t = 0; t < steps; t++) {
    const T = T0 * Math.pow(T1 / T0, t / steps);
    let undo;
    if (free.length && R() < 0.15) {
      const r = free[Math.floor(R() * free.length)], old = freeKey[r];
      freeKey[r] = Math.floor(R() * 26);
      undo = () => { freeKey[r] = old; };
    } else {
      const a = Math.floor(R() * 26); let b = Math.floor(R() * 25); if (b >= a) b++;
      const la = A[a], lb = A[b];
      A[a] = lb; A[b] = la; Ainv[lb] = a; Ainv[la] = b;
      undo = () => { A[a] = la; A[b] = lb; Ainv[la] = a; Ainv[lb] = b; };
    }
    const nxt = evaluate();
    if (nxt.score >= cur.score || R() < Math.exp((nxt.score - cur.score) / T)) {
      cur = nxt;
      if (cur.score > best.score) best = { ...cur, pt: I2S(pt), alpha: I2S(A), keys: Array.from(keys) };
    } else undo();
  }
  return best;
}

function run(prob, L, family, model, steps, restarts, seed0) {
  let best = null;
  for (let r = 0; r < restarts; r++) {
    const b = solve(prob, L, family, model, steps, seed0 + 7919 * r);
    if (!best || b.score > best.score) best = b;
  }
  return best;
}

function encrypt(ptStr, L, family, model, seed) {
  const R = rng(seed);
  const A = ID.slice();
  for (let i = 25; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [A[i], A[j]] = [A[j], A[i]]; }
  const Ainv = new Array(26); for (let i = 0; i < 26; i++) Ainv[A[i]] = i;
  const keys = Array.from({ length: L }, () => Math.floor(R() * 26));
  const PAinv = family === 'Q2' ? ID : family === 'Q2K' ? KAinv : Ainv;
  const CA = family === 'Q1' ? ID : family === 'Q1K' ? KA : A;
  return I2S(A2I(ptStr).map((p, i) => {
    const x = PAinv[p], k = keys[i % L];
    return CA[model === 'V' ? (x + k) % 26 : (k - x + 26) % 26];
  }));
}

const mode = process.argv[2] || 'control';
const steps = +(process.argv[3] || 300000), restarts = +(process.argv[4] || 6);
const t0 = Date.now();
if (mode === 'control') {
  const PT = 'THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER';
  if (PT.length !== 97 || PT.slice(21, 34) !== 'EASTNORTHEAST' || PT.slice(63, 74) !== 'BERLINCLOCK') throw new Error('bad control text');
  const list = process.argv[5]
    ? process.argv[5].split(',').map(s => { const [f, m, l] = s.split(':'); return [+l, f, m]; })
    : [[8, 'Q3', 'V'], [11, 'Q1', 'B'], [13, 'Q2', 'V'], [20, 'Q3', 'B'], [26, 'Q3', 'V']];
  for (const [L, fam, mod] of list) {
    const ct = encrypt(PT, L, fam, mod, 1000 + L);
    const b = run(problem(ct), L, fam, mod, steps, restarts, 42);
    let same = 0; for (let i = 0; i < 97; i++) if (b.pt[i] === PT[i]) same++;
    console.log(`control ${fam}-${mod} L=${String(L).padStart(2)}: score ${b.qg.toFixed(1)} crib-miss ${b.mism} ` +
      `letters recovered ${same}/97  ${b.pt}`);
  }
} else {
  const prob = problem(K4);
  const periods = (process.argv[5] || '8,11,12,13,16,18,19,20,22,23,24,26').split(',').map(Number);
  const fams = (process.argv[6] || 'Q1,Q2,Q3').split(',');
  const results = [];
  for (const fam of fams) for (const mod of ['V', 'B']) for (const L of periods) {
    const b = run(prob, L, fam, mod, steps, restarts, 42);
    results.push({ fam, mod, L, ...b });
    console.log(`K4 ${fam}-${mod} L=${String(L).padStart(2)}: score ${b.qg.toFixed(1)} crib-miss ${b.mism}  ${b.pt}`);
  }
  results.sort((a, b) => b.score - a.score);
  console.log('\nTOP 5 by combined score:');
  for (const r of results.slice(0, 5)) console.log(`  ${r.fam}-${r.mod} L=${r.L} qg ${r.qg.toFixed(1)} miss ${r.mism} ${r.pt}`);
}
console.log(`time ${((Date.now() - t0) / 1000).toFixed(1)}s`);
