# -*- coding: utf-8 -*-
"""Два ключевых слова сразу: ключ = K[i mod L] + D[i mod M] (двойной Виженер),
оба алфавита ПРОИЗВОЛЬНЫЕ (как Quagmire IV). Точная проверка на подсказках.
Общий период lcm(L, M) может быть большим (7 и 8 -> 56), поэтому проверки
«период до 26» этот случай не покрывают.
  python -X utf8 k4_twokeys_q4.py [maxlen]"""
import random, sys, io, contextlib, math
with contextlib.redirect_stdout(io.StringIO()):
    from k4_rowcol_q4 import feasible
from k4_polyphonic import CT

def kv(L, M):
    return lambda i: [("K", i % L), ("D", i % M)]

mx = int(sys.argv[1]) if len(sys.argv) > 1 else 13
rnd = random.Random(11)
shuf = []
for _ in range(12):
    s = list(CT); rnd.shuffle(s); shuf.append("".join(s))
yes = []
for L in range(2, mx + 1):
    for M in range(L + 1, mx + 1):
        if M % L == 0:
            continue                      # тогда это просто период M
        res, free = feasible(kv(L, M), tries=60)
        ok = not res.startswith("нет")
        line = "L=%2d M=%2d общий период %3d: %-26s" % (L, M, L * M // math.gcd(L, M), res[:26])
        if ok:
            n = sum(1 for s in shuf if not feasible(kv(L, M), ct=s, tries=25)[0].startswith("нет"))
            line += " | перемешанные: %d из %d" % (n, len(shuf))
            yes.append((L, M, res, n))
        print(line, flush=True)
print("\nНе исключены:", [(a, b, r, n) for a, b, r, n in yes])
