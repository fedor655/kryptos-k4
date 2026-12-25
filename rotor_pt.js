'use strict';
// Rotor + fixed wiring (Hebern style), both permutations unknown, stepping known (s_i = d*floor(i/m)).
//   exit : c = E( W(p+s) - s )   ->  p = Winv( Einv(c) + s ) - s
//   entry: c = W( E(p) + s ) - s ->  p = Einv( Winv(c + s) - s )
// Letters are indices in PN (plain numbering) / CN (cipher numbering).  Parallel tempering over (Winv, Einv).
// usage: node rotor_pt.js <ct> <d> <m> <PN AZ|KA> <CN AZ|KA> <exit|entry> <replicas> <rounds> <sweep> <seed>
const fs = require('fs');
const path = require('path');
const raw = fs.readFileSync(path.join(__dirname, 'quadgrams_big.f32'));
const QG = new Float32Array(raw.length / 4);
for (let i = 0; i < QG.length; i++) QG[i] = raw.readFloatLE(i * 4);
const AZ = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', KA = 'KRYPTOSABCDEFGHIJLMNQUVWXZ';
const [ctStr, dS, mS, pnS, cnS, mode, RS, ROUNDS_S, SWEEP_S, seedS] = process.argv.slice(2);
const PN = pnS === 'KA' ? KA : AZ, CN = cnS === 'KA' ? KA : AZ;
const n = ctStr.length, d = +dS, m = +mS, NR = +RS, ROUNDS = +ROUNDS_S, SWEEP = +SWEEP_S;
const ci = Int32Array.from(Array.from(ctStr, ch => CN.indexOf(ch)));
const sh = Int32Array.from({ length: n }, (_, i) => (((d * Math.floor(i / m)) % 26) + 26) % 26);
const pnToAZ = Int32Array.from(Array.from(PN, ch => AZ.indexOf(ch)));
const crib = new Int32Array(n).fill(-1);
'EASTNORTHEAST'.split('').forEach((ch, t) => { crib[21 + t] = PN.indexOf(ch); });
'BERLINCLOCK'.split('').forEach((ch, t) => { crib[63 + t] = PN.indexOf(ch); });
const LAMBDA = 30;
let s = (+seedS >>> 0) || 0x9e3779b9;
const R = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
const ri = k => Math.floor(R() * k);
const p = new Int32Array(n);
function energy(st) {
  let pen = 0;
  for (let i = 0; i < n; i++) {
    let x;
    if (mode === 'exit') x = (st.W[(st.E[ci[i]] + sh[i]) % 26] - sh[i] + 26) % 26;
    else x = st.E[(st.W[(ci[i] + sh[i]) % 26] - sh[i] + 26) % 26];
    p[i] = x;
    if (crib[i] >= 0 && x !== crib[i]) pen++;
  }
  let sc = 0;
  for (let i = 0; i + 3 < n; i++) {
    const a = pnToAZ[p[i]], b = pnToAZ[p[i + 1]], c = pnToAZ[p[i + 2]], e = pnToAZ[p[i + 3]];
    sc += QG[((a * 26 + b) * 26 + c) * 26 + e];
  }
  return -sc + LAMBDA * pen;
}
function rnd() {
  const W = Int32Array.from({ length: 26 }, (_, i) => i), E = Int32Array.from({ length: 26 }, (_, i) => i);
  for (let i = 25; i > 0; i--) { let j = ri(i + 1); [W[i], W[j]] = [W[j], W[i]]; j = ri(i + 1); [E[i], E[j]] = [E[j], E[i]]; }
  const st = { W, E, e: 0 }; st.e = energy(st); return st;
}
const reps = [], temps = [];
for (let r = 0; r < NR; r++) { reps.push(rnd()); temps.push(0.25 * Math.pow(6 / 0.25, NR > 1 ? r / (NR - 1) : 0)); }
let best = { e: Infinity };
for (let round = 0; round < ROUNDS; round++) {
  for (let r = 0; r < NR; r++) {
    const st = reps[r], T = temps[r];
    for (let it = 0; it < SWEEP; it++) {
      const arr = R() < 0.5 ? st.W : st.E, a1 = ri(26), a2 = ri(26);
      if (a1 === a2) continue;
      [arr[a1], arr[a2]] = [arr[a2], arr[a1]];
      const e = energy(st);
      if (e <= st.e || R() < Math.exp((st.e - e) / T)) st.e = e; else [arr[a1], arr[a2]] = [arr[a2], arr[a1]];
      if (st.e < best.e) best = { e: st.e, W: st.W.slice(), E: st.E.slice() };
    }
  }
  for (let r = round % 2; r + 1 < NR; r += 2) {
    const A = reps[r], B = reps[r + 1], dd = (A.e - B.e) * (1 / temps[r] - 1 / temps[r + 1]);
    if (dd >= 0 || R() < Math.exp(dd)) { reps[r] = B; reps[r + 1] = A; }
  }
}
energy(best);
console.log(JSON.stringify({ e: best.e, pt: Array.from(p, x => AZ[pnToAZ[x]]).join('') }));
