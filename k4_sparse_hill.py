# -*- coding: utf-8 -*-
"""«Разреженный Хилл»: p_i = a_k*c_i + b_k*c_(i+d1) [+ g_k*c_(i+d2)] + e_k, где k = (i + фаза) mod m - столбец сетки шириной m,
а коэффициенты свои для каждого столбца. Шифртекст известен целиком, поэтому каждая буква подсказки даёт уравнение.
Точное решение по модулям 2 и 13 для каждого столбца; сообщаются только сочетания, где ВСЕ столбцы совместны и избыточных проверок >= 4."""
import itertools, random
from k4_polyphonic import CT, AZ, KA, PT
from k4_freephase_q import nullspace
N = len(CT)
def consistent(eqs, nvar):
    A = [e[0] for e in eqs]; b = [e[1] for e in eqs]; rank_def = 0
    for q in (13, 2):
        p, basis = nullspace([[x % q for x in r] for r in A], [x % q for x in b], nvar, q)
        if p is None: return None
        rank_def += len(basis)
    return rank_def
def test(ct, pt, quiet=False):
    hits = []; tested = 0
    for (an_p, Ap), (an_c, Ac) in itertools.product((("AZ", AZ), ("KA", KA)), repeat=2):
        c = [Ac.index(ch) for ch in ct]; p = {i: Ap.index(ch) for i, ch in pt.items()}
        for m in range(2, 9):
            tapsets = [(d,) for d in range(-12, 13) if d] + ([(d1, d2) for d1 in range(-4, 5) for d2 in range(d1 + 1, 5) if d1 and d2] if m <= 4 else [])
            for taps in tapsets:
                nvar = 2 + len(taps)
                for ph in range(m):
                    cols = {}
                    for i, v in p.items():
                        if all(0 <= i + d < N for d in taps): cols.setdefault((i + ph) % m, []).append(([c[i]] + [c[i + d] for d in taps] + [1], v))
                    excess = sum(max(0, len(e) - nvar) for e in cols.values())
                    if excess < 4: continue
                    tested += 1
                    if all(consistent(e, nvar) is not None for e in cols.values()): hits.append((an_p, an_c, m, taps, ph, excess))
    return tested, hits
t, h = test(CT, PT); print("K4: проверено сочетаний", t, "| совместных:", len(h))
for x in h[:10]: print("  ", x)
rnd = random.Random(2); tot = 0
for _ in range(10):
    s = list(CT); rnd.shuffle(s); tot += len(test("".join(s), PT)[1])
print("перемешанный K4, 10 раз: совместных всего", tot)
