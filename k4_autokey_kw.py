# -*- coding: utf-8 -*-
"""Автоключ с таблицами по ключевому слову (+ ключ периода 2, т.е. чередование чётности).

Семейства алфавитов: слово+остаток (AZ), слово+остаток в обратном порядке,
слово+остаток в порядке KA, столбцовая перестановка алфавита по слову.

Проверки (все точные, на подсказках):
 T1  закон чётности: I1 (алфавит текста, 13 букв) и I2 (алфавит шифра, 14 букв)
 T3a автоключ по тексту: A(p_i) = N(c_i) - k[i mod 2] - eps*A(p_{i-L});
     N из семейства, A произвольный (один и тот же для текста и ключа)
 T3b то же, но A из семейства, N произвольный
 T3c A произвольный, N и B (алфавит ключа) из семейства, L = 1, 2
 T4  автоключ по шифртексту: A(p_i) = N(c_i) - k[i mod 2] - eps*B(c_{i-L}),
     B = N, AZ или KA; A произвольный

Запуск: python -I k4_autokey_kw.py words_text8.json vocab_surface.txt
"""
import sys, json
import numpy as np

CT = "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKUHUAUEKCAR"
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
PT = {}
for s0, w in ((22, "EASTNORTHEAST"), (64, "BERLINCLOCK")):
    for j, ch in enumerate(w):
        PT[s0 + j] = ch                      # позиции с 1
POS = sorted(PT)
C = {i: CT[i - 1] for i in range(1, 98)}
ai = {ch: k for k, ch in enumerate(AZ)}
PL = sorted(set(PT.values()))                # 13 букв текста
CL = sorted(set(C[i] for i in POS))          # 14 букв шифра


def left_null(M, q):
    n = len(M)
    m = len(M[0])
    A = [[x % q for x in row] + [1 if i == j else 0 for j in range(n)] for i, row in enumerate(M)]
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
    return [row[m:] for row in A[r:]]


def checks(M, W):
    """Матрицы проверок по модулям 2 и 13: C_q (n_checks x 26)."""
    out = {}
    for q in (2, 13):
        Y = left_null(M, q)
        Cq = [[sum(y[e] * W[e][l] for e in range(len(W))) % q for l in range(26)] for y in Y]
        Cq = [row for row in Cq]
        out[q] = np.array(Cq, dtype=np.int64).reshape(len(Cq), 26)
    return out


def passing(chk, mat):
    ok = np.ones(mat.shape[0], dtype=bool)
    for q, Cq in chk.items():
        if Cq.shape[0]:
            ok &= ((mat @ Cq.T) % q == 0).all(axis=1)
    return ok


def bits(chk):
    return chk[2].shape[0] * 1.0 + chk[13].shape[0] * 3.7


def build_alphabets(paths):
    words = set()
    with open(paths[0], encoding="utf-8") as f:
        for w in json.load(f)["words"]:
            if w.isalpha() and w.isascii():
                words.add(w.upper())
    with open(paths[1], encoding="utf-8") as f:
        for line in f:
            w = line.strip().upper()
            if w.isalpha() and w.isascii():
                words.add(w)
    for w in ("KRYPTOS", "PALIMPSEST", "ABSCISSA", "BERLIN", "CLOCK", "BERLINCLOCK", "SANBORN",
              "SCHEIDT", "SHADOW", "LANGLEY", "NORTHEAST", "EAST"):
        words.add(w)
    seen = {}

    def add(s, tag):
        if s not in seen:
            seen[s] = tag

    add(AZ, ("AZ", ""))
    add(KA, ("KA", ""))
    for w in sorted(words):
        kw = "".join(dict.fromkeys(w))
        if len(kw) < 2 or not all(ch in ai for ch in kw):
            continue
        rest = [ch for ch in AZ if ch not in kw]
        f1 = kw + "".join(rest)
        add(f1, ("слово+AZ", w))
        add(kw + "".join(reversed(rest)), ("слово+ZA", w))
        add(kw + "".join(ch for ch in KA if ch not in kw), ("слово+KA", w))
        L = len(kw)
        cols = sorted(range(L), key=lambda k: kw[k])
        add("".join(f1[r] for cidx in cols for r in range(cidx, 26, L)), ("столбцы", w))
    alphs = list(seen)
    mat = np.zeros((len(alphs), 26), dtype=np.int64)
    for k, s in enumerate(alphs):
        for idx, ch in enumerate(s):
            mat[k, ai[ch]] = idx
    return alphs, [seen[s] for s in alphs], mat


def main():
    alphs, tags, mat = build_alphabets(sys.argv[1:3])
    K = len(alphs)
    print("алфавитов:", K)
    fam = {}
    for t in tags:
        fam[t[0]] = fam.get(t[0], 0) + 1
    print("по семействам:", fam)

    # ---------- T1: закон чётности ----------
    f1 = {ch: 1 for ch in "BEHIORS"}
    f1.update({ch: 0 for ch in "ACKLNT"})
    g2 = dict(F=0, G=1, K=0, L=1, M=0, N=1, P=1, Q=1, R=0, S=1, T=0, V=0, Y=1, Z=0)
    for name, pat in (("I1 (алфавит текста)", f1), ("I2 (алфавит шифра)", g2)):
        cols = [ai[ch] for ch in pat]
        want = np.array([pat[ch] for ch in pat])
        par = (mat[:, cols] + want) % 2
        ok = (par == par[:, :1]).all(axis=1)
        hit = np.nonzero(ok)[0]
        byf = {}
        for k in hit:
            byf[tags[k][0]] = byf.get(tags[k][0], 0) + 1
        print("\nT1 %s: подходит %d; по семействам %s" % (name, len(hit), byf))
        rows = []
        for k in hit:
            idx = mat[k]
            if name.startswith("I1"):
                key = [(ai[C[i]] - idx[ai[PT[i]]]) % 26 for i in POS]
            else:
                key = [(idx[ai[C[i]]] - ai[PT[i]]) % 26 for i in POS]
            vals = sorted(set(key))
            gaps = [(vals[(t + 1) % len(vals)] - vals[t]) % 26 for t in range(len(vals))]
            span = 26 - max(gaps) if len(vals) > 1 else 0
            sv = int(idx[ai["V"]] - idx[ai["S"]] == 1)
            rows.append((span, tags[k], alphs[k], key, sv))
        rows.sort(key=lambda r: (r[0], r[1]))
        for span, tag, s, key, sv in rows[:12]:
            print("  размах %2d %-9s %-14s %s %s ключ %s" % (span, tag[0], tag[1], s,
                                                            "SV" if sv else "  ", key))
        if name.startswith("I2"):
            svrows = [r for r in rows if r[4]]
            print("  из них с соседними S,V (T,U в слове): %d" % len(svrows))
            for span, tag, s, key, sv in svrows[:25]:
                print("   размах %2d %-9s %-14s %s ключ %s" % (span, tag[0], tag[1], s, key))

    # ---------- T3a: N из семейства, A произвольный ----------
    print("\nT3a: автоключ по тексту, N из семейства, A произвольный, ключ периода 2")
    pidx = {ch: k for k, ch in enumerate(PL)}
    for L in range(1, 13):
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
                    row[pidx[PT[a]]] -= sg          # sg = (-eps)^m
                    M.append(row)
                    W.append(wrow)
            if not M:
                continue
            chk = checks(M, W)
            ok = passing(chk, mat)
            hit = np.nonzero(ok)[0]
            print("  L=%2d eps=%+d: уравнений %2d, проверок %4.1f бит, прошло %d" %
                  (L, eps, len(M), bits(chk), len(hit)))
            for k in hit[:10]:
                print("     ", tags[k], alphs[k])

    # ---------- T3b: A из семейства, N произвольный ----------
    print("\nT3b: автоключ по тексту, A из семейства (текст и ключ), N произвольный")
    cidx = {ch: k for k, ch in enumerate(CL)}
    for L in range(1, 9):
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
            if len(M) < 3:
                continue
            chk = checks(M, W)
            ok = passing(chk, mat)
            hit = np.nonzero(ok)[0]
            print("  L=%d eps=%+d: уравнений %2d, проверок %4.1f бит, прошло %d" %
                  (L, eps, len(M), bits(chk), len(hit)))
            for k in hit[:10]:
                print("     ", tags[k], alphs[k])

    # ---------- T3c: N и B из семейства, A произвольный ----------
    print("\nT3c: автоключ по тексту, N и B из семейства, A произвольный")
    for L in (1, 2):
        use = [i for i in POS if (i - L) in PT]
        byl = {}
        for i in use:
            byl.setdefault(PT[i], []).append(i)
        pairs = []
        for ch, lst in byl.items():
            for a, b in zip(lst, lst[1:]):
                pairs.append((a, b))
        even = [(a, b) for a, b in pairs if (b - a) % 2 == 0]
        odd = [(a, b) for a, b in pairs if (b - a) % 2 == 1]

        def invariants(vals_at):
            cols = []
            for a, b in even:
                cols.append(vals_at(b) - vals_at(a))
            if odd:
                a0, b0 = odd[0]
                s0 = 1 if b0 % 2 else -1
                base = s0 * (vals_at(b0) - vals_at(a0))
                for a, b in odd[1:]:
                    sg = 1 if b % 2 else -1
                    cols.append(sg * (vals_at(b) - vals_at(a)) - base)
            return np.stack(cols, axis=1) % 26

        vN = invariants(lambda i: mat[:, ai[C[i]]])
        vB = invariants(lambda i: mat[:, ai[PT[i - L]]])
        ninv = vN.shape[1]
        pw = 26 ** np.arange(ninv, dtype=np.int64)
        codeN = vN @ pw
        table = {}
        for k, c in enumerate(codeN.tolist()):
            table.setdefault(c, []).append(k)
        nh = 0
        shown = 0
        for eps in (1, -1):
            codeB = ((eps * vB) % 26) @ pw
            for kb, c in enumerate(codeB.tolist()):
                for kn in table.get(c, ()):
                    # проверка взаимной однозначности A
                    idxN, idxB = mat[kn], mat[kb]
                    best = False
                    for dk in range(26):
                        amap = {}
                        good = True
                        for i in use:
                            v = (idxN[ai[C[i]]] - (dk if i % 2 else 0) - eps * idxB[ai[PT[i - L]]]) % 26
                            if amap.setdefault(PT[i], v) != v:
                                good = False
                                break
                        if good and len(set(amap.values())) == len(amap):
                            best = True
                            break
                    if best:
                        nh += 1
                        if shown < 15:
                            shown += 1
                            print("     L=%d eps=%+d N=%s %s | B=%s %s" %
                                  (L, eps, tags[kn], alphs[kn], tags[kb], alphs[kb]))
        print("  L=%d: пар одинаковых букв %d (инвариантов %d, %.1f бит), совпадений %d" %
              (L, len(pairs), ninv, ninv * 4.7, nh))

    # ---------- T4: автоключ по шифртексту ----------
    print("\nT4: автоключ по шифртексту, A произвольный, N из семейства, B = N / AZ / KA")
    byl = {}
    for i in POS:
        byl.setdefault(PT[i], []).append(i)
    pairs = []
    for ch, lst in byl.items():
        for a, b in zip(lst, lst[1:]):
            pairs.append((a, b))
    even = [(a, b) for a, b in pairs if (b - a) % 2 == 0]
    odd = [(a, b) for a, b in pairs if (b - a) % 2 == 1]
    azrow = np.arange(26, dtype=np.int64)[None, :]
    karow = np.array([KA.index(ch) for ch in AZ], dtype=np.int64)[None, :]
    total = 0
    for L in list(range(1, 22)) + list(range(-23, 0)):
        for eps in (1, -1):
            for bname, bm in (("N", mat), ("AZ", azrow), ("KA", karow)):
                def q(i):
                    return mat[:, ai[C[i]]] - eps * bm[:, ai[C[i - L]]]
                ok = np.ones(K, dtype=bool)
                for a, b in even:
                    ok &= ((q(b) - q(a)) % 26 == 0)
                a0, b0 = odd[0]
                base = (1 if b0 % 2 else -1) * (q(b0) - q(a0))
                for a, b in odd[1:]:
                    ok &= (((1 if b % 2 else -1) * (q(b) - q(a)) - base) % 26 == 0)
                hit = np.nonzero(ok)[0]
                total += len(hit)
                for k in hit[:5]:
                    print("     L=%+d eps=%+d B=%s: %s %s" % (L, eps, bname, tags[k], alphs[k]))
    print("  всего совпадений по всем сдвигам: %d (проверок 10 на вариант, 47 бит)" % total)


if __name__ == "__main__":
    main()
