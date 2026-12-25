# -*- coding: utf-8 -*-
"""Ключ = числа «таблицы прореживания»: k_i = ((a*i + b) mod n) mod 26, n = 97, 98, 337 (как в формуле перестановки K3),
12 стандартных таблиц (Виженер/Бофор/вариант x нумерации AZ/KA). Точная проверка на 24 буквах подсказок."""
import itertools
from k4_polyphonic import CT, AZ, KA, PT
POSN = sorted(PT); best = (0, None); full = 0; total = 0
reqs = []
for (na, Ap), (nc, Ac) in itertools.product((("AZ", AZ), ("KA", KA)), repeat=2):
    for mode in "VBX":
        r = []
        for i in POSN:
            p, c = Ap.index(PT[i]), Ac.index(CT[i]); r.append((c - p) % 26 if mode == "V" else (c + p) % 26 if mode == "B" else (p - c) % 26)
        reqs.append((na + nc + mode, r))
for n in (97, 98, 337):
    for a in range(1, n):
        for b in range(n):
            total += 1
            ks = [((a * i + b) % n) % 26 for i in POSN]
            for name, r in reqs:
                if ks[0] != r[0] or ks[1] != r[1]: continue
                m = sum(1 for x, y in zip(ks, r) if x == y)
                if m > best[0]: best = (m, (n, a, b, name))
                if m == 24: full += 1
print("проверено ключей:", total, "x 12 таблиц | полных совпадений:", full, "| лучшее (при совпадении первых двух):", best)
