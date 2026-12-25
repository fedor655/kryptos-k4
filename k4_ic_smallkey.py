# -*- coding: utf-8 -*-
"""Совместим ли низкий индекс совпадений K4 (0,0361) с моделью «замена + МАЛЫЙ ключ» (Gromark и т.п.)?
c = f(p) + d, d равномерно из R значений (или цепочка Gromark). 20 000 английских отрывков по 97 букв."""
import random, sys, numpy as np
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
def ic(v):
    n = np.bincount(v, minlength=26); N = n.sum()
    return float((n * (n - 1)).sum()) / (N * (N - 1))
k4 = np.array([ord(c) - 65 for c in CT]); IC4 = ic(k4)
path = sys.argv[1]
raw = open(path, "rb").read(6_000_000)
txt = np.frombuffer(bytes(b for b in raw if 97 <= b <= 122), dtype=np.uint8) - 97
print("букв в корпусе:", len(txt), "| IC K4 = %.4f" % IC4)
rng = np.random.default_rng(5); N = 20000
starts = rng.integers(0, len(txt) - 97, N)
def trial(R, mode):
    low = 0; vals = []
    for s in starts:
        p = txt[s:s + 97]
        f = rng.permutation(26)
        if mode == "uniform": d = rng.integers(0, R, 97)
        else:                                   # цепочка Gromark по основанию R, затравка длины 5..7
            L = int(rng.integers(5, 8)); d = list(rng.integers(0, R, L))
            while len(d) < 97: d.append((d[-L] + d[-L + 1]) % R)
            d = np.array(d[:97])
        v = ic((f[p] + d) % 26); vals.append(v); low += v <= IC4
    return low / N, float(np.mean(vals))
print("случайный текст (ключ на весь алфавит): P(IC <= K4) = %.4f, средний IC %.4f" % trial(26, "uniform"))
for R in (2, 3, 4, 5, 6, 8, 10, 12, 13):
    a = trial(R, "uniform"); b = trial(R, "chain")
    print(f"ключ из {R:2d} значений: равномерный P = {a[0]:.4f} (средний IC {a[1]:.4f}) | цепочка Gromark P = {b[0]:.4f} (средний IC {b[1]:.4f})")
