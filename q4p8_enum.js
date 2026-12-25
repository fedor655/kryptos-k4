'use strict';
// Quagmire IV (две ПРОИЗВОЛЬНЫЕ скрытые замены + периодический ключ), полный перебор вместо отжига.
// Подсказки дают линейные уравнения y(c) = x(p) + k[слот] (mod 26) на места букв в двух алфавитах.
// Решения образуют небольшое семейство (у K4 при периоде 8 - 9 свободных параметров); перебираем его ЦЕЛИКОМ
// с отсечением по взаимной однозначности, каждое решение оцениваем по частично расшифрованному тексту.
//   этап 1: перебор, оценка по классам букв (13 букв из подсказок + «прочая»), лучшие K1;
//   этап 2: лучевой поиск мест остальных букв шифра, лучшие K2;
//   этап 3: опознание «прочих» букв по четырёхбуквенной модели.
// Запуск: node q4p8_enum.js задание.json результат.json
const fs = require('fs');
const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const lm = JSON.parse(fs.readFileSync('class15_lm.json', 'utf8'));
const X = lm.X, T3 = Float64Array.from(lm.T);
// Оценка = логарифм ОТНОШЕНИЯ правдоподобий: английский текст против ложного ключа. При ложном ключе каждая из 13 известных букв
// выпадает с вероятностью 1/26, а «прочая» - с вероятностью 1/2. Без этой поправки оценка поощряет варианты, где много «прочих» букв.
for (let ab = 0; ab < 225; ab++) { for (let c = 0; c < 13; c++) T3[ab * 15 + c] += Math.log(26); T3[ab * 15 + 13] += Math.log(2); }
const qbuf = fs.readFileSync('quadgrams_big.f32');
const Q = new Float32Array(qbuf.buffer, qbuf.byteOffset, 456976);
const ct = job.ct, n = ct.length, L = job.L, d = job.d || 0;
const K1 = job.K1 || 200000, K2 = job.K2 || 3000, BEAM = job.beam || 8;
const ctI = new Int32Array(n); for (let i = 0; i < n; i++) ctI[i] = ct.charCodeAt(i) - 65;
const slotArr = job.slots ? Int32Array.from(job.slots) : null;      // необязательная явная раскладка «позиция -> слот ключа»
const slotOf = i => slotArr ? slotArr[i] : (i + (i >= 63 ? d : 0)) % L;
// необязательная известная добавка к ключу на каждой позиции (например, прогрессивный ключ): y = x + k[слот] + off[i]
const posOff = new Int32Array(n); if (job.offs) for (let i = 0; i < n; i++) posOff[i] = ((job.offs[i] % 26) + 26) % 26;
const FIRST = job.noUnitGauge ? Array.from({ length: 26 }, (_, i) => i) : [1, 2, 13];

// --- переменные и уравнения
const nx = X.length; const xVarOfLetter = new Int32Array(26).fill(-1);
for (let j = 0; j < nx; j++) xVarOfLetter[X.charCodeAt(j) - 65] = j;
const yLetters = []; const yVarOfLetter = new Int32Array(26).fill(-1);
for (const [pos] of job.cribs) { const c = ctI[pos]; if (yVarOfLetter[c] < 0) { yVarOfLetter[c] = nx + yLetters.length; yLetters.push(c); } }
const ny = yLetters.length, nv = nx + ny + L;
const EY = [], EX = [], EK = [], EO = []; const slotHas = new Uint8Array(L);
for (const [pos, pl] of job.cribs) {
  const xv = xVarOfLetter[pl.charCodeAt(0) - 65]; if (xv < 0) throw new Error('буква подсказки вне списка X');
  EY.push(yVarOfLetter[ctI[pos]]); EX.push(xv); EK.push(nx + ny + slotOf(pos)); EO.push(posOff[pos]); slotHas[slotOf(pos)] = 1;
}
for (let s = 0; s < L; s++) if (!slotHas[s]) throw new Error('слот без подсказки: ' + s);
const ne = EY.length; const eqOf = Array.from({ length: nv }, () => []);
for (let e = 0; e < ne; e++) { eqOf[EY[e]].push(e); eqOf[EX[e]].push(e); eqOf[EK[e]].push(e); }

// --- порядок ветвления (жадно: переменная, определяющая больше всего других)
function closure(set) {
  let ch = true;
  while (ch) { ch = false; for (let e = 0; e < ne; e++) { const a = set[EY[e]], b = set[EX[e]], c = set[EK[e]]; if (a + b + c === 2) { set[EY[e]] = set[EX[e]] = set[EK[e]] = 1; ch = true; } } }
  let s = 0; for (let v = 0; v < nv; v++) s += set[v]; return s;
}
const first = job.cribs[0]; const gx = xVarOfLetter[first[1].charCodeAt(0) - 65], gk = nx + ny + slotOf(first[0]);
let det = new Uint8Array(nv); det[gx] = 1; det[gk] = 1; closure(det);
const order = [];
while (true) {
  let cur = 0; for (let v = 0; v < nv; v++) cur += det[v];
  if (cur === nv) break;
  let best = -1, bestGain = -1;
  for (let v = 0; v < nv; v++) {
    if (det[v]) continue; if (order.length === 0 && v >= nx) continue;      // первое ветвление - по букве открытого текста
    const t = Uint8Array.from(det); t[v] = 1; const g = closure(t);
    if (g > bestGain) { bestGain = g; best = v; }
  }
  det[best] = 1; closure(det); order.push(best);
}
const nb = order.length;
process.stderr.write(`[${job.name}] переменных ${nv} (x ${nx}, y ${ny}, ключ ${L}), уравнений ${ne}, свободных параметров ${nb}\n`);

// --- состояние поиска
const val = new Int8Array(nv).fill(-1); let usedX = 0, usedY = 0; const trail = new Int32Array(nv + 4); let tp = 0;
function assign(v, value) {
  const cur = val[v];
  if (cur >= 0) return cur === value;
  if (v < nx) { if (usedX & (1 << value)) return false; usedX |= 1 << value; }
  else if (v < nx + ny) { if (usedY & (1 << value)) return false; usedY |= 1 << value; }
  val[v] = value; trail[tp++] = v;
  const eqs = eqOf[v];
  for (let q = 0; q < eqs.length; q++) {
    const e = eqs[q], yv = EY[e], xv = EX[e], kv = EK[e], o = EO[e]; const a = val[yv], b = val[xv], c = val[kv];
    if (b >= 0 && c >= 0) { let t = (b + c + o) % 26; if (a >= 0) { if (a !== t) return false; } else if (!assign(yv, t)) return false; }
    else if (a >= 0 && b >= 0) { let t = (a - b - o + 52) % 26; if (!assign(kv, t)) return false; }
    else if (a >= 0 && c >= 0) { let t = (a - c - o + 52) % 26; if (!assign(xv, t)) return false; }
  }
  return true;
}
function undo(to) {
  while (tp > to) { const v = trail[--tp], value = val[v]; if (v < nx) usedX &= ~(1 << value); else if (v < nx + ny) usedY &= ~(1 << value); val[v] = -1; }
}

// --- оценка листа
const posY = new Int32Array(n), posK = new Int32Array(n);
for (let i = 0; i < n; i++) { posY[i] = yVarOfLetter[ctI[i]]; posK[i] = nx + ny + slotOf(i); }
const invx = new Int8Array(26);
function score1() {
  invx.fill(13); for (let j = 0; j < nx; j++) invx[val[j]] = j;
  let p2 = 14, p1 = 14, s = 0;
  for (let i = 0; i < n; i++) {
    const yv = posY[i]; let t = 14;
    if (yv >= 0) { let v = (val[yv] - val[posK[i]] - posOff[i] + 52) % 26; t = invx[v]; }
    s += T3[(p2 * 15 + p1) * 15 + t]; p2 = p1; p1 = t;
  }
  return s;
}
// истина (для контроля)
let truthScore1 = null, truthTok2 = null, truthScore2 = null;
const clsOf = ch => { const j = X.indexOf(ch); return j < 0 ? 13 : j; };
if (job.truth) {
  let p2 = 14, p1 = 14, s = 0, s2 = 0, q2 = 14, q1 = 14;
  for (let i = 0; i < n; i++) {
    const full = clsOf(job.truth[i]); const t = posY[i] >= 0 ? full : 14;
    s += T3[(p2 * 15 + p1) * 15 + t]; p2 = p1; p1 = t;
    s2 += T3[(q2 * 15 + q1) * 15 + full]; q2 = q1; q1 = full;
  }
  truthScore1 = s; truthScore2 = s2;
}
const cap = 2 * K1; let sc = new Float64Array(cap), st = new Int8Array(cap * nv), cnt = 0, thr = -Infinity;
let leaves = 0, better1 = 0, nodes = 0;
function compact() {
  const idx = Array.from({ length: cnt }, (_, i) => i).sort((a, b) => sc[b] - sc[a]).slice(0, K1);
  const sc2 = new Float64Array(cap), st2 = new Int8Array(cap * nv);
  for (let r = 0; r < idx.length; r++) { sc2[r] = sc[idx[r]]; st2.set(st.subarray(idx[r] * nv, idx[r] * nv + nv), r * nv); }
  sc = sc2; st = st2; cnt = idx.length; thr = sc[cnt - 1];
}
function leaf() {
  leaves++;
  const s = score1();
  if (truthScore1 !== null && s > truthScore1 + 1e-9) better1++;
  if (s <= thr) return;
  sc[cnt] = s; st.set(val, cnt * nv); cnt++;
  if (cnt === cap) compact();
}
// разбиение полного перебора на независимые части (для 10 параметров): часть shard[0] из shard[1] - по значению ВТОРОЙ ветвящейся переменной
const shardK = job.shard ? job.shard[0] : 0, shardN = job.shard ? job.shard[1] : 0;
function dfs(level, bd) {
  if (level === nb) { leaf(); return; }
  const v = order[level]; nodes++;
  if (val[v] >= 0) { dfs(level + 1, bd); return; }
  const save = tp;
  if (level === 0) { for (const value of FIRST) { if (assign(v, value)) dfs(1, 1); undo(save); } }
  else for (let value = 0; value < 26; value++) {
    if (bd === 1 && shardN > 0 && value % shardN !== shardK) continue;
    if (assign(v, value)) dfs(level + 1, bd + 1); undo(save);
  }
}
// --- лучевой вариант для длинных периодов, где полный перебор невозможен: на каждом уровне оставляем W лучших частичных решений
const funi = new Float64Array(nx); for (let j = 0; j < nx; j++) funi[j] = Math.exp(T3[(14 * 15 + 14) * 15 + j]) / 26;
function scorePartial() {
  let m = 0, sumf = 0; invx.fill(-1);
  for (let j = 0; j < nx; j++) if (val[j] >= 0) { invx[val[j]] = j; m++; sumf += funi[j]; }
  const full = m === nx, restLLR = full ? 0 : Math.log((1 - sumf) / ((26 - m) / 26));
  let p2 = 14, p1 = 14, s = 0;
  for (let i = 0; i < n; i++) {
    const yv = posY[i]; let t = 14;
    if (yv >= 0) { const a = val[yv], b = val[posK[i]];
      if (a >= 0 && b >= 0) { let v = (a - b - posOff[i] + 52) % 26; const j = invx[v];
        if (j >= 0) t = j; else if (full) t = 13; else s += restLLR; } }
    if (t !== 14) s += T3[(p2 * 15 + p1) * 15 + t];
    p2 = p1; p1 = t;
  }
  return s;
}
function beamSearch(W) {
  let curBuf = Int8Array.from(val), curN = 1; const capN = 2 * W;
  for (let level = 0; level < nb; level++) {
    const v = order[level]; let nxtBuf = new Int8Array(capN * nv), nxtSc = new Float32Array(capN), nN = 0, thrB = -Infinity;
    const compactBeam = () => {
      const tmp = Float32Array.from(nxtSc.subarray(0, nN)).sort(); const cut = tmp[nN - W]; let w = 0;
      for (let r = 0; r < nN && w < W; r++) if (nxtSc[r] >= cut) { if (w !== r) { nxtBuf.copyWithin(w * nv, r * nv, r * nv + nv); nxtSc[w] = nxtSc[r]; } w++; }
      nN = w; thrB = cut;
    };
    const push = sp => { if (sp > thrB) { nxtBuf.set(val, nN * nv); nxtSc[nN++] = sp; if (nN === capN) compactBeam(); } };
    for (let s = 0; s < curN; s++) {
      usedX = 0; usedY = 0; tp = 0;
      for (let q = 0; q < nv; q++) { const x = curBuf[s * nv + q]; val[q] = x; if (x >= 0) { if (q < nx) usedX |= 1 << x; else if (q < nx + ny) usedY |= 1 << x; } }
      if (val[v] >= 0) { push(scorePartial()); continue; }
      if (level === 0) { for (const value of FIRST) { if (assign(v, value)) push(scorePartial()); undo(0); } }
      else for (let value = 0; value < 26; value++) { if (assign(v, value)) push(scorePartial()); undo(0); }
    }
    if (nN > W) compactBeam();
    let bestS = -Infinity; for (let r = 0; r < nN; r++) if (nxtSc[r] > bestS) bestS = nxtSc[r];
    process.stderr.write(`[${job.name}] луч, уровень ${level + 1}/${nb}: состояний ${nN}, лучшая частичная оценка ${bestS.toFixed(1)}, ${((Date.now() - t0) / 1000).toFixed(0)} с\n`);
    curBuf = nxtBuf; curN = nN;
  }
  for (let s = 0; s < curN; s++) { for (let q = 0; q < nv; q++) val[q] = curBuf[s * nv + q]; leaf(); }
}
const t0 = Date.now();
const cacheFile = process.argv[3] + '.stage1.bin';
if (job.reuse && fs.existsSync(cacheFile)) {
  const b = fs.readFileSync(cacheFile); cnt = b.readInt32LE(0); leaves = b.readDoubleLE(4); better1 = b.readDoubleLE(12);
  sc = new Float64Array(cap); st = new Int8Array(cap * nv);
  sc.set(new Float64Array(b.buffer.slice(b.byteOffset + 20, b.byteOffset + 20 + cnt * 8)));
  st.set(new Int8Array(b.buffer.slice(b.byteOffset + 20 + cnt * 8, b.byteOffset + 20 + cnt * 8 + cnt * nv)));
} else {
  if (!assign(gx, 0) || !assign(gk, 0)) throw new Error('противоречие в калибровке');
  if (job.beamW) beamSearch(job.beamW); else dfs(0, 0);
  if (cnt > K1) compact();
  const head = Buffer.alloc(20); head.writeInt32LE(cnt, 0); head.writeDoubleLE(leaves, 4); head.writeDoubleLE(better1, 12);
  fs.writeFileSync(cacheFile, Buffer.concat([head, Buffer.from(sc.buffer, 0, cnt * 8), Buffer.from(st.buffer, 0, cnt * nv)]));
}
const ord1 = Array.from({ length: cnt }, (_, i) => i).sort((a, b) => sc[b] - sc[a]);
process.stderr.write(`[${job.name}] этап 1: листьев ${leaves}, оставлено ${cnt}, лучший ${cnt ? sc[ord1[0]].toFixed(1) : '-'}, порог ${cnt ? sc[ord1[cnt - 1]].toFixed(1) : '-'}` +
  (truthScore1 !== null ? `, истина ${truthScore1.toFixed(1)} (лучше неё ${better1})` : '') + `, ${((Date.now() - t0) / 1000).toFixed(0)} с\n`);

// --- этап 2: места остальных букв шифра (лучевой поиск)
const rest = []; { const c = new Int32Array(26); for (let i = 0; i < n; i++) c[ctI[i]]++; for (let l = 0; l < 26; l++) if (c[l] && yVarOfLetter[l] < 0) rest.push([l, c[l]]); rest.sort((a, b) => b[1] - a[1]); }
const restL = rest.map(r => r[0]); const nr = restL.length;
const yAll = new Int8Array(26), kAll = new Int8Array(L);
function score2() {
  let p2 = 14, p1 = 14, s = 0;
  for (let i = 0; i < n; i++) {
    const yy = yAll[ctI[i]]; let t = 14;
    if (yy >= 0) { let v = (yy - kAll[slotOf(i)] - posOff[i] + 52) % 26; t = invx[v]; }
    s += T3[(p2 * 15 + p1) * 15 + t]; p2 = p1; p1 = t;
  }
  return s;
}
const res2 = [];
for (let r = 0; r < cnt; r++) {
  const base = ord1[r] * nv; const v0 = st.subarray(base, base + nv);
  invx.fill(13); for (let j = 0; j < nx; j++) invx[v0[j]] = j;
  for (let s = 0; s < L; s++) kAll[s] = v0[nx + ny + s];
  let used = 0; const y0 = new Int8Array(26).fill(-1);
  for (let j = 0; j < ny; j++) { y0[yLetters[j]] = v0[nx + j]; used |= 1 << v0[nx + j]; }
  let beam = [{ y: y0, used, s: sc[ord1[r]] }];
  for (let q = 0; q < nr; q++) {
    const l = restL[q]; const next = [];
    for (const b of beam) {
      yAll.set(b.y);
      for (let f = 0; f < 26; f++) {
        if (b.used & (1 << f)) continue;
        yAll[l] = f; next.push({ y: null, used: b.used | (1 << f), s: score2(), par: b, f });
      }
    }
    next.sort((a, b) => b.s - a.s); next.length = Math.min(next.length, BEAM);
    for (const x of next) { x.y = Int8Array.from(x.par.y); x.y[l] = x.f; x.par = null; }
    beam = next;
  }
  res2.push({ s2: beam[0].s, s1: sc[ord1[r]], y: beam[0].y, v: Int8Array.from(v0), r1: r });
}
res2.sort((a, b) => b.s2 - a.s2);
process.stderr.write(`[${job.name}] этап 2: лучший ${res2.length ? res2[0].s2.toFixed(1) : '-'}` + (truthScore2 !== null ? `, истина ${truthScore2.toFixed(1)}` : '') + `, ${((Date.now() - t0) / 1000).toFixed(0)} с\n`);

// --- этап 3: опознание «прочих» букв
const rare = []; for (let l = 0; l < 26; l++) if (xVarOfLetter[l] < 0) rare.push(l);
let seed = 12345; const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
function qscore(p) { let s = 0; for (let i = 0; i + 3 < n; i++) s += Q[((p[i] * 26 + p[i + 1]) * 26 + p[i + 2]) * 26 + p[i + 3]]; return s; }
const out = [];
for (let r = 0; r < Math.min(K2, res2.length); r++) {
  const c = res2[r]; const xv = new Int32Array(n); const letterOfX = new Int32Array(26).fill(-1);
  for (let j = 0; j < nx; j++) letterOfX[c.v[j]] = X.charCodeAt(j) - 65;
  const freeX = []; for (let v = 0; v < 26; v++) if (letterOfX[v] < 0) freeX.push(v);
  for (let i = 0; i < n; i++) { let v = (c.y[ctI[i]] - c.v[nx + ny + slotOf(i)] - posOff[i] + 52) % 26; xv[i] = v; }
  let bestS = -1e18, bestP = null; const p = new Int32Array(n);
  for (let rs = 0; rs < 8; rs++) {
    const perm = rare.slice(); for (let i = perm.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [perm[i], perm[j]] = [perm[j], perm[i]]; }
    const map = Int32Array.from(letterOfX); const build = () => { for (let i = 0; i < freeX.length; i++) map[freeX[i]] = perm[i]; for (let i = 0; i < n; i++) p[i] = map[xv[i]]; return qscore(p); };
    let cur = build(), imp = true;
    while (imp) {
      imp = false;
      for (let a = 0; a < perm.length; a++) for (let b = a + 1; b < perm.length; b++) {
        [perm[a], perm[b]] = [perm[b], perm[a]]; const s = build();
        if (s > cur + 1e-9) { cur = s; imp = true; } else [perm[a], perm[b]] = [perm[b], perm[a]];
      }
    }
    if (cur > bestS) { bestS = build(); bestP = Array.from(p, x => String.fromCharCode(65 + x)).join(''); }
  }
  const o = { s3: bestS, s2: c.s2, s1: c.s1, r1: c.r1, r2: r, text: bestP };
  if (job.truth) o.match = [...bestP].filter((ch, i) => ch === job.truth[i]).length;
  out.push(o);
}
out.sort((a, b) => b.s3 - a.s3);
const result = { name: job.name, L, d, nb, leaves, kept: cnt, truthScore1, better1, truthScore2, best2: res2.length ? res2[0].s2 : null,
  truthQ: job.truth ? qscore(Int32Array.from(job.truth, ch => ch.charCodeAt(0) - 65)) : null, sec: (Date.now() - t0) / 1000, top: out };
fs.writeFileSync(process.argv[3], JSON.stringify(result));
process.stderr.write(`[${job.name}] этап 3: лучший ${out.length ? out[0].s3.toFixed(1) + ' ' + out[0].text + (job.truth ? ' совпало ' + out[0].match : '') : '-'}\n`);
