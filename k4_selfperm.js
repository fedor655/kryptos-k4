'use strict';
// K4 = P + T(P), CYCLE-WALK test: key_i = X(p_pi(i)).  Walking a cycle of pi from a crib position,
// every plaintext letter of the cycle is forced; each further crib position on the cycle and the return to
// the start are checks.  Permutations: K3-style rotations/recipes, columnar w2..8 all orders, decimations,
// rail fence; and inverses.  12 tableaux x indicator AZ/KA.  Prints survivors with >= MINCHK checks and the
// quadgram score of all forced letters (English ~ -4.5/quadgram, random ~ -8).
const fs = require('fs');
const path = require('path');
const raw = fs.readFileSync(path.join(__dirname, 'quadgrams_big.f32'));
const QG = new Float32Array(raw.length / 4);
for (let i = 0; i < QG.length; i++) QG[i] = raw.readFloatLE(i * 4);
const MINCHK = +(process.argv[2] || 4);
const AZ = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', KA = 'KRYPTOSABCDEFGHIJLMNQUVWXZ';
const K4 = process.argv[3] || 'OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKUHUAUEKCAR';
const N = 97;
const crib = new Array(N).fill(-1);
'EASTNORTHEAST'.split('').forEach((ch, t) => { crib[21 + t] = AZ.indexOf(ch); });
'BERLINCLOCK'.split('').forEach((ch, t) => { crib[63 + t] = AZ.indexOf(ch); });
const idx = (A) => { const m = new Array(26); for (let i = 0; i < 26; i++) m[AZ.indexOf(A[i])] = i; return m; }; // letter->pos
const tables = [['AZ', AZ, AZ], ['KA', KA, KA], ['KA>AZ', KA, AZ], ['AZ>KA', AZ, KA]];
const forms = [['Vig', (c, p) => (c - p + 26) % 26], ['Beau', (c, p) => (c + p) % 26], ['VBeau', (c, p) => (p - c + 26) % 26]];
const variants = [];
for (const [tn, PA, CA] of tables) for (const [fn, f] of forms) for (const [xn, X] of [['AZ', AZ], ['KA', KA]])
  variants.push({ name: `${tn}/${fn}/${xn}`, Pi: idx(PA), Ci: idx(CA), f, Xl: Array.from(X, ch => AZ.indexOf(ch)) });
const ct = Array.from(K4, ch => AZ.indexOf(ch));

function rot(n, w, cw) {
  const rows = Math.ceil(n / w), out = [];
  const cols = []; for (let c = 0; c < w; c++) cols.push(cw ? c : w - 1 - c);
  for (const c of cols) for (let t = 0; t < rows; t++) { const r = cw ? rows - 1 - t : t; const v = r * w + c; if (v < n) out.push(v); }
  return out;
}
function* perms() {
  for (let w = 2; w <= 48; w++) for (const cw of [true, false]) yield [`rot w${w} ${cw}`, rot(N, w, cw)];
  for (let w1 = 2; w1 <= 24; w1++) for (let w2 = 2; w2 <= 48; w2++) {
    const a = rot(N, w1, true), b = rot(N, w2, true), comp = b.map(i => a[i]);
    for (let sh = 0; sh < N; sh++) yield [`K3 w${w1}/${w2} s${sh}`, comp.map((_, j) => comp[(j + sh) % N])];
  }
  for (let w = 2; w <= 8; w++) {
    const H = Math.ceil(N / w), base = []; for (let c = 0; c < w; c++) base.push(c);
    const permute = function* (arr, k = 0) {
      if (k === arr.length) { yield arr.slice(); return; }
      for (let i = k; i < arr.length; i++) { [arr[k], arr[i]] = [arr[i], arr[k]]; yield* permute(arr, k + 1); [arr[k], arr[i]] = [arr[i], arr[k]]; }
    };
    for (const order of permute(base)) {
      const seq = []; for (const c of order) for (let r = 0; r < H; r++) { const v = r * w + c; if (v < N) seq.push(v); }
      yield [`col w${w} ${order.join('')}`, seq];
    }
  }
  for (let a = 1; a < N; a++) for (let b = 0; b < N; b++) { const s = []; for (let i = 0; i < N; i++) s.push((a * i + b) % N); yield [`dec a${a} b${b}`, s]; }
  for (let rails = 2; rails <= 12; rails++) {
    const cyc = []; for (let r = 0; r < rails; r++) cyc.push(r); for (let r = rails - 2; r > 0; r--) cyc.push(r);
    const s = Array.from({ length: N }, (_, i) => i).sort((x, y) => (cyc[x % cyc.length] - cyc[y % cyc.length]) || (x - y));
    yield [`rail ${rails}`, s];
  }
}
let count = 0, survivors = [];
const pt = new Int32Array(N);
function test(name, pi) {
  for (const v of variants) {
    pt.fill(-1);
    let checks = 0, bad = false;
    const seen = new Uint8Array(N);
    for (let s0 = 0; s0 < N && !bad; s0++) {
      if (crib[s0] < 0 || seen[s0]) continue;
      // walk the cycle starting at s0
      let i = s0, p = crib[s0];
      pt[i] = p; seen[i] = 1;
      for (let step = 0; step < N; step++) {
        const key = v.f(v.Ci[ct[i]], v.Pi[p]);
        const j = pi[i], pj = v.Xl[key];        // key_i = X(p_j)  ->  p_j = X[key]
        if (crib[j] >= 0 || pt[j] >= 0) {
          const want = pt[j] >= 0 ? pt[j] : crib[j];
          checks++;
          if (want !== pj) { bad = true; break; }
          if (j === s0 || seen[j]) break;
        }
        pt[j] = pj; seen[j] = 1; i = j; p = pj;
      }
    }
    count++;
    if (!bad && checks >= MINCHK) {
      let sc = 0, nq = 0;
      for (let k = 0; k + 3 < N; k++) if (pt[k] >= 0 && pt[k + 1] >= 0 && pt[k + 2] >= 0 && pt[k + 3] >= 0) { sc += QG[((pt[k] * 26 + pt[k + 1]) * 26 + pt[k + 2]) * 26 + pt[k + 3]]; nq++; }
      const txt = Array.from(pt, x => x >= 0 ? AZ[x] : '.').join('');
      survivors.push({ name, v: v.name, checks, q: nq ? sc / nq : 0, nq, txt });
    }
  }
}
const FILTER = process.argv[4] || '';
for (const [name, p] of perms()) {
  if (FILTER && !name.startsWith(FILTER)) continue;
  test(name, p);
  const inv = new Array(N); p.forEach((val, i) => { inv[val] = i; });
  test(name + ' ^-1', inv);
}
survivors.sort((a, b) => b.checks - a.checks || b.q - a.q);
console.log(`tested ${count.toLocaleString()} (permutation x variant); survivors with >= ${MINCHK} checks: ${survivors.length}`);
for (const s of survivors.slice(0, 12)) console.log(`  ${s.checks} checks, ${s.q.toFixed(2)}/quadgram over ${s.nq}: ${s.name} ${s.v}\n     ${s.txt}`);
