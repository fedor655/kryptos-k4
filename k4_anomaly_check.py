# -*- coding: utf-8 -*-
"""Честная значимость трёх «аномалий» K4 (с поправкой на выбор задним числом)."""
import random, string
AZ = string.ascii_uppercase
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
CRIB = {21 + i: c for i, c in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: c for i, c in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)
rnd = random.Random(2212)
N = 20000

# 1. удвоения в одном классе вычетов: лучший (модуль 2..20, вычет)
def best_double_class(ct):
    d = [i for i in range(len(ct) - 1) if ct[i] == ct[i + 1]]
    best = 0
    for m in range(2, 21):
        for r in range(m):
            k = sum(1 for i in d if i % m == r)
            # нормируем на ожидание: считаем "избыток" как k при m>=5
            if m >= 5 and k > best:
                best = k
    return best, len(d)
obs, nd = best_double_class(CT)
cnt = 0
for _ in range(N):
    s = list(CT); rnd.shuffle(s)
    b, _n = best_double_class(s)
    cnt += b >= obs
print(f"1. удвоений {nd}, в лучшем классе (модуль 5..20) {obs}; у перемешанных K4 не хуже: {cnt/N:.4f}")

# 2. совпадения в потоке ключа по 12 таблицам: максимум по таблицам
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
def pairs(v):
    return sum(v.count(x) * (v.count(x) - 1) // 2 for x in set(v))
def max_ic(ctl, ptl):
    best = 0
    for PA in (AZ, KA):
        for CA in (AZ, KA):
            c = [CA.index(x) for x in ctl]; p = [PA.index(x) for x in ptl]
            for f in (lambda a, b: (a - b) % 26, lambda a, b: (a + b) % 26):
                best = max(best, pairs([f(a, b) for a, b in zip(c, p)]))
    return best
ptl = [CRIB[i] for i in POS]; ctl = [CT[i] for i in POS]
obs2 = max_ic(ctl, ptl)
cnt = 0
for _ in range(N):
    rc = [rnd.choice(AZ) for _ in POS]
    cnt += max_ic(rc, ptl) >= obs2
print(f"2. макс. число совпадающих пар в ключе (8 представлений) {obs2}; у случайного шифртекста не хуже: {cnt/N:.4f}")

# 3. близость: лучшее окно |C-P|<=w (w=1..4), по любой из двух подсказок, AZ и KA
def best_close(ctl, ptl):
    best = 1.0
    import math
    for A in (AZ, KA):
        d = [(A.index(c) - A.index(p) + 13) % 26 - 13 for c, p in zip(ctl, ptl)]
        for seg in (d[:13], d[13:], d):
            for w in (1, 2, 3, 4):
                k = sum(1 for x in seg if abs(x) <= w); n = len(seg); q = (2 * w + 1) / 26
                pv = sum(math.comb(n, j) * q**j * (1 - q)**(n - j) for j in range(k, n + 1))
                best = min(best, pv)
    return best
obs3 = best_close(ctl, ptl)
cnt = 0
for _ in range(N):
    rc = [rnd.choice(AZ) for _ in POS]
    cnt += best_close(rc, ptl) <= obs3
print(f"3. близость C≈P: лучшее «сырое» p = {obs3:.2e}; у случайного шифртекста не хуже: {cnt/N:.4f}")
