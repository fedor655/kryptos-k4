# -*- coding: utf-8 -*-
"""Quagmire III (ОДИН скрытый алфавит для текста и шифра, как в K1/K2) при длинных периодах 15-48:
Виженер (y = x + k) и Бофор (y = k - x), обычное выравнивание и свободная фаза второй подсказки. Точная проверка."""
import sys
from k4_freephase_q import feasible

if __name__ == "__main__":
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    for sign, name in ((1, "Виженер"), (-1, "Бофор")):
        for L in range(lo, hi + 1):
            res = {d: feasible(L, d, "Q3", sign, tries=150) for d in range(L)}
            yes = [d for d, r in res.items() if r == "да"]; unk = [d for d, r in res.items() if r == "?"]
            print(f"{name} L={L}: обычное выравнивание - {res[0]}; допустимые сдвиги фазы: {yes}" + (f"; не решено: {unk}" if unk else ""), flush=True)
