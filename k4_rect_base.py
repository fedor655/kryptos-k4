# -*- coding: utf-8 -*-
"""«Матричный код» со сменой основания: буква = (строка, столбец) в прямоугольнике R x C (26 букв по строкам или столбцам),
ключ складывается ОТДЕЛЬНО со строкой (mod R) и со столбцом (mod C), у каждой части свой периодический ключ (период 1-40).
Прямоугольники 2x13, 13x2, 3x9, 9x3, 4x7, 7x4, 5x6, 6x5; порядки AZ, KA и обратные для текста и шифра."""
import itertools
from k4_polyphonic import CT, AZ, KA, PT
POSN = sorted(PT)
orders = {"AZ": AZ, "KA": KA, "ZA": AZ[::-1], "AK": KA[::-1]}
def rc(order, R, C, bycol, ch):
    i = order.index(ch)
    return (i % R, i // R) if bycol else (i // C, i % C)
def conflicts(vals, L):
    seen = {}; bad = checks = 0
    for i, v in zip(POSN, vals):
        r = i % L
        if r in seen:
            checks += 1; bad += seen[r] != v
        else: seen[r] = v
    return bad, checks
found = []; bestfrac = (9, None)
for R, C in ((2, 13), (13, 2), (3, 9), (9, 3), (4, 7), (7, 4), (5, 6), (6, 5)):
    for (pn, po), (cn, co) in itertools.product(orders.items(), repeat=2):
        for bycol in (False, True):
            P = [rc(po, R, C, bycol, PT[i]) for i in POSN]; Cc = [rc(co, R, C, bycol, CT[i]) for i in POSN]
            for sr, sc in itertools.product((1, -1), repeat=2):
                kr = [(b[0] - sr * a[0]) % R for a, b in zip(P, Cc)]; kc = [(b[1] - sc * a[1]) % C for a, b in zip(P, Cc)]
                for Lr in range(1, 41):
                    br, chr_ = conflicts(kr, Lr)
                    if br: continue
                    for Lc in range(1, 41):
                        bc, chc = conflicts(kc, Lc)
                        if bc == 0 and chr_ + chc >= 6: found.append((R, C, pn, cn, bycol, sr, sc, Lr, Lc, chr_, chc))
                # отдельно: лучшая доля противоречий у «столбцовой» части при >= 6 проверках
                for Lc in range(1, 41):
                    bc, chc = conflicts(kc, Lc)
                    if chc >= 6 and bc / chc < bestfrac[0]: bestfrac = (bc / chc, (R, C, pn, cn, bycol, sc, Lc, bc, chc))
print("сочетаний без противоречий при >= 6 проверках:", len(found))
for f in found[:20]: print("  ", f)
print("наименьшая доля противоречий у части «столбец» (>= 6 проверок):", bestfrac)
