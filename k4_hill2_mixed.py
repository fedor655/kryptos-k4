# -*- coding: utf-8 -*-
"""Шифр Хилла 2x2 (аффинный) со СМЕШАННЫМ алфавитом с одной стороны.

 F1: шифр в AZ, алфавит текста s произвольный:
       c1 = a*s(p1) + b*s(p2) + e1,  c2 = c*s(p1) + d*s(p2) + e2   (mod 26)
 F2: текст в AZ, алфавит шифра n произвольный:
       n(c1) = a*p1 + b*p2 + e1,     n(c2) = c*p1 + d*p2 + e2
 Обе разбивки на пары. Решаем по модулям 13 и 2 отдельно (26 = 2*13).

Запуск: python -I k4_hill2_mixed.py
"""
import itertools

CT = "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKUHUAUEKCAR"
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
PT = {}
for s0, w in ((22, "EASTNORTHEAST"), (64, "BERLINCLOCK")):
    for j, ch in enumerate(w):
        PT[s0 + j] = ch
POS = sorted(PT)
C = {i: CT[i - 1] for i in range(1, 98)}
ai = {ch: k for k, ch in enumerate(AZ)}
PL = sorted(set(PT.values()))
CL = sorted(set(C[i] for i in POS))


def elim(M, rhs, q):
    """Гаусс по модулю q. Возвращает (совместна?, ранг, число проверок)."""
    n, m = len(M), len(M[0])
    A = [[x % q for x in row] + [rhs[i] % q] for i, row in enumerate(M)]
    r = 0
    for col in range(m):
        piv = None
        for i in range(r, n):
            if A[i][col]:
                piv = i
                break
        if piv is None:
            continue
        A[r], A[piv] = A[piv], A[r]
        inv = pow(A[r][col], -1, q)
        A[r] = [(x * inv) % q for x in A[r]]
        for i in range(n):
            if i != r and A[i][col]:
                f = A[i][col]
                A[i] = [(x - f * y) % q for x, y in zip(A[i], A[r])]
        r += 1
    ok = all(A[i][m] == 0 for i in range(r, n))
    return ok, r, n - r


def pairs_for(first_parity):
    out = []
    for i in POS:
        if i % 2 == first_parity and (i + 1) in PT:
            out.append((i, i + 1))
    return out


def main():
    for name, fp in (("пары (нечётная, чётная)", 1), ("пары (чётная, нечётная)", 0)):
        prs = pairs_for(fp)
        print("\n%s: известных пар %d" % (name, len(prs)))
        # ---------- F1 ----------
        pidx = {ch: k for k, ch in enumerate(PL)}
        nu = len(PL) + 2
        res = {}
        for q in (13, 2):
            good = []
            ntest = 0
            for a0 in (1, 0):                       # a != 0 (нормировка a = 1) или a = 0 (нормировка b = 1)
                betas = range(q) if a0 else (1,)
                for beta in betas:
                    for gam in range(q):
                        for dl in range(q):
                            det = (dl - beta * gam) % q if a0 else (-gam) % q
                            if det == 0:
                                continue
                            M, rhs = [], []
                            for i, j in prs:
                                r1 = [0] * nu
                                r1[pidx[PT[i]]] += a0
                                r1[pidx[PT[j]]] += beta
                                r1[len(PL)] += 1
                                M.append(r1)
                                rhs.append(ai[C[i]])
                                r2 = [0] * nu
                                r2[pidx[PT[i]]] += gam
                                r2[pidx[PT[j]]] += dl
                                r2[len(PL) + 1] += 1
                                M.append(r2)
                                rhs.append(ai[C[j]])
                            ok, rank, nchk = elim(M, rhs, q)
                            ntest += 1
                            if ok:
                                good.append((a0, beta, gam, dl, rank, nchk))
            res[q] = good
            print("  F1 (алфавит текста произвольный) mod %2d: вариантов матрицы %d, совместных %d" %
                  (q, ntest, len(good)), good[:6])
        # ---------- F2 ----------
        cidx = {ch: k for k, ch in enumerate(CL)}
        nu = len(CL) + 2
        for q in (13, 2):
            good = []
            ntest = 0
            for a, b, c_, d in itertools.product(range(q), repeat=4):
                if (a * d - b * c_) % q == 0:
                    continue
                M, rhs = [], []
                for i, j in prs:
                    r1 = [0] * nu
                    r1[cidx[C[i]]] += 1
                    r1[len(CL)] -= 1
                    M.append(r1)
                    rhs.append(a * ai[PT[i]] + b * ai[PT[j]])
                    r2 = [0] * nu
                    r2[cidx[C[j]]] += 1
                    r2[len(CL) + 1] -= 1
                    M.append(r2)
                    rhs.append(c_ * ai[PT[i]] + d * ai[PT[j]])
                ok, rank, nchk = elim(M, rhs, q)
                ntest += 1
                if ok:
                    good.append((a, b, c_, d, rank, nchk))
            print("  F2 (алфавит шифра произвольный)  mod %2d: вариантов матрицы %d, совместных %d" %
                  (q, ntest, len(good)), good[:6])


if __name__ == "__main__":
    main()
