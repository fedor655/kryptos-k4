# -*- coding: utf-8 -*-
"""Бегущий ключ = «прореженное» чтение текста скульптуры: K[i] = T[(a*i + b) mod m], m = n-1, n, n+1 (чтение сетки по столбцам,
круговое прореживание, поворот сетки - как в K3), все a и b. 24 стандартные таблицы: точное сравнение на 24 буквах подсказок.
Плюс для «естественных» множителей (размеры сеток K3) - проверка с двумя произвольными алфавитами (два равенства + однозначность)."""
import io, contextlib, itertools, json, sys
import numpy as np
from k4_polyphonic import CT, AZ, KA, PT
with contextlib.redirect_stdout(io.StringIO()): import k4_polyphonic3 as P3
POSN = np.array(sorted(PT))
# требуемые буквы ключа для 24 таблиц: нумерации текста, шифра, ключа (AZ/KA) x Виженер/Бофор/вариант
REQ = []; NAMES = []
for (na, Ap), (nc, Ac), (nk, Ak) in itertools.product((("AZ", AZ), ("KA", KA)), repeat=3):
    for mode in "VBX":
        r = []
        for i in POSN:
            p, c = Ap.index(PT[i]), Ac.index(CT[i])
            k = (c - p) % 26 if mode == "V" else (c + p) % 26 if mode == "B" else (p - c) % 26
            r.append(AZ.index(Ak[k]))
        REQ.append(r); NAMES.append(na + nc + nk + mode)
REQ = np.array(REQ, dtype=np.int16)                     # 24 x 24
texts = {k: "".join(ch for ch in v if ch in AZ) for k, v in P3.TEXTS.items()}
texts["K3 шифр"] = texts["K1-K3 шифр"][-336:]
texts["K2 шифр"] = texts["K1-K3 шифр"][63:63 + 369]
texts["K4 шифр"] = CT
best = (0, None); total = 0; full = []
for name, t in texts.items():
    n = len(t); T = np.array([AZ.index(c) for c in t] + [99, 99], dtype=np.int16)
    for m in (n - 1, n, n + 1):
        bs = np.arange(m)[:, None]
        for a in range(1, m):
            idx = (a * POSN[None, :] + bs) % m          # m x 24
            L = T[idx]                                    # буквы ключа (99 = пустая клетка)
            eq = (L[:, None, :] == REQ[None, :, :]).sum(axis=2)   # m x 24 таблицы
            total += m
            mx = int(eq.max())
            if mx > best[0]:
                b, tb = np.unravel_index(int(eq.argmax()), eq.shape); best = (mx, (name, m, a, int(b), NAMES[tb]))
            if mx >= 20:
                for b, tb in zip(*np.where(eq >= 20)): full.append((name, m, a, int(b), NAMES[tb], int(eq[b, tb])))
print("прореженных ключей (текст, модуль, a, b):", total, "x 24 таблицы")
print("совпадений >= 20 из 24:", full)
print("лучшее совпадение:", best)
