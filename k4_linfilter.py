# -*- coding: utf-8 -*-
"""Линейный «фильтр»: c_i = сумма a_j * p_(i+j) + сумма b_j * c_(i-j) + e (mod 26), коэффициенты неизвестны.
Окно по открытому тексту: от -wl до +wr (0..3), обратная связь по шифру: 0..3 прошлых букв. Алфавиты AZ/KA для текста и шифра.
Совместность проверяется отдельно по модулю 13 и по модулю 2."""
import itertools, random
from k4_polyphonic import CT, ALPH, POS, PT
from k4_freephase_q import nullspace

def rank_consistent(rows, rhs, n, q):
    part, basis = nullspace(rows, rhs, n, q)
    return part is not None, n - len(basis)

def run(ct, minred=4):
    hits = []; S = set(POS)
    for pa, ca in itertools.product(("AZ", "KA"), ("AZ", "KA")):
        P, C = ALPH[pa], ALPH[ca]
        for wl, wr, fb in itertools.product(range(4), range(4), range(4)):
            rows = []; rhs = []
            for i in POS:
                if all(i + j in S for j in range(-wl, wr + 1)) and i - fb >= 0:
                    r = [P.index(PT[i + j]) for j in range(-wl, wr + 1)] + [C.index(ct[i - j]) for j in range(1, fb + 1)] + [1]
                    rows.append(r); rhs.append(C.index(ct[i]))
            n = wl + wr + 1 + fb + 1
            if len(rows) - n < minred: continue
            ok13, r13 = rank_consistent(rows, rhs, n, 13); ok2, r2 = rank_consistent(rows, rhs, n, 2)
            if ok13 and ok2: hits.append((pa, ca, wl, wr, fb, len(rows), r13, r2))
            elif ok13 and len(rows) - r13 >= minred: hits.append((pa, ca, wl, wr, fb, len(rows), r13, "только mod 13"))
    return hits

if __name__ == "__main__":
    h = run(CT); print("K4: совместимых линейных фильтров:", len(h)); [print("  ", x) for x in h[:20]]
    rnd = random.Random(21); tot = 0
    for _ in range(20):
        s = list(CT); rnd.shuffle(s); tot += len(run("".join(s)))
    print("20 перемешанных:", tot)
    AZ = ALPH["AZ"]
    pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    out = []
    for i, ch in enumerate(pt):
        v = 3 * AZ.index(ch) + 5 * AZ.index(pt[i - 1]) + (7 * AZ.index(out[i - 1]) if i else 0) + 11
        out.append(AZ[v % 26])
    print("контроль:", [x for x in run("".join(out)) if x[:2] == ("AZ", "AZ")][:3])
