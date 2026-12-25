# -*- coding: utf-8 -*-
"""Шифры типа Playfair на прямоугольной матрице из 26 букв (2x13 ... 13x2, а также 3x9, 4x7, 5x6 с пустыми клетками).
При ЛЮБОМ способе разбиения на пары буква шифра стоит в той же строке или в том же столбце матрицы, что и её буква текста.
Проверяем это необходимое условие на 22 парах подсказок (без S->S и K->K) для матриц из ключевых слов. Один процесс, секунды."""
import json, sys
from k4_polyphonic import CT, POS, PT
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
PAIRS = sorted({(PT[i], CT[i]) for i in POS if PT[i] != CT[i]})
SHAPES = [(2, 13), (13, 2), (3, 9), (9, 3), (4, 7), (7, 4), (5, 6), (6, 5)]

def keyed(word, base):
    out = []
    for ch in word + base:
        if ch not in out: out.append(ch)
    return "".join(out)

def score(alpha, R, C, bycols):
    pos = {}
    for n, ch in enumerate(alpha):
        pos[ch] = divmod(n, C) if not bycols else tuple(reversed(divmod(n, R)))
    row = sum(1 for p, c in PAIRS if pos[p][0] == pos[c][0]); col = sum(1 for p, c in PAIRS if pos[p][1] == pos[c][1])
    return row + col, row, col

if __name__ == "__main__":
    d = json.load(open("words_text8.json"))["words"]
    words = [w.upper() for w in (d.keys() if isinstance(d, dict) else [x[0] if isinstance(x, list) else x for x in d])]
    words = [w for w in words if 3 <= len(w) <= 14 and w.isalpha()]
    words = sorted(set(words + ["KRYPTOS", "PALIMPSEST", "ABSCISSA", "BERLIN", "CLOCK", "BERLINCLOCK", "SHADOW", "LUCID", "MEMORY", "SANBORN", "SCHEIDT", "LANGLEY", "EGYPT", "CARTER", "WELTZEITUHR", "ALEXANDERPLATZ", "NORTHEAST", "ILLUSION", "IQLUSION", "DESPARATLY", "UNDERGRUUND", "VIRTUALLY", "INVISIBLE", "DIGETAL", "INTERPRETATU", "POSITION", "FORCES"]))
    print("пар для проверки:", len(PAIRS), "| слов:", len(words))
    best = []; hist = {}
    for w in [""] + words:
        for base in (AZ, KA, AZ[::-1]):
            a = keyed(w, base)
            for R, C in SHAPES:
                for bycols in (False, True):
                    s, r, c = score(a, R, C, bycols); hist[s] = hist.get(s, 0) + 1
                    if s >= 17: best.append((s, r, c, w or "(нет)", "AZ" if base == AZ else "KA" if base == KA else "ZA", f"{R}x{C}", "по столбцам" if bycols else "по строкам"))
    print("распределение числа пар в одной строке или столбце (из %d):" % len(PAIRS), dict(sorted(hist.items())))
    for b in sorted(best, reverse=True)[:15]: print("  ", b)
    for name, a in (("AZ", AZ), ("KA", KA)):
        print(name, {f"{R}x{C}" + ("c" if bc else ""): score(a, R, C, bc) for R, C in SHAPES for bc in (False, True)})
