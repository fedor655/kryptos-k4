# -*- coding: utf-8 -*-
"""Насколько необычна «близость» букв: значения ключа по модулю m лежат в узком окне.
Статистика: максимум по окнам ширины w числа позиций, где k mod m попадает в окно. Сравнение с перемешанными шифртекстами."""
import random, itertools
from k4_polyphonic import CT, ALPH, POS, PT

def keys(ct, typ, pa, ca):
    P, C = ALPH[pa], ALPH[ca]
    if typ == "vig": return [(C.index(ct[i]) - P.index(PT[i])) % 26 for i in POS]
    if typ == "beau": return [(C.index(ct[i]) + P.index(PT[i])) % 26 for i in POS]

def stat(ks, m, w):
    best = 0
    for a in range(m):
        win = {(a + j) % m for j in range(w)}
        best = max(best, sum(1 for k in ks if k % m in win))
    return best

if __name__ == "__main__":
    rnd = random.Random(5)
    shuf = []
    for _ in range(4000):
        s = list(CT); rnd.shuffle(s); shuf.append("".join(s))
    print("таблица          m  окно: K4 | доля перемешанных с таким же или большим значением")
    for typ, pa, ca in itertools.product(("vig", "beau"), ("AZ", "KA"), ("AZ", "KA")):
        for m, w in ((26, 5), (26, 7), (13, 5), (13, 7), (13, 3)):
            obs = stat(keys(CT, typ, pa, ca), m, w)
            ge = sum(1 for s in shuf if stat(keys(s, typ, pa, ca), m, w) >= obs) / len(shuf)
            flag = "  <--" if ge < 0.01 else ""
            print(f"{typ:4s} {pa}>{ca}   m={m:2d} w={w}: {obs:2d} | {ge:.4f}{flag}")
    # по отдельным подсказкам, vig AZ>AZ, m=13, окно 7 (−3..+3)
    ks = keys(CT, "vig", "AZ", "AZ")
    print("vig AZ>AZ, k mod 13 со знаком:", [((k + 6) % 13) - 6 for k in ks])
    print("бит половины (k в 7..19):", "".join("1" if 7 <= k <= 19 else "0" for k in ks))
