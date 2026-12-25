# -*- coding: utf-8 -*-
"""Изгиб/тень: буква ключа = буква панели (шифр или таблица), на которую накладывается буква K4 при проекции с плавно меняющимся
смещением. Тогда 13 букв ключа под EASTNORTHEAST должны читаться в ОДНОЙ строке панели слева направо (или справа налево)
с шагами 0..3 столбца. Стандартные таблицы (24 варианта). Случайно такое совпадение практически невозможно (~1e-9)."""
import itertools, random
from kryptos_text import LEFT, TABLEAU
from k4_polyphonic import CT, AZ, KA, PT
def keys():
    for Ap, Ac, Ak in itertools.product((("AZ", AZ), ("KA", KA)), repeat=3):
        for mode in "VBX":
            k = {}
            for i in sorted(PT):
                p, c = Ap[1].index(PT[i]), Ac[1].index(CT[i])
                v = (c - p) if mode == "V" else (c + p) if mode == "B" else (p - c)
                k[i] = Ak[1][v % 26]
            yield (Ap[0], Ac[0], Ak[0], mode), k
def longest(row, seq, maxstep=3):
    """наибольшее число первых букв seq, читаемых в row с шагами 0..maxstep"""
    best = 0; cur = {c for c, ch in enumerate(row) if ch == seq[0]}
    n = 1 if cur else 0
    while cur and n < len(seq):
        nxt = {c + s for c in cur for s in range(maxstep + 1) if c + s < len(row) and row[c + s] == seq[n]}
        if not nxt: break
        cur = nxt; n += 1
    return n
def scan(panels, kd):
    best = (0, None)
    seq1 = "".join(kd[i] for i in range(21, 34)); seq2 = "".join(kd[i] for i in range(66, 74))
    for pname, rows in panels:
        for r, row in enumerate(rows):
            for rev in (False, True):
                rr = row[::-1] if rev else row
                for nm, seq in (("EASTNORTHEAST", seq1), ("LINCLOCK", seq2)):
                    for start in range(len(seq) - 4):                 # и любые куски длиной от 5
                        n = longest(rr, seq[start:])
                        if n > best[0]: best = (n, (pname, r, rev, nm, start))
    return best
panels = [("панель", LEFT), ("панель без ?", [r.replace("?", "") for r in LEFT]), ("таблица", TABLEAU)]
res = []
for tag, kd in keys(): res.append((scan(panels, kd), tag))
res.sort(key=lambda t: -t[0][0])
print("самый длинный кусок ключа, читаемый в одной строке панели с шагами 0..3 (нужно 13 для первой подсказки):")
for r in res[:4]: print("  ", r[0][0], "букв |", r[1], r[0][1])
# сравнение: тот же поиск для случайных «ключей»
rnd = random.Random(5); mx = []
for _ in range(60):
    kd = {i: AZ[rnd.randrange(26)] for i in sorted(PT)}; mx.append(scan(panels, kd)[0])
print("у случайных ключей (60 штук) самый длинный кусок:", sorted(mx)[-5:], "в среднем", sum(mx) / len(mx))
