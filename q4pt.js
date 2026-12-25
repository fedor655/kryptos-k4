'use strict';
// Quagmire IV (two ARBITRARY alphabets, periodic key L) by PARALLEL TEMPERING (replica exchange).
// State: b (cipher letter -> value), k (L slot shifts), g (value -> plaintext letter).
// Plaintext p_i = g[ b[c_i] - k[i % L] ].  Energy = -(quadgram log10 score) + LAMBDA * crib mismatches.
// usage: node q4pt.js <ct> <L> <replicas> <rounds> <sweep> <seed> [Tmin] [Tmax]
const fs = require('fs');
const path = require('path');
const raw = fs.readFileSync(path.join(__dirname, process.env.Q4_QUAD || 'quadgrams_big.f32'));
const QG = new Float32Array(raw.length / 4);
for (let i = 0; i < QG.length; i++) QG[i] = raw.readFloatLE(i * 4);

const [ctStr, Ls, RS, ROUNDS_S, SWEEP_S, seedS, TminS, TmaxS] = process.argv.slice(2);
const ct = Int32Array.from(Array.from(ctStr, ch => ch.charCodeAt(0) - 65));
const n = ct.length, L = +Ls, NR = +RS, ROUNDS = +ROUNDS_S, SWEEP = +SWEEP_S;
const Tmin = TminS ? +TminS : 0.25, Tmax = TmaxS ? +TmaxS : 6;
const LAMBDA = +(process.env.Q4_LAMBDA || 30);
const crib = new Int32Array(n).fill(-1);
'EASTNORTHEAST'.split('').forEach((ch, t) => { crib[21 + t] = ch.charCodeAt(0) - 65; });
'BERLINCLOCK'.split('').forEach((ch, t) => { crib[63 + t] = ch.charCodeAt(0) - 65; });

let s = (+seedS >>> 0) || 0x9e3779b9;
const R = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
const ri = m => Math.floor(R() * m);

function newState() {
  const b = Int32Array.from({ length: 26 }, (_, i) => i), g = Int32Array.from({ length: 26 }, (_, i) => i);
  for (let i = 25; i > 0; i--) { let j = ri(i + 1); [b[i], b[j]] = [b[j], b[i]]; j = ri(i + 1); [g[i], g[j]] = [g[j], g[i]]; }
  const k = Int32Array.from({ length: L }, () => ri(26));
  return { b, g, k, e: 0 };
}
const p = new Int32Array(n);
function energy(st) {
  let pen = 0;
  for (let i = 0; i < n; i++) {
    const v = st.b[ct[i]] - st.k[i % L];
    p[i] = st.g[v < 0 ? v + 26 : v];
    if (crib[i] >= 0 && p[i] !== crib[i]) pen++;
  }
  let sc = 0;
  for (let i = 0; i + 3 < n; i++) sc += QG[((p[i] * 26 + p[i + 1]) * 26 + p[i + 2]) * 26 + p[i + 3]];
  return -sc + LAMBDA * pen;
}

const reps = [], temps = [];
for (let r = 0; r < NR; r++) {
  const st = newState(); st.e = energy(st); reps.push(st);
  temps.push(Tmin * Math.pow(Tmax / Tmin, NR > 1 ? r / (NR - 1) : 0));
}
let best = { e: Infinity };
function sweep(st, T) {
  for (let it = 0; it < SWEEP; it++) {
    const r = R();
    let a1, a2, arr, old;
    if (r < 0.4) { arr = st.g; a1 = ri(26); a2 = ri(26); if (a1 === a2) continue; [arr[a1], arr[a2]] = [arr[a2], arr[a1]]; }
    else if (r < 0.8) { arr = st.b; a1 = ri(26); a2 = ri(26); if (a1 === a2) continue; [arr[a1], arr[a2]] = [arr[a2], arr[a1]]; }
    else if (r < 0.9) { arr = null; a1 = ri(L); old = st.k[a1]; st.k[a1] = ri(26); }
    else {                                   // heat-bath move on one slot key: sample from all 26 values
      const sl = ri(L), es = new Float64Array(26);
      let emin = Infinity;
      for (let v = 0; v < 26; v++) { st.k[sl] = v; es[v] = energy(st); if (es[v] < emin) emin = es[v]; }
      let tot = 0; const w = new Float64Array(26);
      for (let v = 0; v < 26; v++) { w[v] = Math.exp(-(es[v] - emin) / T); tot += w[v]; }
      let u = R() * tot, pick = 25;
      for (let v = 0; v < 26; v++) { u -= w[v]; if (u <= 0) { pick = v; break; } }
      st.k[sl] = pick; st.e = es[pick];
      if (st.e < best.e) best = { e: st.e, b: st.b.slice(), g: st.g.slice(), k: st.k.slice() };
      continue;
    }
    const e = energy(st);
    if (e <= st.e || R() < Math.exp((st.e - e) / T)) { st.e = e; }
    else if (arr) { [arr[a1], arr[a2]] = [arr[a2], arr[a1]]; }
    else { st.k[a1] = old; }
    if (st.e < best.e) best = { e: st.e, b: st.b.slice(), g: st.g.slice(), k: st.k.slice() };
  }
}
for (let round = 0; round < ROUNDS; round++) {
  for (let r = 0; r < NR; r++) sweep(reps[r], temps[r]);
  for (let r = (round % 2); r + 1 < NR; r += 2) {          // replica exchange between neighbours
    const A = reps[r], B = reps[r + 1];
    const d = (A.e - B.e) * (1 / temps[r] - 1 / temps[r + 1]);
    if (d >= 0 || R() < Math.exp(d)) { reps[r] = B; reps[r + 1] = A; }
  }
}
const out = [];
for (let i = 0; i < n; i++) { const v = best.b[ct[i]] - best.k[i % L]; out.push(String.fromCharCode(65 + best.g[(v + 26) % 26])); }
console.log(JSON.stringify({ e: best.e, pt: out.join('') }));
