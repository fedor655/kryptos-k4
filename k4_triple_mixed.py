# -*- coding: utf-8 -*-
"""Три ступени с известными словами KRYPTOS / PALIMPSEST / ABSCISSA, у каждой ступени своя таблица
(3 типа x алфавит текста AZ/KA x алфавит шифра AZ/KA x индекс ключа AZ/KA), любой порядок ступеней и любые смещения."""
import itertools, numpy as np
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPH = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
POS = np.array([s + j for s, w in CRIBS for j in range(len(w))])
P0 = np.array([AZ.index(ch) for s, w in CRIBS for ch in w])      # буквы как номера AZ
C0 = np.array([AZ.index(CT[i]) for i in POS])
IDX = {a: np.array([ALPH[a].index(ch) for ch in AZ]) for a in ALPH}       # буква(AZ-номер) -> индекс в алфавите
LET = {a: np.array([AZ.index(ch) for ch in ALPH[a]]) for a in ALPH}       # индекс -> буква(AZ-номер)

def stage(x, kv, typ, pa, ca):
    """x - буквы (AZ-номера), kv - значения ключа (числа), возвращает буквы"""
    xi = IDX[pa][x]
    if typ == "vig": y = (xi + kv) % 26
    elif typ == "beau": y = (kv - xi) % 26
    else: y = (xi - kv) % 26
    return LET[ca][y]

WORDS = ["KRYPTOS", "PALIMPSEST", "ABSCISSA"]
TABLES = list(itertools.product(("vig", "beau", "var"), ("AZ", "KA"), ("AZ", "KA"), ("AZ", "KA")))  # тип, PA, CA, индекс ключа
hits = 0; tested = 0
for order in itertools.permutations(range(3)):
    ws = [WORDS[k] for k in order]
    # все смещения сразу: массив (o1, o2, o3)
    O = np.array(list(itertools.product(*[range(len(w)) for w in ws])))
    for t1 in TABLES:
        k1 = np.array([ALPH[t1[3]].index(ch) for ch in ws[0]])
        kv1 = k1[(POS[None, :] + O[:, 0:1]) % len(ws[0])]
        x1 = stage(np.broadcast_to(P0, kv1.shape), kv1, t1[0], t1[1], t1[2])
        for t2 in TABLES:
            k2 = np.array([ALPH[t2[3]].index(ch) for ch in ws[1]])
            kv2 = k2[(POS[None, :] + O[:, 1:2]) % len(ws[1])]
            x2 = stage(x1, kv2, t2[0], t2[1], t2[2])
            for t3 in TABLES:
                k3 = np.array([ALPH[t3[3]].index(ch) for ch in ws[2]])
                kv3 = k3[(POS[None, :] + O[:, 2:3]) % len(ws[2])]
                x3 = stage(x2, kv3, t3[0], t3[1], t3[2])
                m = (x3 == C0[None, :]).sum(axis=1)
                tested += len(O)
                best = int(m.max())
                if best >= 9:
                    j = int(m.argmax()); print("  ", best, "из 24:", ws, t1, t2, t3, O[j].tolist())
                if best == 24: hits += 1
print("проверено систем:", tested, "| полных совпадений:", hits)
# ожидаемый максимум у случайного: 24 буквы, p = 1/26
from math import comb
p9 = sum(comb(24, k) * (1/26)**k * (25/26)**(24-k) for k in range(9, 25))
print("ожидаемое число систем с >= 9 совпадениями случайно: %.2f" % (tested * p9))
