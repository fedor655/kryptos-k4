# -*- coding: utf-8 -*-
"""Реальна ли структура с шагом 7 в K4? Три независимые проверки против перемешиваний."""
import random
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
rnd = random.Random(7)
N = 40000

def dbl_best(ct):          # лучший модуль и число удвоений в одном классе вычетов
    d = [i for i in range(len(ct) - 1) if ct[i] == ct[i + 1]]
    best = (0, 0)
    for m in range(5, 21):
        for r in range(m):
            k = sum(1 for i in d if i % m == r)
            if k > best[0]:
                best = (k, m)
    return best

def lag(ct, L):
    return sum(1 for i in range(len(ct) - L) if ct[i] == ct[i + L])

k0, m0 = dbl_best(CT)
print("удвоения: лучший модуль", m0, "в одном классе", k0, "| совпадений на расстоянии 7:", lag(CT, 7),
      "| на расстояниях 6 и 8 (диагонали):", lag(CT, 6), lag(CT, 8))
a = b = c = 0
for _ in range(N):
    s = list(CT); rnd.shuffle(s)
    k, m = dbl_best(s)
    if k >= k0:
        a += 1
        if lag(s, m) >= lag(CT, 7):     # вторая проверка на ТОМ ЖЕ модуле, что выбрала первая
            b += 1
    if lag(s, 7) >= lag(CT, 7):
        c += 1
print(f"P(удвоения не хуже) = {a/N:.4f};  P(совпадения на расстоянии 7 не хуже) = {c/N:.4f};"
      f"  P(оба сразу, на одном модуле) = {b/N:.5f}")
# все расстояния 1..20 для справки
print("совпадения по расстояниям 1..20:", [lag(CT, L) for L in range(1, 21)])
