# -*- coding: utf-8 -*-
"""Автоключ с ПРОИЗВОЛЬНОЙ таблицей Quagmire: y(c[i]) = x(p[i]) + z(буква ключа), все три алфавита (текста, шифра, ключа) произвольные.
Буква ключа - буква шифртекста или открытого текста на расстоянии L (вперёд или назад). Точная проверка: есть ли взаимно
однозначные x и y (на алфавит ключа условий не накладываем - проверка только слабее от этого)."""
import random
from k4_polyphonic import CT, POS, PT, AZ
import k4_rowcol_q4 as R
def test(kind, L, ct=CT):
    def kv(i):
        j = i - L
        if not 0 <= j < len(ct): return [("primer", j)]
        if kind == "шифр": return [("z", ct[j])]
        return [("z", PT[j])] if j in PT else [("u", j)]
    return R.feasible(kv, ct=ct, tries=20)
if __name__ == "__main__":
    for kind in ("шифр", "текст"):
        out = []
        for L in list(range(1, 61)) + list(range(-60, 0)):
            res, free = test(kind, L)
            out.append((L, res, free))
        no = [L for L, r, f in out if r.startswith("нет")]; yes = [(L, f) for L, r, f in out if r == "да"]; unk = [L for L, r, f in out if r == "?"]
        print(f"автоключ по букве ({kind}): исключены расстояния {no}")
        print(f"   возможны (расстояние, свободных параметров): {yes}")
        if unk: print("   не решено:", unk)
    # сравнение: сколько расстояний исключается у перемешанного шифртекста
    rnd = random.Random(2); cnt = []
    for _ in range(10):
        s = list(CT); rnd.shuffle(s); s = "".join(s)
        cnt.append(sum(1 for L in range(1, 61) if test("шифр", L, s)[0].startswith("нет")))
    print("у 10 перемешанных шифртекстов исключается расстояний (1..60, по шифру):", cnt)
