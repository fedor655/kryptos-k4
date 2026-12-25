# -*- coding: utf-8 -*-
"""«Маска» (одна скрытая замена букв) + обычная таблица (AZ или KRYPTOS) с периодическим ключом, периоды БЕЗ проверок по подсказкам.
Подсказки не опровергают такие периоды, но почти полностью задают скрытый алфавит: остаётся несколько свободных сдвигов
между связными группами букв. Перебираем их все, частично расшифровываем K4 и оцениваем текст триграммной моделью
(неизвестные буквы суммируются по допустимым вариантам - алгоритм «вперёд»).
Q1: скрыт алфавит открытого текста:  STD(c) = s*x(p) + k.   Q2: скрыт алфавит шифра:  y(c) = s*STD(p) + k."""
import itertools, math, random, sys
import numpy as np
from k4_polyphonic import CT, ALPH, POS, PT

AZ = ALPH["AZ"]
Q = np.load("quad_text8.npy").astype(np.float64)
P4 = np.exp(Q); 
if not 0.5 < P4.sum() < 1.5: P4 = np.power(10.0, Q)
P4 = (P4 / P4.sum()).reshape(26, 26, 26, 26)
P3 = P4.sum(axis=3) + 1e-9; P2 = P3.sum(axis=2)
COND = P3 / P2[:, :, None]                      # P(c | a, b)
START = P2 / P2.sum()

def loglik(masks):
    """masks: список из 97 булевых векторов длины 26 (допустимые буквы). Возвращает ln P по триграммной модели."""
    a = START * np.outer(masks[0], masks[1]); ll = 0.0
    s = a.sum(); ll += math.log(s); a /= s
    for m in masks[2:]:
        a = np.einsum("ab,abc->bc", a, COND) * m[None, :]
        s = a.sum()
        if s <= 0: return -1e9
        ll += math.log(s); a /= s
    return ll

def components(edges, nodes):
    adj = {n: [] for n in nodes}
    for a, b, w in edges: adj[a].append((b, -w)); adj[b].append((a, w))     # val[a] - val[b] = w
    val = {}; comps = []
    for n in nodes:
        if n in val: continue
        val[n] = 0; comp = [n]; st = [n]
        while st:
            x = st.pop()
            for y, w in adj[x]:                      # val[y] = val[x] + w
                want = (val[x] + w) % 26
                if y in val:
                    if val[y] != want: return None
                else: val[y] = want; comp.append(y); st.append(y)
        d = {c: val[c] for c in comp}
        if len(set(d.values())) < len(d): return None
        comps.append(d)
    return comps

def candidates(ct, L, hidden, std, sign, maxfree=3):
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
    if comps is None: return None, 0, 0
    comps.sort(key=len, reverse=True)
    checks = len(edges) - (len(nodes) - len(comps))
    if len(comps) - 1 > maxfree: return [], len(comps), checks
    out = []
    def rec(k, cur, used):
        if k == len(comps): out.append(dict(cur)); return
        for off in (range(26) if k else [0]):
            vals = {c: (v + off) % 26 for c, v in comps[k].items()}
            if used & set(vals.values()): continue
            cur.update(vals); rec(k + 1, cur, used | set(vals.values()))
            for c in vals: del cur[c]
    rec(0, {}, set())
    return out, len(comps), checks

def decrypt(ct, L, hidden, std, sign, amap):
    S = ALPH[std]; key = {}
    for i in POS:
        if hidden == "plain": key[i % L] = (S.index(ct[i]) - sign * amap[PT[i]]) % 26
        else: key[i % L] = (amap[ct[i]] - sign * S.index(PT[i])) % 26
    inv = {v: c for c, v in amap.items()}
    text = []; masks = []
    others = np.array([ch not in amap for ch in AZ]) if hidden == "plain" else None
    for i, ch in enumerate(ct):
        s = i % L; m = np.zeros(26, dtype=bool)
        if s not in key: m[:] = True; text.append("."); masks.append(m); continue
        if hidden == "plain":
            xv = (sign * (S.index(ch) - key[s])) % 26
            if xv in inv: m[AZ.index(inv[xv])] = True; text.append(inv[xv])
            else: m = others.copy(); text.append("*")
        else:
            if ch in amap:
                p = S[(sign * (amap[ch] - key[s])) % 26]; m[AZ.index(p)] = True; text.append(p)
            else:
                m[:] = True
                for c2, yv in amap.items(): m[AZ.index(S[(sign * (yv - key[s])) % 26])] = False
                text.append("*")
        masks.append(m)
    return "".join(text), masks

def scan(ct, periods=range(13, 27), verbose=True, maxfree=3):
    allres = []
    for hidden, std, sign in itertools.product(("plain", "cipher"), ("AZ", "KA"), (1, -1)):
        for L in periods:
            cands, ncomp, checks = candidates(ct, L, hidden, std, sign, maxfree)
            tag = f"{'Q1' if hidden == 'plain' else 'Q2'} {std} {'Виж' if sign == 1 else 'Боф'} L={L}"
            if cands is None: continue
            if not cands:
                if verbose: print(f"{tag}: совместимо, но свободных сдвигов {ncomp - 1} - пропущено"); 
                continue
            res = []
            for amap in cands:
                text, masks = decrypt(ct, L, hidden, std, sign, amap)
                res.append((loglik(masks), text))
            res.sort(reverse=True)
            sc = np.array([r[0] for r in res])
            z = (sc[0] - sc[1:].mean()) / (sc[1:].std() + 1e-9) if len(sc) > 3 else 0
            if verbose: print(f"{tag}: проверок {checks}, вариантов {len(res)}, лучший {sc[0]:.1f} (среднее {sc.mean():.1f}, z = {z:.1f})  {res[0][1]}", flush=True)
            allres.append((sc[0], tag, res[0][1], len(res), z))
    return sorted(allres, reverse=True)

if __name__ == "__main__":
    # контроль: маска + Виженер AZ, ключ длиной 13
    rnd = random.Random(31)
    pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    M = list(range(26)); rnd.shuffle(M); key = [rnd.randrange(26) for _ in range(13)]
    ctl = "".join(AZ[(M[AZ.index(p)] + key[i % 13]) % 26] for i, p in enumerate(pt))
    r = scan(ctl, periods=[13], verbose=False)
    print("контроль (истинный текст оценивается в %.1f):" % loglik([np.array([ch == a for a in AZ]) for ch in pt]))
    for x in r[:2]: print("   %.1f %s %s" % (x[0], x[1], x[2]))
    print("K4:")
    r = scan(CT, maxfree=int(sys.argv[1]) if len(sys.argv) > 1 else 3)
    print("лучшие по всем вариантам:")
    for x in r[:8]: print("   %.1f %s (вариантов %d, z = %.1f)\n      %s" % (x[0], x[1], x[3], x[4], x[2]))
