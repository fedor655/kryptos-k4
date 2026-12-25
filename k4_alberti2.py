# -*- coding: utf-8 -*-
"""Alberti disk, faster: minimal number of offset changes for K4 (printed at once), then for random ciphertexts
only test whether they manage with <= the same number (monotone: more changes = fewer constraints)."""
import itertools
import random
import string
import sys

from k4_alberti import GAPS, consistent_with, CRIB
from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"


def min_b(ct, T, side, cap):
    for b in range(0, cap + 1):
        pats = [br for br in itertools.combinations(GAPS, b) if consistent_with(ct, set(br), T, side)]
        if pats:
            return b, pats
    return None, []


rnd = random.Random(12)
for (tn, T), side in itertools.product((("AZ", AZ), ("KA", KA)), ("Q1", "Q2")):
    b, pats = min_b(K4, T, side, 9)
    print(f"{side} {tn}: K4 needs {b} offset changes inside the cribs; {len(pats)} minimal patterns; "
          f"e.g. changes after {sorted(pats[0]) if pats else '-'}", flush=True)
    if b is None:
        continue
    within = 0
    for _ in range(40):
        fake = "".join(rnd.choice(AZ) if i in CRIB else K4[i] for i in range(97))
        if min_b(fake, T, side, b)[0] is not None:
            within += 1
    print(f"    random ciphertexts that also manage with <= {b} changes: {within}/40", flush=True)
