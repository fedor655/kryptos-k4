# -*- coding: utf-8 -*-
"""Гипотеза: текст записан в сетку шириной 7, буквы ВНУТРИ каждой строки переставлены одной и той же перестановкой
(как столбцы под ключевым словом из 7 букв), а затем зашифрованы обычной таблицей с периодическим ключом.
Тогда подсказки Сэнборна верны «по строкам», а не буква в букву. Лёгкая точная проверка: 5040 перестановок x 12 таблиц x периоды.
Варианты: сетка с «?» перед K4 и без него; ключ идёт по позициям шифртекста или по позициям открытого текста."""
import itertools, random, sys
from k4_polyphonic import CT, AZ, KA, POS, PT

TABLES = [(t, pa, ca) for t in ("vig", "beau", "var") for pa in ("AZ", "KA") for ca in ("AZ", "KA")]
ALPH = {"AZ": AZ, "KA": KA}
def keyval(t, pa, ca, p, c):
    P, C = ALPH[pa].index(p), ALPH[ca].index(c)
    return (C - P) % 26 if t == "vig" else (C + P) % 26 if t == "beau" else (P - C) % 26

def scan(ct, W=7, periods=range(1, 15), minchecks=5):
    hits = []; best = (0, None)
    perms = list(itertools.permutations(range(W)))
    for g in (0, 1):                                   # g = 1: перед K4 стоит «?», занимающий первую клетку
        cells = {}                                     # номер клетки -> индекс буквы K4
        for i in range(97): cells[i + g] = i
        for pi in perms:
            # клетка шифра n = (r, j) получает открытую букву из клетки (r, pi[j])
            pairs = []                                 # (клетка шифра, клетка текста, буква текста, буква шифра)
            for n, i in cells.items():
                r, j = divmod(n, W); src = r * W + pi[j]
                if src in cells and cells[src] in PT: pairs.append((n, src, PT[cells[src]], ct[i]))
            for t, pa, ca in TABLES:
                kv = [(n, src, keyval(t, pa, ca, p, c)) for n, src, p, c in pairs]
                for L in periods:
                    for mode in (0, 1):                # 0: ключ по позиции шифра, 1: по позиции открытой буквы
                        cls = {}; ok = True
                        for n, src, k in kv:
                            s = (n if mode == 0 else src) % L
                            if cls.setdefault(s, k) != k: ok = False; break
                        checks = len(kv) - len(cls)
                        if ok and checks >= minchecks: hits.append((g, pi, t, pa, ca, L, mode, checks))
                        if ok and checks > best[0]: best = (checks, (g, pi, t, pa, ca, L, mode))
    return hits, best

if __name__ == "__main__":
    hits, best = scan(CT)
    print("K4: прошедших с 5 и более избыточными проверками:", len(hits), "| наибольшее число проверок у прошедшего:", best)
    for h in hits[:20]: print("  ", h)
    rnd = random.Random(3)
    for n in range(3):
        s = list(CT); rnd.shuffle(s); h2, b2 = scan("".join(s))
        print(f"перемешанный {n}: прошедших {len(h2)}, наибольшее число проверок {b2[0]}")
