# -*- coding: utf-8 -*-
"""City-name running key (World Clock hypothesis) with keyword-mixed tableaux: 79k alphabets x 45 variants,
fragments forward and backward must segment into city names (k4_cities.segmentable)."""
import io
import string
import sys
from contextlib import redirect_stdout
from multiprocessing import Pool

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"


def work(chunk):
    with redirect_stdout(io.StringIO()):
        import k4_cities as KC
    from kryptos_text import K4
    pos = sorted(KC.CRIB)
    out = []
    for A, name in chunk:
        for pn, PA in (("A", A), ("AZ", AZ), ("KA", KA)):
            for cn, CA in (("A", A), ("AZ", AZ), ("KA", KA)):
                if pn != "A" and cn != "A":
                    continue
                Pi = [PA.index(KC.CRIB[i]) for i in pos]
                Ci = [CA.index(K4[i]) for i in pos]
                for fn in ("Vig", "Beau", "VBeau"):
                    ks = [((c - p) if fn == "Vig" else (c + p) if fn == "Beau" else (p - c)) % 26 for p, c in zip(Pi, Ci)]
                    for nn, N in (("AZ", AZ), ("KA", KA), ("A", A)):
                        s = "".join(N[k] for k in ks)
                        for f in (s[:13], s[13:], s[:13][::-1], s[13:][::-1]):
                            if KC.segmentable(f):
                                out.append((name, pn, cn, fn, nn, f))
    return out


if __name__ == "__main__":
    with redirect_stdout(io.StringIO()):
        import k4_phrase_alph as F
    items = list(F.alphs.items())
    chunks = [items[i::48] for i in range(48)]
    with Pool(14) as pool:
        res = [h for part in pool.map(work, chunks) for h in part]
    print(f"alphabets {len(items):,} x 45 variants x 4 fragment readings: segmentable fragments found: {len(res)}")
    for r in res[:20]:
        print("  ", r)
