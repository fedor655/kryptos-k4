# -*- coding: utf-8 -*-
"""Биграммные «квадраты» на 26 буквах (матрицы 2x13 и 13x2): four-square (открытые матрицы - AZ или KRYPTOS, шифрующие - любые)
и two-square (обе матрицы любые: проверяем только с известной открытой раскладкой - тогда это тот же four-square).
Оба выравнивания пар. Проверка: каждая клетка шифрующей матрицы получает одну букву, каждая буква стоит в одной клетке."""
from k4_polyphonic import CT, ALPH, POS, PT

def check(shape, order1, order2, align):
    R, C = shape
    def rc(order, ch):
        i = ALPH[order].index(ch); return divmod(i, C)
    S2 = {}; S3 = {}; n = 0
    for i in sorted(POS):
        if (i - align) % 2 or i + 1 not in POS: continue
        a, b, c, d = PT[i], PT[i + 1], CT[i], CT[i + 1]
        ra, ca = rc(order1, a); rb, cb = rc(order2, b); n += 1
        for S, cell, val in ((S2, (ra, cb), c), (S3, (rb, ca), d)):
            if S.get(cell, val) != val: return False, n
            S[cell] = val
    for S in (S2, S3):
        if len(set(S.values())) < len(S): return False, n
    return True, n

if __name__ == "__main__":
    for shape in ((2, 13), (13, 2)):
        for o1 in ("AZ", "KA"):
            for o2 in ("AZ", "KA"):
                for align in (0, 1):
                    ok, n = check(shape, o1, o2, align)
                    print(f"матрица {shape[0]}x{shape[1]}, открытые раскладки {o1}/{o2}, выравнивание {align}: пар {n}, {'НЕ противоречит' if ok else 'противоречие'}")
