# -*- coding: utf-8 -*-
"""Доразбор T3d (сдвиги 4 и 5): цепочная расшифровка вокруг подсказок.

Модель: A(p_i) = N(c_i) - k[i mod 2] - eps*B(p_{i-L}); N из семейства, B = N / AZ / KA, A произвольный.
Назад от подсказки буквы восстанавливаются точно (B известен целиком), вперёд - если значение A
совпало с одной из 13 известных букв.

Запуск: python -I k4_autokey_kw4.py words_text8.json vocab_surface.txt
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from k4_autokey_kw import (CT, AZ, KA, PT, POS, C, ai, build_alphabets)

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    alphs, tags, mat = build_alphabets(sys.argv[1:3])
    K = mat.shape[0]
    QG = np.fromfile(os.path.join(HERE, "quadgrams_big.f32"), dtype=np.float32)
    azrow = np.arange(26, dtype=np.int64)[None, :]
    karow = np.array([KA.index(ch) for ch in AZ], dtype=np.int64)[None, :]
    out = []
    for L in (4, 5):
        use = [i for i in POS if (i - L) in PT]
        byl = {}
        for i in use:
            byl.setdefault(PT[i], []).append(i)
        pairs = [(a, b) for lst in byl.values() for a, b in zip(lst, lst[1:])]
        even = [(a, b) for a, b in pairs if (b - a) % 2 == 0]
        odd = [(a, b) for a, b in pairs if (b - a) % 2 == 1]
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
                for k in np.nonzero(ok)[0]:
                    idxN = [int(x) for x in mat[k]]
                    idxB = idxN if bname == "N" else [int(x) for x in bm[0]]
                    invB = {v: ch for ch, v in zip(AZ, idxB)}
                    for dk in range(26):
                        amap = {}
                        good = True
                        for i in use:
                            v = (idxN[ai[C[i]]] - (dk if i % 2 else 0) - eps * idxB[ai[PT[i - L]]]) % 26
                            if amap.setdefault(PT[i], v) != v:
                                good = False
                                break
                        if not (good and len(set(amap.values())) == len(amap)):
                            continue
                        # буквы подсказок, не попавшие в use, получают A только если уже есть в amap
                        inv = {v: ch for ch, v in amap.items()}
                        txt = {i: PT[i] for i in POS}
                        changed = True
                        while changed:
                            changed = False
                            for t in range(1, 98):
                                # вперёд
                                if t not in txt and (t - L) in txt:
                                    v = (idxN[ai[C[t]]] - (dk if t % 2 else 0) - eps * idxB[ai[txt[t - L]]]) % 26
                                    if v in inv:
                                        txt[t] = inv[v]
                                        changed = True
                                # назад
                                if t in txt and (t - L) >= 1 and (t - L) not in txt and txt[t] in amap:
                                    bv = (eps * (idxN[ai[C[t]]] - (dk if t % 2 else 0) - amap[txt[t]])) % 26
                                    txt[t - L] = invB[bv]
                                    changed = True
                        s = "".join(txt.get(i, ".") for i in range(1, 98))
                        tot, n = 0.0, 0
                        for i in range(94):
                            w = s[i:i + 4]
                            if "." in w or all((i + 1 + d) in PT for d in range(4)):
                                continue
                            a, b, c_, d_ = (ai[ch] for ch in w)
                            tot += float(QG[((a * 26 + b) * 26 + c_) * 26 + d_])
                            n += 1
                        extra = sum(1 for i in txt if i not in PT)
                        out.append(((tot / n) if n else -99.0, n, extra, L, eps, bname, tags[k], s))
    out.sort(key=lambda r: -r[0])
    print("кандидатов:", len(out))
    for sc, n, extra, L, eps, bname, tag, s in out[:14]:
        print("%6.2f (%2d четв., +%2d букв) L=%d eps=%+d B=%-2s %-9s %-13s %s" %
              (sc, n, extra, L, eps, bname, tag[0], tag[1], s))
    few = [r for r in out if r[1] < 4]
    print("с менее чем 4 четвёрками:", len(few))


if __name__ == "__main__":
    main()
