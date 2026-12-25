'use strict';
// Fast annealer for Gromark with BOTH alphabets unknown.
// usage: node gromark2_sa.js job.json out.json   (job: {ct, crib:{pos:letter}, jobs:[{name, keys:[97]}], steps, restarts})
const fs = require('fs');
const path = require('path');

const buf = fs.readFileSync(path.join(__dirname, 'quadgrams_big.f32'));
const QG = new Float32Array(buf.length / 4);
for (let i = 0; i < QG.length; i++) QG[i] = buf.readFloatLE(i * 4);

const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const A2I = ch => ch.charCodeAt(0) - 65;
const ct = Array.from(job.ct, A2I);
const n = ct.length;
const cribs = Object.entries(job.crib).map(([i, ch]) => [+i, A2I(ch), ct[+i]]);
const LAMBDA = 25;

function rng(seed) {
  let s = (seed >>> 0) || 0x9e3779b9;
  return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}

function solve(keys, steps, seed) {
  const R = rng(seed);
  const P = Array.from({ length: 26 }, (_, i) => i), C = P.slice();
  for (const A of [P, C]) for (let i = 25; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [A[i], A[j]] = [A[j], A[i]]; }
  const Pinv = new Int32Array(26); for (let l = 0; l < 26; l++) Pinv[P[l]] = l;
  const pt = new Int32Array(n);
  const k = keys.map(x => ((x % 26) + 26) % 26);
  function evaluate() {
    for (let i = 0; i < n; i++) pt[i] = Pinv[(C[ct[i]] - k[i] + 26) % 26];
    let s = 0;
    for (let i = 0; i + 3 < n; i++) s += QG[((pt[i] * 26 + pt[i + 1]) * 26 + pt[i + 2]) * 26 + pt[i + 3]];
    let v = 0;
    for (const [i, p, c] of cribs) if ((C[c] - P[p] - k[i] + 52) % 26 !== 0) v++;
    return [s - LAMBDA * v, v];
  }
  let [cur, cv] = evaluate();
  let best = { score: cur, viol: cv, pt: String.fromCharCode(...Array.from(pt, x => x + 65)) };
  const T0 = 6, T1 = 0.15;
  for (let t = 0; t < steps; t++) {
    const T = T0 * Math.pow(T1 / T0, t / steps);
    const useP = R() < 0.5;
    const A = useP ? P : C;
    const a = Math.floor(R() * 26); let b = Math.floor(R() * 25); if (b >= a) b++;
    [A[a], A[b]] = [A[b], A[a]];
    if (useP) { Pinv[P[a]] = a; Pinv[P[b]] = b; }
    const [nx, nv] = evaluate();
    if (nx >= cur || R() < Math.exp((nx - cur) / T)) {
      cur = nx; cv = nv;
      if (cur > best.score) best = { score: cur, viol: cv, pt: String.fromCharCode(...Array.from(pt, x => x + 65)) };
    } else {
      [A[a], A[b]] = [A[b], A[a]];
      if (useP) { Pinv[P[a]] = a; Pinv[P[b]] = b; }
    }
  }
  return best;
}

const out = [];
for (const j of job.jobs) {
  let best = null;
  for (let r = 0; r < job.restarts; r++) {
    const b = solve(j.keys, job.steps, 1000 + 7919 * r);
    if (!best || b.score > best.score) best = b;
  }
  out.push({ name: j.name, ...best });
}
fs.writeFileSync(process.argv[3], JSON.stringify(out));
