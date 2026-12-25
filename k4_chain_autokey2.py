# -*- coding: utf-8 -*-
"""Автоключ на расстоянии d ПЛЮС периодический ключ периода L (L делит d):
ключ_i = a*P[i-d] + b*C[i-d] + K[i mod L]. Проверка цепочкой, K[остаток] перебирается (26 значений)."""
import numpy as np, itertools
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPH = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
KN = {s + j: ch for s, w in CRIBS for j, ch in enumerate(w)}
N = len(CT)
A_, B_, K_ = np.meshgrid(np.arange(26), np.arange(26), np.arange(26), indexing="ij")   # (a, b, K)

def run(ct=CT):
    hits = []; tested = 0
    for typ, pa, ca in itertools.product(("vig", "beau", "var"), ("AZ", "KA"), ("AZ", "KA")):
        PA, CA = ALPH[pa], ALPH[ca]
        cidx = [CA.index(ch) for ch in ct]
        for d in range(1, 27):
            for L in [x for x in range(2, d + 1) if d % x == 0]:
                okres = {}                 # остаток -> массив (a, b, K) допустимых
                nchk = {}
                for start in sorted(KN):
                    if start - d in KN: continue
                    r = start % L
                    p = np.full(A_.shape, PA.index(KN[start])); i = start
                    while i + d < N:
                        k = (A_ * p + B_ * cidx[i] + K_) % 26
                        i += d
                        p = (cidx[i] - k) % 26 if typ == "vig" else (k - cidx[i]) % 26 if typ == "beau" else (cidx[i] + k) % 26
                        if i in KN:
                            m = (p == PA.index(KN[i]))
                            okres[r] = m if r not in okres else (okres[r] & m)
                            nchk[r] = nchk.get(r, 0) + 1
                # для каждой пары (a, b): в каждом остатке должен существовать K
                good = np.ones((26, 26), bool); extra = 0
                for r, m in okres.items():
                    good &= m.any(axis=2); extra += nchk[r] - 1
                tested += 1
                if extra >= 4 and good.any():
                    for a, b in zip(*np.nonzero(good)):
                        hits.append((typ, pa, ca, d, L, int(a), int(b), extra))
    return hits, tested

if __name__ == "__main__":
    hits, tested = run()
    print("конфигураций (таблица, d, L):", tested, "| совместимых с >= 4 избыточными проверками:", len(hits))
    for h in hits[:30]: print("  ", h)
    # случайный уровень
    import random
    rnd = random.Random(5); tot = 0
    for _ in range(5):
        s = list(CT); rnd.shuffle(s); tot += len(run("".join(s))[0])
    print("у перемешанных шифртекстов в среднем совместимых:", tot / 5)
    # контроль: d = 14, L = 7, Виженер AZ, a = 1, b = 0
    pt = ("THISISACONTROLTEXTFORPEASTNORTHEASTANDSOMEMOREWORDSTOFILLUPTHEBERLINCLOCKLINEWITHLETTERSUNTILTHEENDX")[:97]
    pt = pt[:21] + "EASTNORTHEAST" + pt[34:63] + "BERLINCLOCK" + pt[74:]
    key = "KRYPTOS"; prim = "PALIMPSESTABCD"
    ct = "".join(AZ[(AZ.index(pt[i]) + AZ.index(key[i % 7]) + (AZ.index(prim[i]) if i < 14 else AZ.index(pt[i - 14]))) % 26] for i in range(97))
    h, _ = run(ct)
    print("контроль (d=14, L=7):", [x for x in h if x[:7] == ("vig", "AZ", "AZ", 14, 7, 1, 0)])
