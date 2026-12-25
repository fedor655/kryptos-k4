# -*- coding: utf-8 -*-
"""Автоключ с обратной связью на расстоянии d, проверка ЦЕПОЧКОЙ через неизвестную середину:
ключ_i = a*P[i-d] + b*C[i-d] + e (mod 26), 12 таблиц, d = 1..52, все (a, b, e).
Зная открытый текст на 22-34, считаем его на 22+d.., 22+2d.. и сверяем с BERLINCLOCK."""
import numpy as np, itertools
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPH = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
KN = {s + j: ch for s, w in CRIBS for j, ch in enumerate(w)}
a_, b_, e_ = np.meshgrid(np.arange(26), np.arange(26), np.arange(26), indexing="ij")
a_, b_, e_ = a_.ravel(), b_.ravel(), e_.ravel()
N = len(CT)

def run(ct=CT, kn=KN, verbose=True):
    hits = []
    for typ, pa, ca in itertools.product(("vig", "beau", "var"), ("AZ", "KA"), ("AZ", "KA")):
        PA, CA = ALPH[pa], ALPH[ca]
        cidx = np.array([CA.index(ch) for ch in ct])
        for d in range(1, 53):
            ok = np.ones(a_.size, bool); checks = 0
            for start in sorted(kn):
                if start - d in kn:           # не начало цепочки
                    continue
                p = np.full(a_.size, PA.index(kn[start])); i = start
                while i + d < N:
                    k = (a_ * p + b_ * cidx[i] + e_) % 26
                    i += d
                    if typ == "vig":   p = (cidx[i] - k) % 26
                    elif typ == "beau": p = (k - cidx[i]) % 26
                    else:               p = (cidx[i] + k) % 26
                    if i in kn:
                        ok &= (p == PA.index(kn[i])); checks += 1
            n = int(ok.sum())
            if checks >= 4 and n:
                for j in np.nonzero(ok)[0][:5]:
                    hits.append((typ, pa, ca, d, int(a_[j]), int(b_[j]), int(e_[j]), checks))
    return hits

def decode(typ, pa, ca, d, a, b, e):
    PA, CA = ALPH[pa], ALPH[ca]; cidx = [CA.index(ch) for ch in CT]
    out = ["."] * N
    for i, ch in KN.items(): out[i] = ch
    changed = True
    while changed:
        changed = False
        for i in range(N - d):
            if out[i] != "." and out[i + d] == ".":
                k = (a * PA.index(out[i]) + b * cidx[i] + e) % 26
                j = i + d
                p = (cidx[j] - k) % 26 if typ == "vig" else (k - cidx[j]) % 26 if typ == "beau" else (cidx[j] + k) % 26
                out[j] = PA[p]; changed = True
    return "".join(out)

if __name__ == "__main__":
    # сколько проверок даёт каждое расстояние
    cnt = {}
    for d in range(1, 53):
        c = 0
        for start in sorted(KN):
            if start - d in KN: continue
            i = start
            while i + d < N:
                i += d
                if i in KN: c += 1
        cnt[d] = c
    print("число проверок по расстояниям:", {d: c for d, c in cnt.items()})
    hits = run()
    print("совместимых (>= 4 проверок):", len(hits))
    for h in hits[:40]:
        print("  ", h, decode(*h[:7]))
    # контроль: подложенный автоключ по открытому тексту, d = 21, Виженер AZ
    pt = ("THISISACONTROLTEXTFORPEASTNORTHEASTANDSOMEMOREWORDSTOFILLUPTHEBERLINCLOCKLINEWITHLETTERSUNTILTHEENDX")[:97]
    pt = pt[:21] + "EASTNORTHEAST" + pt[34:63] + "BERLINCLOCK" + pt[74:]
    key = "KRYPTOSKRYPTOSKRYPTOS"
    ct = "".join(AZ[(AZ.index(pt[i]) + (AZ.index(key[i]) if i < 21 else AZ.index(pt[i - 21]))) % 26] for i in range(97))
    h = run(ct, KN)
    print("контроль (подложен автоключ d=21):", [x for x in h if x[3] == 21 and x[0] == "vig" and x[1] == x[2] == "AZ"][:2])
