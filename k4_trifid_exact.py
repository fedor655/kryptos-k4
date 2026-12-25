# -*- coding: utf-8 -*-
"""Trifid с ПРОИЗВОЛЬНЫМ кубом 3x3x3 (любая раскладка 26 букв + пустая клетка), любой период и любая фаза блоков.
Точная проверка: подсказки дают равенства между координатами букв; если у двух разных букв совпали все три координаты
или равенства требуют больше трёх разных значений координаты (здесь не проверяется) - случай невозможен. Секунды, один процесс."""
import random, sys
from k4_polyphonic import CT, POS, PT
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def feasible(ct, L, ph):
    par = list(range(78))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    def var(ch, k): return AZ.index(ch) * 3 + k
    n = len(ct); used = 0
    # блоки: позиции i, у которых (i + ph) // L одинаково; последний блок может быть короче
    blocks = {}
    for i in range(n): blocks.setdefault((i + ph) // L, []).append(i)
    for b in blocks.values():
        m = len(b)
        for j in range(m):                       # буква шифра j блока
            for k in range(3):
                t = 3 * j + k; layer, idx = divmod(t, m); src = b[idx]
                if src in PT:
                    a, c = find(var(ct[b[j]], k)), find(var(PT[src], layer))
                    if a != c: par[a] = c
                    used += 1
    sig = {}
    for ch in AZ:
        s = tuple(find(var(ch, k)) for k in range(3))
        if s in sig: return False, used, sig[s] + "=" + ch
        sig[s] = ch
    return True, used, ""

if __name__ == "__main__":
    rnd = random.Random(4); shuf = []
    for _ in range(100):
        s = list(CT); rnd.shuffle(s); shuf.append("".join(s))
    ok_all = []; tot = 0
    for L in range(2, 98):
        good = []
        for ph in range(L):
            tot += 1; ok, used, why = feasible(CT, L, ph)
            if ok: good.append(ph)
        if good:
            rate = sum(feasible(s, L, good[0])[0] for s in shuf)
            ok_all.append((L, good, rate))
    print("проверено сочетаний период/фаза:", tot)
    print("периоды, где хоть одна фаза не даёт противоречия:", [(L, len(g)) for L, g, r in ok_all])
    for L, g, r in ok_all[:25]: print(f"  период {L}: фаз без противоречия {len(g)} (например {g[:6]}); перемешанных шифртекстов проходит {r}/100")
