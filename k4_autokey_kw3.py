# -*- coding: utf-8 -*-
"""Автоключ по тексту с таблицами по ключевому слову: добивка.

 T3d  A произвольный, N из семейства, алфавит ключа B = N / AZ / KA, сдвиги 1..5
 T3e  A произвольный (текст и ключ), N из семейства, сдвиги 10..11: проверок на подсказках
      почти нет, поэтому расшифровываем весь K4 для каждого алфавита и оцениваем по четвёркам

Запуск: python -I k4_autokey_kw3.py words_text8.json vocab_surface.txt
"""
import sys, os, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from k4_autokey_kw import (CT, AZ, KA, PT, POS, C, ai, PL, build_alphabets)

HERE = os.path.dirname(os.path.abspath(__file__))


def reduce_mod(M, q):
    """Приведение [M | I]. Возвращает (pivots, R, T, rank)."""
    n, m = len(M), len(M[0])
    A = [[x % q for x in row] + [1 if i == j else 0 for j in range(n)] for i, row in enumerate(M)]
    piv = []
    r = 0
    for col in range(m):
        p = None
        for i in range(r, n):
            if A[i][col]:
                p = i
                break
        if p is None:
            continue
        A[r], A[p] = A[p], A[r]
        inv = pow(A[r][col], -1, q)
        A[r] = [(x * inv) % q for x in A[r]]
        for i in range(n):
            if i != r and A[i][col]:
                f = A[i][col]
                A[i] = [(x - f * y) % q for x, y in zip(A[i], A[r])]
        piv.append(col)
        r += 1
    R = np.array([row[:m] for row in A], dtype=np.int64)
    T = np.array([row[m:] for row in A], dtype=np.int64)
    return piv, R, T, r


def main():
    alphs, tags, mat = build_alphabets(sys.argv[1:3])
    K = mat.shape[0]
    QG = np.fromfile(os.path.join(HERE, "quadgrams_big.f32"), dtype=np.float32)
    azrow = np.arange(26, dtype=np.int64)[None, :]
    karow = np.array([KA.index(ch) for ch in AZ], dtype=np.int64)[None, :]

    # ---------------- T3d ----------------
    print("T3d: A произвольный, N из семейства, алфавит ключа B = N / AZ / KA")
    for L in range(1, 6):
        use = [i for i in POS if (i - L) in PT]
        byl = {}
        for i in use:
            byl.setdefault(PT[i], []).append(i)
        pairs = [(a, b) for lst in byl.values() for a, b in zip(lst, lst[1:])]
        even = [(a, b) for a, b in pairs if (b - a) % 2 == 0]
        odd = [(a, b) for a, b in pairs if (b - a) % 2 == 1]
        ninv = len(even) + max(0, len(odd) - 1)
        tot = 0
        for eps in (1, -1):
            for bname, bm in (("N", mat), ("AZ", azrow), ("KA", karow)):
                def q(i):
                    return mat[:, ai[C[i]]] - eps * bm[:, ai[PT[i - L]]]
                ok = np.ones(K, dtype=bool)
                for a, b in even:
                    ok &= ((q(b) - q(a)) % 26 == 0)
                if odd:
                    a0, b0 = odd[0]
                    base = (1 if b0 % 2 else -1) * (q(b0) - q(a0))
                    for a, b in odd[1:]:
                        ok &= (((1 if b % 2 else -1) * (q(b) - q(a)) - base) % 26 == 0)
                surv = []
                for k in np.nonzero(ok)[0]:
                    idxN = mat[k]
                    idxB = mat[k] if bname == "N" else bm[0]
                    for dk in range(26):
                        amap = {}
                        good = True
                        for i in use:
                            v = (int(idxN[ai[C[i]]]) - (dk if i % 2 else 0) - eps * int(idxB[ai[PT[i - L]]])) % 26
                            if amap.setdefault(PT[i], v) != v:
                                good = False
                                break
                        if good and len(set(amap.values())) == len(amap):
                            surv.append(k)
                            break
                tot += len(surv)
                for k in surv[:6]:
                    print("    L=%d eps=%+d B=%s: %s %s" % (L, eps, bname, tags[k], alphs[k]))
        print("  L=%d: пар %d, инвариантов %d (%.1f бит); прошло с однозначным A: %d" %
              (L, len(pairs), ninv, ninv * 4.7, tot))

    # ---------------- T3e ----------------
    print("\nT3e: A произвольный, N из семейства, сдвиги 10..11, оценка полной расшифровки")
    pidx = {ch: k for k, ch in enumerate(PL)}
    nA = len(PL)
    inc = np.zeros(98, dtype=bool)
    for i in PT:
        inc[i] = True
    for L in (10, 11):
        for eps in (1, -1):
            M, W = [], []
            for res in range(L):
                cls = [i for i in POS if i % L == res]
                for a, b in zip(cls, cls[1:]):
                    m = (b - a) // L
                    row = [0] * (nA + 2)
                    wrow = [0] * 26
                    sg = 1
                    for r in range(m):
                        t = b - r * L
                        wrow[ai[C[t]]] += sg
                        row[nA + (t % 2)] += sg
                        sg *= -eps
                    row[pidx[PT[b]]] += 1
                    row[pidx[PT[a]]] -= sg
                    M.append(row)
                    W.append(wrow)
            g = [0] * (nA + 2)
            g[pidx["E"]] = 1                         # калибровка: A(E) = 0
            M.append(g)
            W.append([0] * 26)
            Wm = np.array(W, dtype=np.int64)
            RHS = mat @ Wm.T
            sol = {}
            okall = np.ones(K, dtype=bool)
            for qm in (2, 13):
                piv, R, T, r = reduce_mod(M, qm)
                if r < len(M):
                    okall &= ((RHS @ T[r:].T) % qm == 0).all(axis=1)
                free = [c for c in range(nA + 2) if c not in piv]
                xp = np.zeros((K, nA + 2), dtype=np.int64)
                xp[:, piv] = (RHS @ T[:r].T) % qm
                nulls = []
                for f in free:
                    v = np.zeros(nA + 2, dtype=np.int64)
                    v[f] = 1
                    for kk, pc in enumerate(piv):
                        v[pc] = (-R[kk][f]) % qm
                    nulls.append(v)
                sol[qm] = (xp, nulls)
            rows = np.nonzero(okall)[0]
            n2, n13 = len(sol[2][1]), len(sol[13][1])
            print("  L=%d eps=%+d: совместных алфавитов %d; свободных переменных: mod 2 - %d, mod 13 - %d" %
                  (L, eps, len(rows), n2, n13))
            best = []
            ninj = 0
            sub = mat[rows]
            for c2 in itertools.product(range(2), repeat=n2):
                x2 = sol[2][0][rows].copy()
                for cf, v in zip(c2, sol[2][1]):
                    x2 = (x2 + cf * v) % 2
                for c13 in itertools.product(range(13), repeat=n13):
                    x13 = sol[13][0][rows].copy()
                    for cf, v in zip(c13, sol[13][1]):
                        x13 = (x13 + cf * v) % 13
                    X = (13 * x2 + 14 * x13) % 26
                    Av = X[:, :nA]
                    srt = np.sort(Av, axis=1)
                    inj = (np.diff(srt, axis=1) != 0).all(axis=1)
                    if not inj.any():
                        continue
                    ninj += int(inj.sum())
                    Xi, Ni = X[inj], sub[inj]
                    n = Xi.shape[0]
                    V = np.zeros((n, 98), dtype=np.int64)
                    have = np.zeros(98, dtype=bool)
                    for i in POS:
                        V[:, i] = Xi[:, pidx[PT[i]]]
                        have[i] = True
                    for res in range(L):
                        cls = [i for i in POS if i % L == res]
                        if not cls:
                            continue
                        t = cls[0] + L
                        while t <= 97:
                            if not have[t]:
                                V[:, t] = (Ni[:, ai[C[t]]] - Xi[:, nA + (t % 2)] - eps * V[:, t - L]) % 26
                                have[t] = True
                            t += L
                        t = cls[0]
                        while t - L >= 1:
                            V[:, t - L] = (eps * (Ni[:, ai[C[t]]] - Xi[:, nA + (t % 2)] - V[:, t])) % 26
                            have[t - L] = True
                            t -= L
                    inv = -np.ones((n, 26), dtype=np.int64)
                    ar = np.arange(n)
                    for j, ch in enumerate(PL):
                        inv[ar, Xi[:, j]] = ai[ch]
                    TXT = np.take_along_axis(inv, V[:, 1:98], axis=1)      # n x 97, -1 = неизвестно
                    known = (TXT >= 0) & have[1:98][None, :]
                    tot = np.zeros(n)
                    cnt = np.zeros(n)
                    for i in range(94):
                        if inc[i + 1] and inc[i + 2] and inc[i + 3] and inc[i + 4]:
                            continue
                        kq = known[:, i] & known[:, i + 1] & known[:, i + 2] & known[:, i + 3]
                        code = ((TXT[:, i] * 26 + TXT[:, i + 1]) * 26 + TXT[:, i + 2]) * 26 + TXT[:, i + 3]
                        code = np.where(kq, code, 0)
                        tot += np.where(kq, QG[code], 0.0)
                        cnt += kq
                    mean = np.where(cnt >= 10, tot / np.maximum(cnt, 1), -99.0)
                    for j in np.argsort(-mean)[:3]:
                        if mean[j] > -90:
                            txt = "".join(AZ[x] if (x >= 0 and h) else "." for x, h in zip(TXT[j], have[1:98]))
                            best.append((float(mean[j]), int(cnt[j]), txt, tags[rows[np.nonzero(inj)[0][j]]]))
            best.sort(key=lambda b: -b[0])
            print("     взаимно однозначных решений %d; лучшие по среднему баллу четвёрок (не меньше 10 четвёрок):" % ninj)
            for sc, n, txt, tag in best[:4]:
                print("       %6.2f (%2d) %-9s %-13s %s" % (sc, n, tag[0], tag[1], txt))


if __name__ == "__main__":
    main()
