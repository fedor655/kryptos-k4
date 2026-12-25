# -*- coding: utf-8 -*-
"""Роль Б (известен алфавит ШИФРА - по ключевому слову, алфавит текста произвольный), период 13: достройка лучших вариантов отсева
до полного текста отжигом по четырёхбуквенной модели. Подсказки связывают 13 букв текста в группы с жёсткими разностями.
  python k4_kwalpha_complete_b.py [control]"""
import sys, json, random, math
import numpy as np
from k4_polyphonic import CT, AZ, PT
import k4_kwalpha_q4 as K
Q = K.Q; L = 13
def complete_b(ct, pt, known, rnd, steps=8000, restarts=2):
    Y = [known.index(ch) for ch in AZ]; n = len(ct); c_idx = [AZ.index(ch) for ch in ct]
    cr = sorted(pt); slot_crib = {}
    for i in cr: slot_crib.setdefault(i % L, i)
    if len(slot_crib) < L: return None
    grp = {p: [(p, 0)] for p in range(26)}; head = {p: p for p in range(26)}
    for i in cr:
        for j in cr:
            if i < j and i % L == j % L:
                a, b = AZ.index(pt[i]), AZ.index(pt[j]); d = (Y[c_idx[i]] - Y[c_idx[j]]) % 26      # x(a) - x(b) = d
                ha, hb = head[a], head[b]
                oa = dict(grp[ha])[a]; ob = dict(grp[hb])[b]
                if ha == hb:
                    if (oa - ob - d) % 26: return None
                    continue
                for c, o in grp[hb]: grp[ha].append((c, (o - ob + oa - d) % 26)); head[c] = ha
                del grp[hb]
    for g in grp.values():
        if len({o for _, o in g}) < len(g): return None
    groups = [g for g in grp.values() if len(g) > 1]; singles = [g[0][0] for g in grp.values() if len(g) == 1]; vals = list(range(26))
    ks = [(s, c_idx[i], AZ.index(pt[i])) for s, i in slot_crib.items()]
    def decode(assign):
        inv = [0] * 26
        for p, v in assign.items(): inv[v] = p
        kk = [0] * L
        for s, c, p in ks: kk[s] = (Y[c] - assign[p]) % 26
        return [inv[(Y[c_idx[i]] - kk[i % L]) % 26] for i in range(n)]
    def score(t): return float(sum(Q[t[i], t[i + 1], t[i + 2], t[i + 3]] for i in range(n - 3)))
    def initial():
        for _ in range(500):
            left = set(vals); assign = {}; ok = True
            for g in groups:
                opts = [v for v in left if all((v + o) % 26 in left for _, o in g)]
                if not opts: ok = False; break
                v = rnd.choice(opts)
                for c, o in g: assign[c] = (v + o) % 26; left.discard((v + o) % 26)
            if not ok: continue
            rest = list(left); rnd.shuffle(rest)
            for c, v in zip(singles, rest): assign[c] = v
            return assign
        return None
    def move(assign):
        new = dict(assign)
        if groups and rnd.random() < 0.25:
            g = rnd.choice(groups); members = {c for c, _ in g}; v = rnd.randrange(26)
            target = {c: (v + o) % 26 for c, o in g}
            holders = {assign[c]: c for c in assign}; tv = set(target.values())
            freed = [assign[c] for c in members if assign[c] not in tv]
            taken = [holders[t] for t in tv if holders[t] not in members]
            if any(h not in singles for h in taken) or len(taken) != len(freed): return None
            for c in members: new[c] = target[c]
            for h, fv in zip(taken, freed): new[h] = fv
            return new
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
    al, names, V, idx = K.alphabets(words); rnd = random.Random(12)
    if len(sys.argv) > 1 and sys.argv[1] == "control":
        passages = json.load(open("q4p8_passages.json"))
        for t in range(4):
            j = rnd.randrange(len(al)); known = al[j]; other = list(AZ); rnd.shuffle(other); key = [rnd.randrange(26) for _ in range(L)]
            p = list(passages[t + 1])
            for i in PT: p[i] = PT[i]
            p = "".join(p); c = "".join(known[(other.index(ch) + key[i % L]) % 26] for i, ch in enumerate(p))
            sc, dec, cnt, nok = K.evaluate(L, "B", 1, V, idx, c, PT); order = np.argsort(-sc); rank = int(np.where(order == j)[0][0]) + 1
            r = complete_b(c, PT, known, rnd); m = sum(AZ[a] == b for a, b in zip([AZ.index(x) for x in r[1]], p)) if r else 0
            fs = [complete_b(c, PT, al[o], rnd) for o in order[:6] if al[o][:5] != known[:5]]; fbest = max((f[0] for f in fs if f), default=None)
            print(f"контроль {t}: слово {names[j]}, место истины на отсеве {rank} из {nok}; достройка истины: {r[0] if r else None}, верно {m}/97; лучшая достройка чужих: {fbest}", flush=True)
        sys.exit()
    sc, dec, cnt, nok = K.evaluate(L, "B", 1, V, idx, CT, PT); order = np.argsort(-sc)[:600]; res = []
    for n_, o in enumerate(order):
        r = complete_b(CT, PT, al[o], rnd)
        if r: res.append((r[0], names[o], float(sc[o]), r[1]))
        if n_ % 100 == 0: print(n_, flush=True)
    res.sort(reverse=True)
    for r in res[:5]: print(f"{r[0]:.1f}  {r[1]}  (отсев {r[2]:.1f})  {r[3]}")
