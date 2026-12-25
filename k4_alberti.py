# -*- coding: utf-8 -*-
"""Alberti-style cipher disk: one ARBITRARY (mixed) alphabet on one side, AZ or KA on the other,
offset changes at arbitrary moments (piecewise-constant key).  Within a run of constant offset:
   Q2 (mixed cipher disk): b(c) = T^-1(p) + k_run ;   Q1 (mixed plain side): a(p) = T^-1(c) - k_run.
Find the MINIMUM number of offset changes inside the crib zones that makes the cribs consistent
(union-find with potentials + injectivity), and compare with random ciphertexts (same plaintext cribs)."""
import itertools
import random
import string

import k4_q12_arbitrary as Q12
from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = Q12.CRIB
POS = sorted(CRIB)
GAPS = [i for i in POS if i + 1 in CRIB]          # a break can sit after position i (inside a crib zone)


def run_id(breaks):
    rid, r, out = {}, 0, {}
    for i in POS:
        out[i] = r
        if i in breaks or i + 1 not in CRIB:        # always a new run across the unknown middle zone
            r += 1
    return out


def consistent_with(ct, breaks, T, side):
    runs = run_id(breaks)
    E, letters = [], set()
    for i in POS:
        node = ("R", runs[i])
        if side == "Q2":
            u, d = ("L", ct[i]), T.index(CRIB[i])
        else:
            u, d = ("L", CRIB[i]), T.index(ct[i])
        E.append((u, node, d)); letters.add(u)
    return Q12.consistent(E, letters)


def min_breaks(ct, T, side, maxb=12):
    for b in range(0, maxb + 1):
        found = [br for br in itertools.combinations(GAPS, b) if consistent_with(ct, set(br), T, side)]
        if found:
            return b, found
    return None, []


if __name__ == "__main__":
    print(f"{len(GAPS)} possible change points inside the crib zones")
    rnd = random.Random(12)
    for (tn, T), side in itertools.product((("AZ", AZ), ("KA", KA)), ("Q1", "Q2")):
        b, found = min_breaks(K4, T, side)
        nulls = []
        for _ in range(30):
            fake = "".join(rnd.choice(AZ) if i in CRIB else K4[i] for i in range(97))
            nulls.append(min_breaks(fake, T, side)[0])
        print(f"{side} {tn}: K4 needs {b} offset changes inside the cribs ({len(found)} minimal patterns, e.g. after "
              f"{sorted(found[0]) if found else '-'}); random ciphertexts need {sorted(nulls)}")
