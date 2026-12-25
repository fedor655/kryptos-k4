# -*- coding: utf-8 -*-
"""Доразбор совпадений из k4_autokey_kw.py (автоключ по тексту, L = 4..9).

Для каждого прошедшего алфавита решаем систему полностью (по модулям 2 и 13, затем CRT),
требуем взаимной однозначности и, где можно, расшифровываем весь K4.

Запуск: python -I k4_autokey_kw2.py words_text8.json vocab_surface.txt
"""
import sys, os, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from k4_autokey_kw import (CT, AZ, PT, POS, C, ai, PL, CL, checks, passing, build_alphabets)


def solve_all(M, rhs, q, cap=3):
    """Все решения M x = rhs (mod q); None если несовместно или свободных переменных > cap."""
    n, m = len(M), len(M[0])
    A = [[x % q for x in row] + [rhs[i] % q] for i, row in enumerate(M)]
    piv_cols = []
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
        piv_cols.append(col)
        r += 1
    for i in range(r, n):
        if A[i][m]:
            return None
    free = [c for c in range(m) if c not in piv_cols]
    if len(free) > cap:
        return None
    sols = []
    for vals in itertools.product(range(q), repeat=len(free)):
        x = [0] * m
        for c, v in zip(free, vals):
            x[c] = v
        for k, pc in enumerate(piv_cols):
            x[pc] = (A[k][m] - sum(A[k][c] * x[c] for c in free)) % q
        sols.append(x)
    return sols


def crt(x2, x13):
    return [(13 * a + 14 * b) % 26 for a, b in zip(x2, x13)]     # 13=1 mod 2,0 mod 13; 14=0 mod 2,1 mod 13


def main():
    global QG
    alphs, tags, mat = build_alphabets(sys.argv[1:3])
    QG = np.fromfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "quadgrams_big.f32"),
                     dtype=np.float32)
    print("четвёрки: %d значений; ENGLISH-образец 'THEREISNOTHING' = %.2f" % (
        QG.size, np.mean([QG[((ai[a] * 26 + ai[b]) * 26 + ai[c]) * 26 + ai[d]]
                          for a, b, c, d in zip("THEREISNOTH", "HEREISNOTHI", "EREISNOTHIN", "REISNOTHING")])))
    pidx = {ch: k for k, ch in enumerate(PL)}
    cidx = {ch: k for k, ch in enumerate(CL)}
    print("T3a: N из семейства, A произвольный. Полное решение, однозначность, расшифровка")
    for L in range(6, 10):
        for eps in (1, -1):
            M, W = [], []
            for res in range(L):
                cls = [i for i in POS if i % L == res]
                for a, b in zip(cls, cls[1:]):
                    m = (b - a) // L
                    row = [0] * (len(PL) + 2)
                    wrow = [0] * 26
                    sg = 1
                    for r in range(m):
                        t = b - r * L
                        wrow[ai[C[t]]] += sg
                        row[len(PL) + (t % 2)] += sg
                        sg *= -eps
                    row[pidx[PT[b]]] += 1
                    row[pidx[PT[a]]] -= sg
                    M.append(row)
                    W.append(wrow)
            chk = checks(M, W)
            hit = np.nonzero(passing(chk, mat))[0]
            ninj = 0
            texts = {}
            for k in hit:
                idx = mat[k]
                rhs = [int(sum(w[l] * idx[l] for l in range(26))) for w in W]
                s2 = solve_all(M, rhs, 2)
                s13 = solve_all(M, rhs, 13)
                if not s2 or not s13:
                    continue
                for x2 in s2:
                    for x13 in s13:
                        x = crt(x2, x13)
                        amap = {ch: x[pidx[ch]] for ch in PL}
                        if len(set(amap.values())) < len(amap):
                            continue
                        kk = (x[len(PL)], x[len(PL) + 1])       # ключ для чётных, нечётных позиций
                        inv = {v: ch for ch, v in amap.items()}
                        v = {i: amap[PT[i]] for i in POS}
                        for res in range(L):
                            cls = [i for i in POS if i % L == res]
                            if not cls:
                                continue
                            t = cls[0] + L
                            while t <= 97:
                                if t not in v:
                                    v[t] = (int(idx[ai[C[t]]]) - kk[t % 2] - eps * v[t - L]) % 26
                                t += L
                            t = cls[0]
                            while t - L >= 1:
                                v[t - L] = (eps * (int(idx[ai[C[t]]]) - kk[t % 2] - v[t])) % 26
                                t -= L
                        txt = "".join(inv.get(v[i], ".") if i in v else "?" for i in range(1, 98))
                        texts.setdefault(txt, (tags[k], alphs[k]))
            ninj = len(texts)
            print("\n L=%d eps=%+d: прошло проверки %d, различных взаимно однозначных расшифровок %d" %
                  (L, eps, len(hit), ninj))
            # лучшие по числу опознанных букв вне подсказок
            def qscore(txt):
                tot, n = 0.0, 0
                for i in range(len(txt) - 3):
                    w = txt[i:i + 4]
                    if "." in w or "?" in w:
                        continue
                    if all((i + 1 + d) in PT for d in range(4)):
                        continue
                    a, b, c_, d_ = (ai[ch] for ch in w)
                    tot += float(QG[((a * 26 + b) * 26 + c_) * 26 + d_])
                    n += 1
                return (tot / n if n else -99.0), n

            ranked = sorted(((qscore(txt), txt, tg) for txt, tg in texts.items()), key=lambda r: -r[0][0])
            for (sc, n), txt, (tag, s) in ranked[:5]:
                known = sum(1 for i, ch in enumerate(txt) if ch not in ".?" and (i + 1) not in PT)
                print("   %-9s %-14s четвёрок %2d, средний балл %6.2f, опознано %2d: %s" %
                      (tag[0], tag[1], n, sc, known, txt))

    print("\nT3b: A из семейства, N произвольный. Однозначность N на 14 буквах шифра")
    for L in range(4, 7):
        for eps in (1, -1):
            M, W = [], []
            for i in POS:
                if (i - L) in PT:
                    row = [0] * (len(CL) + 2)
                    row[cidx[C[i]]] += 1
                    row[len(CL) + (i % 2)] -= 1
                    wrow = [0] * 26
                    wrow[ai[PT[i]]] += 1
                    wrow[ai[PT[i - L]]] += eps
                    M.append(row)
                    W.append(wrow)
            used = sorted(set(C[i] for i in POS if (i - L) in PT))
            chk = checks(M, W)
            hit = np.nonzero(passing(chk, mat))[0]
            good = []
            for k in hit:
                idx = mat[k]
                rhs = [int(sum(w[l] * idx[l] for l in range(26))) for w in W]
                s2 = solve_all(M, rhs, 2, cap=6)
                s13 = solve_all(M, rhs, 13, cap=2)
                if not s2 or not s13:
                    continue
                ok = False
                for x2 in s2:
                    for x13 in s13:
                        x = crt(x2, x13)
                        vals = [x[cidx[ch]] for ch in used]
                        if len(set(vals)) == len(vals):
                            ok = True
                            break
                    if ok:
                        break
                if ok:
                    good.append(k)
            print(" L=%d eps=%+d: прошло проверки %d, из них с однозначным N на %d буквах: %d" %
                  (L, eps, len(hit), len(used), len(good)))
            for k in good[:8]:
                print("     ", tags[k], alphs[k])


if __name__ == "__main__":
    main()
