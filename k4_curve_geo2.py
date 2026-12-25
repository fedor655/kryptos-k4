# -*- coding: utf-8 -*-
"""Изгиб скульптуры, часть 2: то же, но буква ключа комбинируется с текстом по НЕИЗВЕСТНОЙ таблице (две произвольные скрытые замены).
Номер ключа = F(столбец) + сдвиг строки; F - плавная монотонная функция столбца: F(c) = floor(rho*c + gamma*c^2 + phi)
(rho - сколько букв таблицы приходится на одну букву шифра, gamma - неравномерность из-за изгиба). Сдвиги строк свободны.
Только точный отсев (два равенства + взаимная однозначность); считает, сколько профилей вообще возможны."""
import math
from k4_q4prog_feas import feasible
def rc(i): j = i + 27; return 24 + j // 31, j % 31
C1 = list(range(21, 34)); C2a = [63, 64, 65]; C2b = list(range(66, 74))
profiles = {}
r = -3.0
while r <= 3.0001:
    g = -0.03
    while g <= 0.0301:
        # монотонность на 0..30: производная rho + 2*gamma*c не меняет знак
        d0, d1 = r, r + 60 * g
        if d0 * d1 >= 0 and (abs(d0) + abs(d1)) > 0:
            for k in range(20):
                phi = k / 20
                F = [math.floor(r * c + g * c * c + phi) for c in range(31)]
                key = tuple(F[c] - F[17] for c in list(range(17, 31)) + list(range(0, 8)))
                profiles.setdefault(key, (round(r, 2), round(g, 3), phi))
        g += 0.002
    r += 0.01
print("разных целочисленных профилей F на столбцах подсказок:", len(profiles))
ok_eq = 0; feas = []
for key, par in profiles.items():
    F = dict(zip(list(range(17, 31)) + list(range(0, 8)), key))
    if (F[24] - F[19] - F[29] + F[28]) % 26: continue          # K29 - K24 = K34 - K33 (позиции с 1) внутри одной строки
    ok_eq += 1
    g1 = (F[23] - F[30]) % 26                                     # R->P на позициях 28 и 66
    for g2 in range(26):
        nums = [0] * 97
        for i in C1: nums[i] = F[rc(i)[1]] % 26
        for i in C2a: nums[i] = (F[rc(i)[1]] + g1) % 26
        for i in C2b: nums[i] = (F[rc(i)[1]] + g2) % 26
        if feasible(1, nums) == "да": feas.append((par, g1, g2, key))
print("прошли равенство внутри строки:", ok_eq, "| возможны при каком-то сдвиге нижней строки:", len({f[3] for f in feas}), "профилей,", len(feas), "вариантов")
import json; json.dump([{"par": f[0], "g1": f[1], "g2": f[2], "F": list(f[3])} for f in feas], open("k4_curve_geo2_hits.json", "w"))
rates = sorted({abs(f[0][0]) for f in feas})
print("значения rho (букв таблицы на букву шифра) у возможных профилей:", rates[:12], "..." if len(rates) > 12 else "")
for f in feas[:6]: print("  ", f[0], "g1 =", f[1], "g2 =", f[2], "F:", f[3])
