# -*- coding: utf-8 -*-
"""Похожи ли БУКВЫ ключа на подсказках на английский текст (по частотам букв), если читать таблицу скульптуры «как есть»?
Ключ = буква в теле таблицы (алфавит KRYPTOS) или в шапке/на полях (обычный алфавит); 3 вида таблиц x алфавиты текста и шифра x
алфавит ключа. Сравнение с перемешанным шифртекстом (20 000 раз), поправка на число вариантов."""
import math, random
import numpy as np
from k4_polyphonic import CT, ALPH, POS, PT
from k4_q12_enum import P4, AZ

F1 = P4.sum(axis=(1, 2, 3)); LOGF = np.log(F1 * 26)
def keys(ct, kind, pa, ca, ka):
    out = []
    for i in POS:
        p = ALPH[pa].index(PT[i]); c = ALPH[ca].index(ct[i])
        k = (c - p) % 26 if kind == "виж" else (c + p) % 26 if kind == "боф" else (p - c) % 26
        out.append(ALPH[ka][k])
    return "".join(out)
def score(s): return float(sum(LOGF[AZ.index(ch)] for ch in s))

if __name__ == "__main__":
    rnd = random.Random(3); variants = [(k, pa, ca, ka) for k in ("виж", "боф", "вар") for pa in ("AZ", "KA") for ca in ("AZ", "KA") for ka in ("AZ", "KA")]
    real = {v: score(keys(CT, *v)) for v in variants}
    N = 20000; cnt = {v: 0 for v in variants}; glob = 0; best = max(real.values())
    idx = sorted(POS)
    for _ in range(N):
        s = list(CT); rnd.shuffle(s); s = "".join(s)
        m = -1e9
        for v in variants:
            x = score(keys(s, *v)); m = max(m, x)
            if x >= real[v]: cnt[v] += 1
        if m >= best: glob += 1
    print("ожидание для английского ключа из 24 букв: %.1f; для случайного: %.1f" % (24 * float((F1 * np.log(F1 * 26)).sum()), 24 * float(LOGF.mean())))
    for v in sorted(variants, key=lambda v: -real[v])[:8]:
        k = keys(CT, *v)
        print("%s текст %s шифр %s ключ %s: %s %s  оценка %+.1f  P = %.4f" % (v[0], v[1], v[2], v[3], k[:13], k[13:], real[v], cnt[v] / N))
    print("лучший из 24 вариантов у перемешанных не хуже, чем у K4: P = %.3f" % (glob / N))
