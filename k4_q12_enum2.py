# -*- coding: utf-8 -*-
"""Быстрый полный перебор для «маска + обычная таблица + периодический ключ» на периодах, которые подсказки не опровергают.
Все свободные сдвиги между группами букв перебираются сразу (numpy), отбор по частотам букв, затем триграммная оценка.
Для каждого случая: контроль (подложенный текст с тем же устройством) и нулевая модель (буквы вне подсказок перемешаны)."""
import itertools, math, random, sys
import numpy as np
from k4_polyphonic import CT, ALPH, POS, PT
from k4_q12_enum import components, decrypt, loglik, P4, AZ

F1 = P4.sum(axis=(1, 2, 3)); LOGF = np.log(F1)
PTSET = sorted({PT[i] for i in POS})
OTHER = math.log(sum(F1[AZ.index(ch)] for ch in AZ if ch not in PTSET) / (26 - len(PTSET)))

def setup(ct, L, hidden, std, sign):
    S = ALPH[std]; slots = {}
    for i in POS: slots.setdefault(i % L, []).append(i)
    edges = []
    for g in slots.values():
        for j in g[1:]:
            i = g[0]
            if hidden == "plain": edges.append((PT[i], PT[j], (sign * (S.index(ct[i]) - S.index(ct[j]))) % 26))
            else: edges.append((ct[i], ct[j], (sign * (S.index(PT[i]) - S.index(PT[j]))) % 26))
    nodes = sorted({PT[i] for i in POS} if hidden == "plain" else {ct[i] for i in POS})
    comps = components(edges, nodes)
    if comps is None: return None
    comps.sort(key=len, reverse=True)
    return comps, slots

def search(ct, L, hidden, std, sign, maxfree=5, topk=150):
    st = setup(ct, L, hidden, std, sign)
    if st is None: return None
    comps, slots = st; n = len(comps)
    if n - 1 > maxfree: return "many", n - 1
    S = ALPH[std]
    cof = {}; pot = {}
    for k, d in enumerate(comps):
        for ch, v in d.items(): cof[ch] = k; pot[ch] = v
    W = np.zeros((n, n, 26)); const = 0.0
    crib = set(POS)
    for i, ch in enumerate(ct):
        s = i % L
        if i in crib or s not in slots: continue
        i0 = slots[s][0]
        if hidden == "plain":
            cs = cof[PT[i0]]; a = (sign * (S.index(ch) - S.index(ct[i0])) + pot[PT[i0]]) % 26
            const += OTHER
            for l in pot:
                W[cs, cof[l], (a - pot[l]) % 26] += LOGF[AZ.index(l)] - OTHER
        else:
            if ch not in pot: continue
            cs = cof[ct[i0]]; ci = cof[ch]
            for dlt in range(26):
                letter = S[(sign * (pot[ch] - pot[ct[i0]] + dlt) + S.index(PT[i0])) % 26]
                W[cs, ci, dlt] += LOGF[AZ.index(letter)]
    shape = (26,) * (n - 1)
    grids = [np.zeros(shape, dtype=np.int8)] + [np.arange(26, dtype=np.int8).reshape([26 if j == k else 1 for j in range(n - 1)]) * np.ones(shape, dtype=np.int8) for k in range(n - 1)] if n > 1 else [np.zeros((), dtype=np.int8)]
    total = np.full(shape if n > 1 else (), const, dtype=np.float32)
    ok = np.ones(shape if n > 1 else (), dtype=bool)
    for a in range(n):
        for b in range(n):
            D = (grids[b].astype(np.int16) - grids[a]) % 26
            if a != b or hidden == "cipher": total += W[a, b][D].astype(np.float32)
            elif hidden == "plain": total += np.float32(W[a, a, 0])
            if a < b:
                forb = np.zeros(26, dtype=bool)
                for l1, v1 in comps[a].items():
                    for l2, v2 in comps[b].items(): forb[(v1 - v2) % 26] = True
                ok &= ~forb[D]
    total = np.where(ok, total, -np.inf)
    flat = total.ravel(); nvalid = int(ok.sum())
    k = min(topk, nvalid)
    if k == 0: return [], nvalid, n - 1
    idx = np.argpartition(-flat, k - 1)[:k]
    out = []
    for f in idx:
        offs = [0] + list(np.unravel_index(int(f), shape)) if n > 1 else [0]
        amap = {ch: (v + int(offs[kk])) % 26 for kk, d in enumerate(comps) for ch, v in d.items()}
        text, masks = decrypt(ct, L, hidden, std, sign, amap)
        out.append((loglik(masks), text))
    out.sort(reverse=True)
    return out, nvalid, n - 1

PT0 = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
def plant(L, hidden, std, sign, rnd):
    S = ALPH[std]; M = list(range(26)); rnd.shuffle(M); key = [rnd.randrange(26) for _ in range(L)]
    if hidden == "plain": return "".join(S[(sign * M[AZ.index(p)] + key[i % L]) % 26] for i, p in enumerate(PT0))
    inv = [0] * 26
    for a, b in enumerate(M): inv[b] = a
    return "".join(AZ[inv[(sign * S.index(p) + key[i % L]) % 26]] for i, p in enumerate(PT0))

if __name__ == "__main__":
    maxfree = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    periods = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else list(range(13, 27))
    rnd = random.Random(5); S0 = set(POS); free = [i for i in range(97) if i not in S0]
    for hidden, std in itertools.product(("plain", "cipher"), ("AZ", "KA")):
        for L in periods:
            r = search(CT, L, hidden, std, 1, maxfree)
            tag = f"{'Q1 (скрыт алфавит текста)' if hidden == 'plain' else 'Q2 (скрыт алфавит шифра)'}, таблица {std}, период {L}"
            if r is None: continue
            if r[0] == "many": print(f"{tag}: свободных сдвигов {r[1]} - слишком много для перебора", flush=True); continue
            res, nvalid, nfree = r
            if not res: print(f"{tag}: нет инъективных вариантов", flush=True); continue
            null = []
            for _ in range(12):
                s = list(CT); vals = [s[i] for i in free]; rnd.shuffle(vals)
                for i, v in zip(free, vals): s[i] = v
                rr = search("".join(s), L, hidden, std, 1, maxfree)
                null.append(rr[0][0][0])
            ctl = []
            for _ in range(3):
                c = plant(L, hidden, std, 1, rnd); rr = search(c, L, hidden, std, 1, maxfree)
                if rr is None or rr[0] == "many" or not rr[0]: ctl.append(None); continue
                t = rr[0][0][1]; same = sum(1 for x, y in zip(t, PT0) if x == y); known = sum(1 for x in t if x not in "*.")
                ctl.append((round(rr[0][0][0], 1), f"{same}/{known}"))
            print(f"{tag}: свободных сдвигов {nfree}, вариантов {nvalid}; лучший {res[0][0]:.1f}; перемешанные: {min(null):.1f}…{max(null):.1f}; контроль (оценка, верных/открытых букв): {ctl}\n      {res[0][1]}", flush=True)
