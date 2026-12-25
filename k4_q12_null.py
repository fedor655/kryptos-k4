# -*- coding: utf-8 -*-
"""Калибровка: насколько необычен лучший вариант периода 20 (и 13)? Нулевая модель - буквы шифра ВНЕ подсказок перемешаны
(связи из подсказок и сами варианты алфавита при этом те же)."""
import random, sys
import numpy as np
from k4_polyphonic import CT, POS
from k4_q12_enum import candidates, decrypt, loglik

def best(ct, L, hidden, std, sign):
    cands, _, _ = candidates(ct, L, hidden, std, sign)
    res = sorted(((loglik(decrypt(ct, L, hidden, std, sign, a)[1]), decrypt(ct, L, hidden, std, sign, a)[0], a) for a in cands), key=lambda t: -t[0])
    return res

if __name__ == "__main__":
    rnd = random.Random(77); S = set(POS); free = [i for i in range(97) if i not in S]
    for L, hidden, std in ((20, "plain", "KA"), (20, "cipher", "AZ"), (20, "cipher", "KA"), (13, "plain", "AZ")):
        res = best(CT, L, hidden, std, 1)
        print(f"--- период {L}, скрыт алфавит {'текста' if hidden == 'plain' else 'шифра'}, таблица {std}: вариантов {len(res)}")
        for sc, text, a in res[:4]: print("   %.1f %s" % (sc, text))
        null = []
        for _ in range(150):
            s = list(CT); vals = [s[i] for i in free]; rnd.shuffle(vals)
            for i, v in zip(free, vals): s[i] = v
            r = best("".join(s), L, hidden, std, 1)
            null.append(r[0][0])
        null.sort()
        print("   лучший у K4: %.1f | у перемешанных: медиана %.1f, 95%% %.1f, максимум %.1f | доля >= K4: %.2f" %
              (res[0][0], null[len(null) // 2], null[int(len(null) * 0.95)], null[-1], sum(x >= res[0][0] for x in null) / len(null)))
