# -*- coding: utf-8 -*-
"""Ключ = K[i mod L] + D[i mod 2] (нечётный период L плюс чередование через букву),
оба алфавита произвольные (как Quagmire IV). Точная проверка на подсказках.
Для сравнения: доля перемешанных шифртекстов, для которых решение существует
(если она близка к 1, проверка ничего не решает)."""
import random, sys, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from k4_rowcol_q4 import feasible
from k4_polyphonic import CT, POS, PT

def kv(L, phase=0):
    return lambda i: [("K", (i + phase) % L), ("D", i % 2)]

rnd = random.Random(7)
free_pos = [i for i in range(97) if i not in PT]
shuf = []
for _ in range(20):
    perm = free_pos[:]; rnd.shuffle(perm)
    s = list(CT)
    # перемешиваем и буквы на подсказках: берём случайную перестановку всего текста
    s = list(CT); rnd.shuffle(s)
    shuf.append("".join(s))

lo, hi = int(sys.argv[1]), int(sys.argv[2])
for L in range(lo, hi + 1, 2):
    res, free = feasible(kv(L))
    ok = res != "нет" and not res.startswith("нет")
    line = "L=%2d: %-28s свободных %2d" % (L, res[:28], free)
    if ok:
        n = sum(1 for s in shuf if not feasible(kv(L), ct=s, tries=40)[0].startswith("нет"))
        line += " | перемешанные: решение есть у %d из %d" % (n, len(shuf))
    print(line, flush=True)
