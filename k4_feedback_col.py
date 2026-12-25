# -*- coding: utf-8 -*-
"""Ключ_i = K[i mod L] + f(x_{i-d}), f - ЛЮБАЯ функция буквы (шифра или текста) на расстоянии d,
K - любой периодический ключ. 12 стандартных таблиц. Точная проверка по подсказкам."""
import itertools, random
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPH = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
POS = [s + j for s, w in CRIBS for j in range(len(w))]
PT = {s + j: ch for s, w in CRIBS for j, ch in enumerate(w)}

def bip(edges):
    adj = {}
    for a, b, r in edges:
        adj.setdefault(a, []).append((b, r)); adj.setdefault(b, []).append((a, r))
    val = {}; comps = 0
    for s in adj:
        if s in val: continue
        comps += 1; val[s] = 0; st = [s]
        while st:
            x = st.pop()
            for y, r in adj[x]:
                w = (r - val[x]) % 26
                if y in val:
                    if val[y] != w: return False, 0
                else: val[y] = w; st.append(y)
    return True, len(edges) - (len(adj) - comps)

def run(ct, minextra=4, verbose=False):
    hits = []; tested = 0
    for typ, pa, ca in itertools.product(("vig", "beau"), ("AZ", "KA"), ("AZ", "KA")):
        P, C = ALPH[pa], ALPH[ca]
        ks = {i: ((C.index(ct[i]) - P.index(PT[i])) % 26 if typ == "vig" else (C.index(ct[i]) + P.index(PT[i])) % 26) for i in POS}
        for d in list(range(1, 61)) + list(range(-60, 0)):
            for L in range(1, 15):
                for src in ("шифр", "текст"):
                    if src == "шифр":
                        e = [(("K", i % L), ("f", ct[i - d]), ks[i]) for i in POS if 0 <= i - d < 97]
                    else:
                        e = [(("K", i % L), ("f", PT[i - d]), ks[i]) for i in POS if (i - d) in PT]
                    if len(e) < 8: continue
                    tested += 1
                    ok, extra = bip(e)
                    if ok and extra >= minextra:
                        hits.append((typ, pa, ca, src, d, L, extra, len(e)))
    return hits, tested

if __name__ == "__main__":
    hits, tested = run(CT)
    print("проверено:", tested, "| совместимых (>= 4 избыточных проверок):", len(hits))
    for h in sorted(hits, key=lambda x: -x[6])[:20]: print("  ", h)
    # сколько проверок у расстояния 21 и ширины 7
    for L in (1, 3, 7, 21):
        e = [(("K", i % L), ("f", CT[i - 21]), 0) for i in POS]
        print(f"расстояние 21, период {L}: избыточных проверок", bip(e)[1])
    rnd = random.Random(6); tot = []
    for _ in range(5):
        s = list(CT); rnd.shuffle(s); tot.append(len(run("".join(s))[0]))
    print("у перемешанных шифртекстов:", tot)
