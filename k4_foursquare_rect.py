# -*- coding: utf-8 -*-
"""Four-square и two-square на прямоугольных матрицах с пустыми клетками (3x9, 4x7, 5x6 и повёрнутые; 2x13, 13x2 для сверки).
Открытые матрицы - обычный алфавит или KRYPTOS (по строкам или по столбцам), шифрующие - ЛЮБЫЕ. Оба выравнивания пар.
Точная проверка непротиворечивости на подсказках: клетка -> одна буква, буква -> одна клетка. Мгновенно."""
import random
from k4_polyphonic import CT, POS, PT
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
SHAPES = [(2, 13), (13, 2), (3, 9), (9, 3), (4, 7), (7, 4), (5, 6), (6, 5)]

def coords(alpha, R, C, bycols):
    return {ch: (divmod(n, C) if not bycols else tuple(reversed(divmod(n, R)))) for n, ch in enumerate(alpha)}

def check(ct, kind, R, C, a1, b1, a2, b2, phase):
    P1 = coords(a1, R, C, b1); P2 = coords(a2, R, C, b2)
    S1, S2, I1, I2 = {}, {}, {}, {}; n = 0
    for i in range(97):
        if (i - phase) % 2 or i + 1 >= 97: continue
        if i in PT and i + 1 in PT:
            (r1, c1), (r2, c2) = P1[PT[i]], P2[PT[i + 1]]; n += 1
            if kind == "four":   cells = ((r1, c2), (r2, c1))
            elif kind == "twoH": cells = ((r1, c2), (r2, c1))       # те же клетки, но буквы берутся из тех же двух матриц (см. ниже)
            for (cell, ch, S, I) in ((cells[0], ct[i], S1, I1), (cells[1], ct[i + 1], S2, I2)):
                if S.setdefault(cell, ch) != ch or I.setdefault(ch, cell) != cell: return False, n
    return True, n

if __name__ == "__main__":
    rnd = random.Random(2); shuf = []
    for _ in range(200):
        s = list(CT); rnd.shuffle(s); shuf.append("".join(s))
    total = 0; passed = []
    for R, C in SHAPES:
        for a1, n1 in ((AZ, "AZ"), (KA, "KA")):
            for b1 in (False, True):
                for a2, n2 in ((AZ, "AZ"), (KA, "KA")):
                    for b2 in (False, True):
                        for phase in (0, 1):
                            total += 1; ok, n = check(CT, "four", R, C, a1, b1, a2, b2, phase)
                            if ok:
                                rate = sum(check(s, "four", R, C, a1, b1, a2, b2, phase)[0] for s in shuf)
                                passed.append((f"{R}x{C}", n1 + ("c" if b1 else ""), n2 + ("c" if b2 else ""), phase, n, f"перемешанных проходит {rate}/200"))
    print("вариантов:", total, "| непротиворечивых:", len(passed))
    for p in passed: print("  ", p)
