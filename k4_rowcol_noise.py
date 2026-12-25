# -*- coding: utf-8 -*-
"""Ключ = строка + столбец + МАЛАЯ поправка? Для ширины W ищем сдвиги строк, при которых остатки
в каждом столбце лежат в самой узкой дуге; сравниваем с перемешанными шифртекстами."""
import itertools, random, sys
import numpy as np
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPH = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
POS = [s + j for s, w in CRIBS for j in range(len(w))]
PT = {s + j: ch for s, w in CRIBS for j, ch in enumerate(w)}

def keystream(ct, typ, pa, ca):
    P, C = ALPH[pa], ALPH[ca]
    out = []
    for i in POS:
        p, c = P.index(PT[i]), C.index(ct[i])
        out.append((c - p) % 26 if typ == "vig" else (c + p) % 26)
    return out

def arc(vals):
    """наименьшая дуга на круге из 26, содержащая все значения (0 = все равны)"""
    v = sorted(set(vals))
    if len(v) == 1: return 0
    gaps = [(v[(j + 1) % len(v)] - v[j]) % 26 for j in range(len(v))]
    return 26 - max(gaps)

def best_fit(ks, W, off=0):
    rows = sorted(set((i + off) // W for i in POS))
    cols = {}
    for idx, i in enumerate(POS):
        cols.setdefault((i + off) % W, []).append(((i + off) // W, ks[idx]))
    cols = {c: v for c, v in cols.items() if len(v) >= 2}
    nobs = sum(len(v) for v in cols.values())
    best = (99, 99, None)
    for shifts in itertools.product(range(26), repeat=len(rows) - 1):
        sh = dict(zip(rows, (0,) + shifts))
        arcs = [arc([(k - sh[r]) % 26 for r, k in v]) for v in cols.values()]
        m = (max(arcs), sum(arcs))
        if m < best[:2]: best = (m[0], m[1], shifts)
    return best, nobs, len(rows)

if __name__ == "__main__":
    rnd = random.Random(3)
    for W, off in ((7, 0), (7, 1)):
        for typ, pa, ca in (("vig", "AZ", "AZ"), ("beau", "AZ", "AZ"), ("vig", "KA", "KA"), ("beau", "KA", "KA"),
                            ("vig", "AZ", "KA"), ("vig", "KA", "AZ"), ("beau", "AZ", "KA"), ("beau", "KA", "AZ")):
            b, nobs, nrows = best_fit(keystream(CT, typ, pa, ca), W, off)
            sims = []
            for _ in range(40):
                s = list(CT); rnd.shuffle(s)
                sims.append(best_fit(keystream("".join(s), typ, pa, ca), W, off)[0][:2])
            worse = sum(1 for x in sims if x <= b[:2])
            print(f"ширина {W}{' (с ?)' if off else ''} {typ} {pa}>{ca}: K4 наибольшая дуга {b[0]}, сумма дуг {b[1]}, сдвиги строк {b[2]}"
                  f" | у перемешанных не хуже: {worse}/40, медиана {sorted(sims)[20]}")
            sys.stdout.flush()
