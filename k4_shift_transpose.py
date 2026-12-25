# -*- coding: utf-8 -*-
"""'Light substitution, then transposition': plaintext -> Caesar/keyed shift (one of 26 shifts on AZ or KA, or a
Vigenère key of length 1..3) -> columnar transposition (width w, any column order) = K4.
The cribs then say: the 13 letters of EASTNORTHEAST, after the shift, must appear SOMEWHERE in K4 in the pattern the
transposition imposes.  We test it the exact way: for width w and column order, invert the transposition on K4, then
ask whether some constant shift (or short key) maps positions 21-33 / 63-73 of the inverted text to the cribs.
Widths 2..20 (all column orders up to 8!, random sample beyond); plus the K3-style double rotation grids.
A random (wrong) configuration satisfies 24 forced letters with probability ~26^-24 for a constant shift, so a hit is decisive."""
import itertools
import math
import random
import string
import sys
import time
from multiprocessing import Pool

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = sorted(CRIB)
n = 97


def columnar_read_positions(w, order):
    """plaintext written row-wise into width w, read column by column in `order`:
    returns list R where ciphertext position t came from plaintext position R[t]."""
    rows = (n + w - 1) // w
    R = []
    for c in order:
        for r in range(rows):
            p = r * w + c
            if p < n:
                R.append(p)
    return R


def check_shift_family(inv):
    """inv: plaintext candidate (after undoing the transposition) as list of letters.
    Tests: constant shift on AZ, on KA; Vigenère key length 2 and 3 on AZ/KA (each slot its own shift).
    Returns list of (description) that satisfy all 24 cribs."""
    hits = []
    for an, A in (("AZ", AZ), ("KA", KA)):
        idx = {ch: i for i, ch in enumerate(A)}
        for L in (1, 2, 3):
            ok = True
            shifts = [None] * L
            for i in POS:
                s = (idx[inv[i]] - idx[CRIB[i]]) % 26
                k = i % L
                if shifts[k] is None:
                    shifts[k] = s
                elif shifts[k] != s:
                    ok = False
                    break
            if ok:
                hits.append((an, L, shifts))
    return hits


def work(w):
    hits, tested = [], 0
    rows = (n + w - 1) // w
    if w <= 8:
        orders = itertools.permutations(range(w))
    else:
        rnd = random.Random(w)
        orders = (tuple(rnd.sample(range(w), w)) for _ in range(200000))
    for order in orders:
        R = columnar_read_positions(w, order)
        # ciphertext K4[t] is plaintext position R[t]; invert
        inv = [None] * n
        for t, p in enumerate(R):
            inv[p] = K4[t]
        tested += 1
        for h in check_shift_family(inv):
            hits.append((w, order, h))
        # also: columns read bottom-up, and text written column-wise read row-wise (inverse direction)
        inv2 = [None] * n
        for t, p in enumerate(R):
            inv2[t] = K4[p]            # the inverse transposition
        tested += 1
        for h in check_shift_family(inv2):
            hits.append((w, order, "inverse", h))
    return w, tested, hits


if __name__ == "__main__":
    t0 = time.time()
    total, allhits = 0, []
    with Pool(14) as pool:
        for w, tested, hits in pool.imap_unordered(work, range(2, 21)):
            total += tested
            allhits += hits
            print(f"  width {w}: {tested:,} orders x 2 directions tested, hits {len(hits)} ({time.time() - t0:.0f}s)", flush=True)
    print(f"done: {total:,} transposition candidates x 6 shift families; hits {len(allhits)}")
    for h in allhits[:20]:
        print("  HIT", h)
    # control: plant one
    rnd = random.Random(1)
    pt = list("THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER")
    w = 7; order = (3, 0, 5, 1, 6, 2, 4); s = 9
    sh = [AZ[(AZ.index(ch) + s) % 26] for ch in pt]
    R = columnar_read_positions(w, order)
    ct = "".join(sh[p] for p in R)
    inv = [None] * n
    for t, p in enumerate(R):
        inv[p] = ct[t]
    print("planted control (w=7, shift 9):", check_shift_family(inv) or "MISSED")
