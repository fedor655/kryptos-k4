# -*- coding: utf-8 -*-
"""K1/K2-style system with a DIFFERENT, hand-made coding chart: repeating keyword (any word or thematic phrase as
the key, every phase) + ONE hidden arbitrary alphabet in a Quagmire-style table (11 layouts x Vig/Beau/VBeau).
Exact: k4_rk_hidden_exact.equations / injective_solution (linear algebra mod 2 and 13 + injectivity).
At the periods the 24 clue letters cannot settle on their own (13, 16, 19, 20, 23, 24, 26, >26) a KNOWN key word
makes the system decidable.
usage: python k4_kw_hidden.py [minlen] [maxlen] [workers]"""
import itertools
import os
import sys
import time
from multiprocessing import Pool

import k4_rk_hidden_exact as X

HERE = os.path.dirname(os.path.abspath(__file__))


def keys():
    words = set()
    for fn in ("vocab_wiki.txt", "vocab.txt", "vocab_surface.txt"):
        p = os.path.join(HERE, fn)
        if os.path.exists(p):
            for line in open(p, encoding="utf-8", errors="ignore"):
                w = "".join(ch for ch in line.split()[0].upper() if "A" <= ch <= "Z") if line.split() else ""
                if w:
                    words.add(w)
    surface = []
    p = os.path.join(HERE, "vocab_surface.txt")
    if os.path.exists(p):
        surface = ["".join(ch for ch in line.split()[0].upper() if "A" <= ch <= "Z") for line in open(p, encoding="utf-8") if line.split()]
    extra = ["EASTNORTHEAST", "BERLINCLOCK", "VIRTUALLYINVISIBLE", "SHADOWFORCES", "LUCIDMEMORY", "TISYOURPOSITION",
             "DIGETALINTERPRETATIU", "DIGITALINTERPRETATION", "LAYERTWO", "IDBYROWS", "PALIMPSEST", "ABSCISSA", "KRYPTOS",
             "WONDERFULTHINGS", "YESWONDERFULTHINGS", "CANYOUSEEANYTHING", "HOWARDCARTER", "TUTANKHAMEN", "TUTANKHAMUN",
             "WELTZEITUHR", "ALEXANDERPLATZ", "BERLINWALL", "THEBERLINWALL", "WORLDCLOCK", "THEWORLDCLOCK", "NINETEENEIGHTYSIX",
             "NINETEENEIGHTYNINE", "EGYPT", "DELIVERINGAMESSAGE", "JIMSANBORN", "EDSCHEIDT", "EDWARDSCHEIDT", "WILLIAMWEBSTER",
             "CENTRALINTELLIGENCEAGENCY", "LANGLEYVIRGINIA", "PETRIFIEDWOOD", "LODESTONE", "COMPASSROSE", "MAGNETICFIELD",
             "THEEARTHSMAGNETICFIELD", "BURIEDOUTTHERESOMEWHERE", "ONLYWW", "THISWASHISLASTMESSAGE", "IQLUSION", "UNDERGRUUND",
             "DESPARATLY", "MASKING", "MATRIX", "SHADOW", "ILLUSION", "NUANCEOFIQLUSION", "BETWEENSUBTLESHADING"]
    words.update(extra)
    # thematic two-word phrases
    for a, b in itertools.product(surface + extra[:20], repeat=2):
        if a != b:
            words.add(a + b)
    return sorted(words)


def work(chunk):
    out = []
    n = 0
    for w in chunk:
        L = len(w)
        for ph in range(L):
            kl = {j: w[(j + ph) % L] for j in X.POS}
            for lay in X.LAYOUTS:
                for form in ("Vig", "Beau", "VBeau"):
                    rows, nv, letters = X.equations(kl, lay, form)
                    n += 1
                    r = X.injective_solution(rows, nv)
                    if r is not None:
                        out.append((w, ph, lay, form, r if r == "undetermined" else "".join(sorted(letters, key=lambda L_: r[letters.index(L_)]))))
    return n, out


if __name__ == "__main__":
    lo = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    hi = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 15
    ks = [w for w in keys() if lo <= len(w) <= hi]
    print(f"{len(ks):,} key words/phrases of length {lo}-{hi}; {sum(len(w) for w in ks):,} (key, phase) pairs x 33", flush=True)
    t0 = time.time()
    chunks = [ks[i::workers * 8] for i in range(workers * 8)]
    total, hits = 0, []
    with Pool(workers) as pool:
        for k, (n, out) in enumerate(pool.imap_unordered(work, chunks)):
            total += n
            hits += out
            if k % 16 == 0:
                print(f"  {k + 1}/{len(chunks)} chunks, {total:,} tests, hits so far {len(hits)} ({time.time() - t0:.0f}s)", flush=True)
    print(f"done: {total:,} tests in {time.time() - t0:.0f}s; hits {len(hits)}")
    for h in hits[:40]:
        print("  HIT", h)
