# -*- coding: utf-8 -*-
"""Progressive keyword + ONE hidden (hand-made) alphabet, exact.  The key letter at position j is the keyword letter
w[(j+phase) mod L] moved s places further along the KEY alphabet for every completed pass of the keyword:
    K(k_j) = K(w[(j+phase) mod L]) + s * floor((j+phase) / L)          (s = 1..25)
Thematic keys only (sculpture words, clue words, names, places).
usage: python k4_kwprog_hidden.py [workers]"""
import os
import sys
import time
from multiprocessing import Pool

import k4_rk_hidden_exact as X
import k4_kw_hidden as KW

SIGNS = X.SIGNS


def equations_prog(word, ph, s, layout, form):
    cC, cP, cK = SIGNS[form]
    L = len(word)
    letters, rows = [], []
    for j in X.POS:
        k = word[(j + ph) % L]
        step = s * ((j + ph) // L)
        coef, const = {}, 0
        for role, ch, sgn in (("P", X.CRIB[j], cP), ("C", X.K4[j], cC), ("K", k, cK)):
            al = layout["PCK".index(role)]
            if al == "A":
                coef[ch] = coef.get(ch, 0) + sgn
            else:
                const += sgn * X.FIX[al][ch]
            if role == "K":
                const += sgn * step                  # progression happens in the key alphabet's index space
        for ch in coef:
            if ch not in letters:
                letters.append(ch)
        rows.append((coef, -const))
    return [([r[0].get(ch, 0) for ch in letters], r[1]) for r in rows], len(letters), letters


def work(chunk):
    out, n = [], 0
    for w in chunk:
        for ph in range(len(w)):
            for s in range(1, 26):
                for lay in X.LAYOUTS:
                    for form in ("Vig", "Beau", "VBeau"):
                        rows, nv, letters = equations_prog(w, ph, s, lay, form)
                        n += 1
                        r = X.injective_solution(rows, nv)
                        if r is not None:
                            out.append((w, ph, s, lay, form, r if r == "undetermined" else "ok"))
    return n, out


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 15
    surface = []
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vocab_surface.txt")
    if os.path.exists(p):
        surface = ["".join(ch for ch in line.split()[0].upper() if "A" <= ch <= "Z") for line in open(p, encoding="utf-8") if line.split()]
    extra = [w for w in KW.keys() if len(w) <= 25 and (w in surface or not w.islower())]
    base = sorted(set(surface) | {w for w in ["EASTNORTHEAST", "BERLINCLOCK", "VIRTUALLYINVISIBLE", "SHADOWFORCES", "LUCIDMEMORY",
                                              "TISYOURPOSITION", "DIGETALINTERPRETATIU", "LAYERTWO", "IDBYROWS", "PALIMPSEST",
                                              "ABSCISSA", "KRYPTOS", "WONDERFULTHINGS", "HOWARDCARTER", "TUTANKHAMEN", "WELTZEITUHR",
                                              "ALEXANDERPLATZ", "BERLINWALL", "WORLDCLOCK", "EGYPT", "JIMSANBORN", "EDSCHEIDT",
                                              "WILLIAMWEBSTER", "LODESTONE", "COMPASSROSE", "IQLUSION", "UNDERGRUUND", "DESPARATLY",
                                              "MASKING", "MATRIX", "SHADOW", "ILLUSION", "LANGLEY", "INVISIBLE", "NORTHEAST"]})
    base = [w for w in base if 3 <= len(w) <= 25]
    print(f"{len(base)} thematic keys; tests = {sum(len(w) for w in base) * 25 * 33:,}", flush=True)
    t0 = time.time()
    chunks = [base[i::workers * 4] for i in range(workers * 4)]
    total, hits = 0, []
    with Pool(workers) as pool:
        for n, out in pool.imap_unordered(work, chunks):
            total += n
            hits += out
    print(f"done: {total:,} tests in {time.time() - t0:.0f}s; hits {len(hits)}")
    for h in hits[:40]:
        print("  HIT", h)
