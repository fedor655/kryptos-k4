# -*- coding: utf-8 -*-
"""Два чередующихся шифра: чётные позиции шифруются одним ключевым словом, нечётные - другим
(например, ABSCISSA и PALIMPSEST через букву). Общий период 2*lcm(L0, L1) (8 и 10 -> 80),
поэтому проверки «период до 60» этот случай не покрывают.
Часть 1: 12 стандартных таблиц (AZ/KRYPTOS, Виженер/Бофор/вариант), периоды потоков 1..26.
Часть 2: два ПРОИЗВОЛЬНЫХ алфавита, общих для обоих потоков (точная проверка), периоды 1..12.
  python -X utf8 k4_interleave.py [maxL для части 2]"""
import random, sys, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from k4_rowcol_q4 import feasible
from k4_polyphonic import CT, POS, PT   # позиции с нуля

AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
tables = []
for an, A in (("AZ", AZ), ("KA", KA)):
    for nn, N in (("AZ", AZ), ("KA", KA)):
        for kind, f in (("Виженер", lambda c, p: (c - p) % 26), ("Бофор", lambda c, p: (p - c) % 26),
                        ("сумма", lambda c, p: (c + p) % 26)):
            tables.append(("текст %s, шифр %s, %s" % (an, nn, kind), A, N, f))

print("Часть 1. Стандартные таблицы: для каждого потока - периоды 1..26 без противоречий (в скобках число проверок)")
res = {}
for name, A, N, f in tables:
    for s in (0, 1):
        ok = []
        for L in range(1, 27):
            seen = {}; bad = False; nchk = 0
            for i in sorted(POS):
                if i % 2 != s: continue
                k = f(N.index(CT[i]), A.index(PT[i])); r = (i // 2) % L
                if r in seen:
                    nchk += 1
                    if seen[r] != k: bad = True; break
                else: seen[r] = k
            if not bad: ok.append((L, nchk))
        res[(name, s)] = ok
    print("  %-28s поток 0: %s | поток 1: %s" % (name, res[(name, 0)], res[(name, 1)]))

mx = int(sys.argv[1]) if len(sys.argv) > 1 else 12
print("\nЧасть 2. Два произвольных алфавита, общих для потоков; периоды потоков L0 (чётные i с нуля), L1")
rnd = random.Random(5); shuf = []
for _ in range(10):
    s = list(CT); rnd.shuffle(s); shuf.append("".join(s))
def kv(L0, L1):
    return lambda i: [("E", (i // 2) % L0)] if i % 2 == 0 else [("O", (i // 2) % L1)]
no = []; yes = []
for L0 in range(1, mx + 1):
    for L1 in range(1, mx + 1):
        r, free = feasible(kv(L0, L1), tries=50)
        if r.startswith("нет"): no.append((L0, L1))
        else:
            n = sum(1 for s in shuf if not feasible(kv(L0, L1), ct=s, tries=20)[0].startswith("нет"))
            yes.append((L0, L1, r, n))
print("  исключены (L0, L1):", no)
print("  не исключены (L0, L1, ответ, сколько перемешанных из 10 тоже проходят):")
for y in yes: print("   ", y)
