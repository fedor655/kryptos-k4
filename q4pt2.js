'use strict';
// JOINT Quagmire IV for two ciphertexts (K4 + K5 case "same alphabets, different keys"):
// shared cipher alphabet b and plaintext alphabet g, separate periodic keys k1 (L1) and k2 (L2).
// Text 1 cribs: EASTNORTHEAST@21 + BERLINCLOCK@63; text 2 cribs: BERLINCLOCK@63.  Parallel tempering.
// usage: node q4pt2.js <ct1> <ct2> <L1> <L2> <replicas> <rounds> <sweep> <seed>
const fs = require('fs');
const path = require('path');
const raw = fs.readFileSync(path.join(__dirname, 'quadgrams_big.f32'));
const QG = new Float32Array(raw.length / 4);
for (let i = 0; i < QG.length; i++) QG[i] = raw.readFloatLE(i * 4);
const [c1s, c2s, L1s, L2s, RS, ROUNDS_S, SWEEP_S, seedS] = process.argv.slice(2);
const cts = [c1s, c2s].map(s => Int32Array.from(Array.from(s, ch => ch.charCodeAt(0) - 65)));
const Ls = [+L1s, +L2s], NR = +RS, ROUNDS = +ROUNDS_S, SWEEP = +SWEEP_S, LAMBDA = 30;
const cribs = cts.map(c => new Int32Array(c.length).fill(-1));
'EASTNORTHEAST'.split('').forEach((ch, t) => { cribs[0][21 + t] = ch.charCodeAt(0) - 65; });
for (const cr of cribs) 'BERLINCLOCK'.split('').forEach((ch, t) => { cr[63 + t] = ch.charCodeAt(0) - 65; });
let s = (+seedS >>> 0) || 0x9e3779b9;
const R = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
const ri = m => Math.floor(R() * m);
const pbuf = cts.map(c => new Int32Array(c.length));
function energy(st) {
  let E = 0;
  for (let t = 0; t < 2; t++) {
    const ct = cts[t], p = pbuf[t], k = st.k[t], L = Ls[t], cr = cribs[t];
    let pen = 0;
    for (let i = 0; i < ct.length; i++) {
      const v = st.b[ct[i]] - k[i % L];
      p[i] = st.g[v < 0 ? v + 26 : v];
      if (cr[i] >= 0 && p[i] !== cr[i]) pen++;
    }
    let sc = 0;
    for (let i = 0; i + 3 < ct.length; i++) sc += QG[((p[i] * 26 + p[i + 1]) * 26 + p[i + 2]) * 26 + p[i + 3]];
    E += -sc + LAMBDA * pen;
  }
  return E;
}
function newState() {
  const b = Int32Array.from({ length: 26 }, (_, i) => i), g = Int32Array.from({ length: 26 }, (_, i) => i);
  for (let i = 25; i > 0; i--) { let j = ri(i + 1); [b[i], b[j]] = [b[j], b[i]]; j = ri(i + 1); [g[i], g[j]] = [g[j], g[i]]; }
  const st = { b, g, k: Ls.map(L => Int32Array.from({ length: L }, () => ri(26))), e: 0 };
  st.e = energy(st); return st;
}
const reps = [], temps = [];
for (let r = 0; r < NR; r++) { reps.push(newState()); temps.push(0.25 * Math.pow(8 / 0.25, NR > 1 ? r / (NR - 1) : 0)); }
let best = { e: Infinity };
const save = st => ({ e: st.e, b: st.b.slice(), g: st.g.slice(), k: st.k.map(x => x.slice()) });
for (let round = 0; round < ROUNDS; round++) {
  for (let r = 0; r < NR; r++) {
    const st = reps[r], T = temps[r];
    for (let it = 0; it < SWEEP; it++) {
      const u = R();
      if (u < 0.8) {
        const arr = u < 0.4 ? st.g : st.b, a1 = ri(26), a2 = ri(26);
        if (a1 === a2) continue;
        [arr[a1], arr[a2]] = [arr[a2], arr[a1]];
        const e = energy(st);
        if (e <= st.e || R() < Math.exp((st.e - e) / T)) st.e = e; else [arr[a1], arr[a2]] = [arr[a2], arr[a1]];
      } else {                                         // heat-bath on one slot key of one text
        const t = ri(2), sl = ri(Ls[t]), es = new Float64Array(26);
        let emin = Infinity;
        for (let v = 0; v < 26; v++) { st.k[t][sl] = v; es[v] = energy(st); if (es[v] < emin) emin = es[v]; }
        let tot = 0; const w = new Float64Array(26);
        for (let v = 0; v < 26; v++) { w[v] = Math.exp(-(es[v] - emin) / T); tot += w[v]; }
        let x = R() * tot, pick = 25;
        for (let v = 0; v < 26; v++) { x -= w[v]; if (x <= 0) { pick = v; break; } }
        st.k[t][sl] = pick; st.e = es[pick];
      }
      if (st.e < best.e) best = save(st);
    }
  }
  for (let r = round % 2; r + 1 < NR; r += 2) {
    const A = reps[r], B = reps[r + 1], dd = (A.e - B.e) * (1 / temps[r] - 1 / temps[r + 1]);
    if (dd >= 0 || R() < Math.exp(dd)) { reps[r] = B; reps[r + 1] = A; }
  }
}
energy(best);
console.log(JSON.stringify({ e: best.e, pt1: Array.from(pbuf[0], x => String.fromCharCode(65 + x)).join(''),
  pt2: Array.from(pbuf[1], x => String.fromCharCode(65 + x)).join('') }));
