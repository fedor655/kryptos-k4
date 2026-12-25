# -*- coding: utf-8 -*-
"""Kryptos K4 - Scheidt's 'mask' as a keyword monoalphabetic substitution placed BEFORE and/or AFTER
a K1/K2-style tableau cipher with a periodic key (Vigenere or Beaufort form, tableau AZ or KA).

The whole system is a Quagmire with composite alphabets:
  mask before:  P-position(x) = T.index(M(x)),   M(x) = A_w[AZ.index(x)]  or its inverse
  mask after:   C-position(y) = T.index(M^-1(y))
Every P-role candidate is matched against every C-role candidate by signature hashing (exact, any
period 1..23)."""
import string
from collections import defaultdict

from k4_q4_dict import AZ, KA, K4, CRIB, POS, keyed, vocabulary

words = vocabulary()
kw = list(dict.fromkeys(keyed(w) for w in words))
P_ROLE, C_ROLE = {}, {}


def add(table, name, posmap):
    key = tuple(posmap[ch] for ch in AZ)
    table.setdefault(key, (name, posmap))


for T, tn in ((AZ, "AZ"), (KA, "KA")):
    add(P_ROLE, tn, {ch: T.index(ch) for ch in AZ})
    add(C_ROLE, tn, {ch: T.index(ch) for ch in AZ})
    for A in kw:
        fwd = {AZ[i]: A[i] for i in range(26)}            # mask x -> A_w[AZ.index(x)]
        inv = {A[i]: AZ[i] for i in range(26)}            # inverse mask
        add(P_ROLE, f"mask({A[:8]})->{tn}", {x: T.index(fwd[x]) for x in AZ})
        add(P_ROLE, f"mask^-1({A[:8]})->{tn}", {x: T.index(inv[x]) for x in AZ})
        add(C_ROLE, f"{tn}->mask({A[:8]})", {y: T.index(inv[y]) for y in AZ})
        add(C_ROLE, f"{tn}->mask^-1({A[:8]})", {y: T.index(fwd[y]) for y in AZ})
        add(P_ROLE, f"kw({A[:8]})", {ch: A.index(ch) for ch in AZ})
        add(C_ROLE, f"kw({A[:8]})", {ch: A.index(ch) for ch in AZ})
P_LIST, C_LIST = list(P_ROLE.values()), list(C_ROLE.values())
print(f"P-role alphabets: {len(P_LIST):,}   C-role alphabets: {len(C_LIST):,}")

if __name__ == "__main__":
    hits = []
    for p in range(1, 24):
        first, pairs = {}, []
        for k, i in enumerate(POS):
            r = i % p
            if r in first:
                pairs.append((POS[first[r]], i))
            else:
                first[r] = k
        if len(pairs) < 6:
            continue
        for form, sgn in (("Vig", 1), ("Beau", -1)):
            table = defaultdict(list)
            for n, (name, pm) in enumerate(P_LIST):
                table[tuple((sgn * (pm[CRIB[i]] - pm[CRIB[j]])) % 26 for i, j in pairs)].append(n)
            for name, cm in C_LIST:
                sig = tuple((cm[K4[i]] - cm[K4[j]]) % 26 for i, j in pairs)
                for m in table.get(sig, ()):
                    hits.append((p, form, len(pairs), P_LIST[m][0], name))
        print(f"period {p:2d} ({len(pairs)} checks): cumulative hits {len(hits)}", flush=True)
    print("\nconsistent systems:", hits[:20] if hits else "NONE")
