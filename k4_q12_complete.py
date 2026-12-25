# -*- coding: utf-8 -*-
"""Достройка вариантов «маска + обычная таблица + периодический ключ» до ПОЛНОГО текста:
неизвестные места остальных букв скрытого алфавита и ключи слотов без подсказок подбираются отжигом по четырёхбуквенной модели.
Для каждого случая то же делается с контрольным (подложенным) текстом."""
import itertools, math, random, sys
import numpy as np
from k4_polyphonic import CT, ALPH, POS, PT
from k4_q12_enum import P4, AZ
from k4_q12_enum2 import setup, search, plant, PT0

LQ = np.log(P4 + 1e-12).ravel()

def qscore(p): return float(LQ[p[:-3] * 17576 + p[1:-2] * 676 + p[2:-1] * 26 + p[3:]].sum())
ENGLISH = qscore(np.array([AZ.index(c) for c in PT0]))

def candidates_top(ct, L, hidden, std, sign, maxfree, topn):
    """возвращает лучшие варианты (amap) по частичной триграммной оценке"""
    from k4_q12_enum import decrypt, loglik
    st = setup(ct, L, hidden, std, sign)
    if st is None: return None
    comps, slots = st; n = len(comps)
    if n - 1 > maxfree: return None
    # перебор через search нельзя: он не отдаёт amap, поэтому повторяем отбор здесь
    import k4_q12_enum2 as E
    S = ALPH[std]; cof = {}; pot = {}
    for k, d in enumerate(comps):
        for ch, v in d.items(): cof[ch] = k; pot[ch] = v
    W = np.zeros((n, n, 26)); crib = set(POS)
    for i, ch in enumerate(ct):
        s = i % L
        if i in crib or s not in slots: continue
        i0 = slots[s][0]
        if hidden == "plain":
            cs = cof[PT[i0]]; a = (sign * (S.index(ch) - S.index(ct[i0])) + pot[PT[i0]]) % 26
            for l in pot: W[cs, cof[l], (a - pot[l]) % 26] += E.LOGF[AZ.index(l)] - E.OTHER
        else:
            if ch not in pot: continue
            cs = cof[ct[i0]]; ci = cof[ch]
            for dlt in range(26):
                W[cs, ci, dlt] += E.LOGF[AZ.index(S[(sign * (pot[ch] - pot[ct[i0]] + dlt) + S.index(PT[i0])) % 26])]
    shape = (26,) * (n - 1)
    grids = [np.zeros(shape, dtype=np.int8)] + [np.arange(26, dtype=np.int8).reshape([26 if j == k else 1 for j in range(n - 1)]) * np.ones(shape, dtype=np.int8) for k in range(n - 1)]
    total = np.zeros(shape, dtype=np.float32); ok = np.ones(shape, dtype=bool)
    for a in range(n):
        for b in range(n):
            D = (grids[b].astype(np.int16) - grids[a]) % 26
            if a != b or hidden == "cipher": total += W[a, b][D].astype(np.float32)
            if a < b:
                forb = np.zeros(26, dtype=bool)
                for l1, v1 in comps[a].items():
                    for l2, v2 in comps[b].items(): forb[(v1 - v2) % 26] = True
                ok &= ~forb[D]
    total = np.where(ok, total, -np.inf); flat = total.ravel()
    k = min(400, int(ok.sum()))
    if k == 0: return []
    idx = np.argpartition(-flat, k - 1)[:k]; out = []
    for f in idx:
        offs = [0] + list(np.unravel_index(int(f), shape))
        amap = {ch: (v + int(offs[kk])) % 26 for kk, d in enumerate(comps) for ch, v in d.items()}
        text, masks = decrypt(ct, L, hidden, std, sign, amap)
        out.append((loglik(masks), amap))
    out.sort(key=lambda t: -t[0])
    return [a for _, a in out[:topn]]

def complete(ct, L, hidden, std, sign, amap, rnd, steps=5000, restarts=3):
    S = ALPH[std]; s2az = np.array([AZ.index(ch) for ch in S])
    key = {}
    for i in POS:
        if hidden == "plain": key[i % L] = (S.index(ct[i]) - sign * amap[PT[i]]) % 26
        else: key[i % L] = (amap[ct[i]] - sign * S.index(PT[i])) % 26
    unk_slots = [s for s in range(L) if s not in key]
    unk_letters = [ch for ch in AZ if ch not in amap]; free_vals = [v for v in range(26) if v not in set(amap.values())]
    ctS = np.array([S.index(ch) for ch in ct]); ctA = np.array([AZ.index(ch) for ch in ct]); slot = np.arange(len(ct)) % L
    best = (-1e18, None)
    for _ in range(restarts):
        perm = free_vals[:]; rnd.shuffle(perm)
        karr = np.array([key.get(s, rnd.randrange(26)) for s in range(L)])
        def build():
            if hidden == "plain":
                inv = np.zeros(26, dtype=np.int64)
                for ch, v in amap.items(): inv[v] = AZ.index(ch)
                for ch, v in zip(unk_letters, perm): inv[v] = AZ.index(ch)
                return inv[(sign * (ctS - karr[slot])) % 26]
            y = np.zeros(26, dtype=np.int64)
            for ch, v in amap.items(): y[AZ.index(ch)] = v
            for ch, v in zip(unk_letters, perm): y[AZ.index(ch)] = v
            return s2az[(sign * (y[ctA] - karr[slot])) % 26]
        cur = qscore(build()); T0, T1 = 2.5, 0.15
        for step in range(steps):
            T = T0 * (T1 / T0) ** (step / steps)
            if unk_slots and rnd.random() < 0.3:
                s = rnd.choice(unk_slots); old = karr[s]; karr[s] = rnd.randrange(26)
                new = qscore(build())
                if new >= cur or rnd.random() < math.exp((new - cur) / T): cur = new
                else: karr[s] = old
            else:
                a, b = rnd.sample(range(len(perm)), 2); perm[a], perm[b] = perm[b], perm[a]
                new = qscore(build())
                if new >= cur or rnd.random() < math.exp((new - cur) / T): cur = new
                else: perm[a], perm[b] = perm[b], perm[a]
        if cur > best[0]: best = (cur, "".join(AZ[i] for i in build()))
    return best

if __name__ == "__main__":
    rnd = random.Random(17)
    print("оценка настоящего английского текста той же длины: %.1f" % ENGLISH)
    cases = [("cipher", "AZ", 16), ("cipher", "KA", 16), ("cipher", "AZ", 19), ("cipher", "KA", 19), ("cipher", "AZ", 20), ("cipher", "KA", 20),
             ("plain", "KA", 20), ("plain", "AZ", 19)]
    for hidden, std, L in cases:
        tag = f"{'Q1' if hidden == 'plain' else 'Q2'} таблица {std} период {L}"
        cands = candidates_top(CT, L, hidden, std, 1, 5, 25)
        res = sorted((complete(CT, L, hidden, std, 1, a, rnd) for a in cands), reverse=True)
        # контроль
        ctl = "нет"
        for _ in range(6):
            c = plant(L, hidden, std, 1, rnd); cc = candidates_top(c, L, hidden, std, 1, 5, 25)
            if cc:
                r = sorted((complete(c, L, hidden, std, 1, a, rnd) for a in cc), reverse=True)[0]
                ctl = "%.1f, верных букв %d/97" % (r[0], sum(x == y for x, y in zip(r[1], PT0))); break
        print(f"{tag}: лучший достроенный вариант {res[0][0]:.1f} | контроль: {ctl}\n      {res[0][1]}", flush=True)
