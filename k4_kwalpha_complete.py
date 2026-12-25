# -*- coding: utf-8 -*-
"""Достройка лучших вариантов «алфавит текста по ключевому слову + произвольный алфавит шифра», период 13 (роль А), до ПОЛНОГО текста:
подсказки задают 11 букв алфавита шифра и 11 букв ключа; остальные 15 букв (G и M связаны) подбираются отжигом по четырёхбуквенной модели.
  python k4_kwalpha_complete.py [control]"""
import sys, json, random, math
import numpy as np
from k4_polyphonic import CT, AZ, PT
import k4_kwalpha_q4 as K
Q = K.Q; L = 13
def complete(ct, pt, known, rnd, steps=12000, restarts=2):
    """known: алфавит текста (строка). Возвращает (лучшая оценка log10, текст)."""
    X = [known.index(ch) for ch in AZ]; n = len(ct); c_idx = [AZ.index(ch) for ch in ct]
    # относительные значения: берём y(Q) = 0 как калибровку; обходим связи подсказок
    y = {}; k = {}
    first = sorted(pt)[:13]
    y[AZ.index(ct[first[5]])] = 0
    changed = True
    while changed:
        changed = False
        for i in sorted(pt):
            c, p, s = AZ.index(ct[i]), AZ.index(pt[i]), i % L
            if c in y and s not in k: k[s] = (y[c] - X[p]) % 26; changed = True
            elif s in k and c not in y: y[c] = (k[s] + X[p]) % 26; changed = True
            elif s in k and c in y and (y[c] - k[s] - X[p]) % 26: return None
    if len(set(y.values())) < len(y): return None
    # свободные: буквы шифра вне y; ключи слотов вне k привязаны к подсказкам: k[s] = y(c) - x(p)
    tie = {}                                   # слот -> (буква шифра, x(p)) для слотов, ключ которых зависит от свободной буквы
    for i in sorted(pt):
        s = i % L
        if s not in k: tie[s] = (AZ.index(ct[i]), X[AZ.index(pt[i])])
    free = [c for c in range(26) if c not in y]; vals = [v for v in range(26) if v not in set(y.values())]
    # связанные пары свободных букв (в одном слоте): y(a) - y(b) фиксировано
    links = []
    for i in sorted(pt):
        for j in sorted(pt):
            if i < j and i % L == j % L:
                a, b = AZ.index(ct[i]), AZ.index(ct[j])
                if a in free and b in free and a != b: links.append((a, b, (X[AZ.index(pt[i])] - X[AZ.index(pt[j])]) % 26))
    Xinv = [AZ.index(known[v]) for v in range(26)]
    def decode(assign):
        yy = dict(y); yy.update(assign); kk = dict(k)
        for s_, (c, xp) in tie.items(): kk[s_] = (yy[c] - xp) % 26
        return [Xinv[(yy[c_idx[i]] - kk[i % L]) % 26] for i in range(n)]
    def score(t):
        return float(sum(Q[t[i], t[i + 1], t[i + 2], t[i + 3]] for i in range(n - 3)))
    # группы связанных свободных букв: (буква, сдвиг относительно первой)
    grp = {c: [(c, 0)] for c in free}; head = {c: c for c in free}
    for a_, b_, d in links:                      # y(a) - y(b) = d
        ha, hb = head[a_], head[b_]
        if ha == hb: continue
        oa = dict(grp[ha])[a_]; ob = dict(grp[hb])[b_]
        for c, o in grp[hb]: grp[ha].append((c, (o - ob + oa - d) % 26)); head[c] = ha
        del grp[hb]
    groups = [g for g in grp.values() if len(g) > 1]; singles = [g[0][0] for g in grp.values() if len(g) == 1]
    def initial():
        for _ in range(500):
            left = set(vals); assign = {}; ok = True
            for g in groups:
                opts = [v for v in left if all((v + o) % 26 in left for _, o in g) and len({(v + o) % 26 for _, o in g}) == len(g)]
                if not opts: ok = False; break
                v = rnd.choice(opts)
                for c, o in g: assign[c] = (v + o) % 26; left.discard((v + o) % 26)
            if not ok: continue
            rest = list(left); rnd.shuffle(rest)
            for c, v in zip(singles, rest): assign[c] = v
            return assign
        return None
    def move(assign):
        """возвращает новое назначение или None"""
        new = dict(assign)
        if groups and rnd.random() < 0.2:
            g = rnd.choice(groups); members = {c for c, _ in g}; v = rnd.choice(vals)
            target = {c: (v + o) % 26 for c, o in g}
            if len(set(target.values())) < len(g) or any(t not in vals for t in target.values()): return None
            holders = {assign[c]: c for c in assign}
            freed = [assign[c] for c in members if assign[c] not in target.values()]
            taken = [holders[t] for t in target.values() if holders[t] not in members]
            if any(h not in singles for h in taken) or len(taken) != len(freed): return None
            for c in members: new[c] = target[c]
            for h, fv in zip(taken, freed): new[h] = fv
            return new
        if len(singles) < 2: return None
        a_, b_ = rnd.sample(singles, 2); new[a_], new[b_] = new[b_], new[a_]
        return new
    best = (-1e9, None)
    for _ in range(restarts):
        assign = initial()
        if assign is None: return None
        cur = score(decode(assign)); T = 2.0
        for step in range(steps):
            new = move(assign)
            if new is None: continue
            sc = score(decode(new))
            if sc >= cur or rnd.random() < math.exp((sc - cur) / T): assign, cur = new, sc
            T = max(0.05, T * 0.9996)
            if cur > best[0]: best = (cur, "".join(AZ[v] for v in decode(assign)))
    return best

if __name__ == "__main__":
    W = json.load(open("words_text8.json", encoding="utf-8"))["words"]
    words = ["KRYPTOS", "PALIMPSEST", "ABSCISSA", "BERLIN", "CLOCK", "SHADOW", "LUCID", "MEMORY", "SANBORN", "SCHEIDT", "LANGLEY", "WEBSTER"] + [w.upper() for w in W if w.isalpha() and 3 <= len(w) <= 20]
    al, names, V, idx = K.alphabets(words); rnd = random.Random(11)
    if len(sys.argv) > 1 and sys.argv[1] == "control":
        passages = json.load(open("q4p8_passages.json"))
        for t in range(4):
            for _ in range(200):               # подбираем контроль со структурой как у K4: не меньше 18 расшифровываемых позиций
                j = rnd.randrange(len(al)); known = al[j]; other = list(AZ); rnd.shuffle(other); key = [rnd.randrange(26) for _ in range(L)]
                p = list(passages[t + 2])
                for i in PT: p[i] = PT[i]
                p = "".join(p); c = "".join(other[(known.index(ch) + key[i % L]) % 26] for i, ch in enumerate(p))
                sc, dec, cnt, nok = K.evaluate(L, "A", 1, V, idx, c, PT)
                if 18 <= cnt <= 24: break
            order = np.argsort(-sc); rank = int(np.where(order == j)[0][0]) + 1
            r = complete(c, PT, known, rnd, steps=8000, restarts=2); m = sum(a == b for a, b in zip(r[1], p)) if r else 0
            fs = [complete(c, PT, al[o], rnd, steps=8000, restarts=2) for o in order[:6] if o != j]; fbest = max((f[0] for f in fs if f), default=None)
            print(f"контроль {t}: слово {names[j]}, позиций {cnt}, место истины на отсеве {rank} из {nok} (оценка {sc[j]:.1f}); достройка истины: {r[0] if r else None}, верно {m}/97; лучшая достройка чужих из первых 5: {fbest}", flush=True)
        sys.exit()
    sc, dec, cnt, nok = K.evaluate(L, "A", 1, V, idx, CT, PT); order = np.argsort(-sc)[:600]
    res = []
    for n_, o in enumerate(order):
        r = complete(CT, PT, al[o], rnd, steps=8000, restarts=2)
        if r: res.append((r[0], names[o], float(sc[o]), r[1]))
        if n_ % 60 == 0: print(n_, flush=True)
    res.sort(reverse=True)
    for r in res[:5]: print(f"{r[0]:.1f}  {r[1]}  (отсев {r[2]:.1f})  {r[3]}")
