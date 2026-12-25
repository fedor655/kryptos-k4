# -*- coding: utf-8 -*-
"""Сколько одинаковых пар среди 24 значений ключа на подсказках (то есть «индекс совпадений ключа») в каждой таблице,
и как часто столько же бывает у перемешанных шифртекстов. Плюс: то же отдельно по подсказкам и число разных значений."""
import itertools, random
from collections import Counter
from k4_polyphonic import CT, ALPH, POS, PT

def keys(ct, typ, pa, ca):
    P, C = ALPH[pa], ALPH[ca]
    if typ == "vig": return [(C.index(ct[i]) - P.index(PT[i])) % 26 for i in POS]
    return [(C.index(ct[i]) + P.index(PT[i])) % 26 for i in POS]

def pairs(ks): return sum(v * (v - 1) // 2 for v in Counter(ks).values())

if __name__ == "__main__":
    rnd = random.Random(11); shuf = []
    for _ in range(20000):
        s = list(CT); rnd.shuffle(s); shuf.append("".join(s))
    best = []
    for typ, pa, ca in itertools.product(("vig", "beau"), ("AZ", "KA"), ("AZ", "KA")):
        ks = keys(CT, typ, pa, ca); obs = pairs(ks)
        sim = [pairs(keys(s, typ, pa, ca)) for s in shuf]
        p = sum(x >= obs for x in sim) / len(sim)
        best.append(p)
        print(f"{typ:4s} {pa}>{ca}: одинаковых пар {obs:2d}, разных значений {len(set(ks)):2d} | P(>= у перемешанных) = {p:.4f} | среднее у перемешанных {sum(sim) / len(sim):.1f}")
    # поправка на 8 таблиц: как часто лучший из 8 P не хуже наблюдаемого
    tabs = list(itertools.product(("vig", "beau"), ("AZ", "KA"), ("AZ", "KA")))
    sims = {t: [pairs(keys(s, *t)) for s in shuf[:4000]] for t in tabs}
    obsmax = max(pairs(keys(CT, *t)) for t in tabs)
    glob = sum(1 for n in range(4000) if max(sims[t][n] for t in tabs) >= obsmax) / 4000
    print("максимум по 8 таблицам у K4:", obsmax, "| доля перемешанных, где максимум по 8 таблицам не меньше:", glob)
