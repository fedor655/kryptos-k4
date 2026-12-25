# -*- coding: utf-8 -*-
"""'Change the language base' as ALTERNATING base alphabets: the tableau used at position i follows a repeating
pattern (length 1..4) over {AZ, KA, KA>AZ, AZ>KA}; the key is a periodic keyword (period 1..30; key letters as
indices, i.e. any keyword).  Forms Vig/Beau/VarBeau (fixed or also alternating with the pattern).  Exact."""
import itertools
import string

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)
TABLES = [("AZ", AZ, AZ), ("KA", KA, KA), ("KA>AZ", KA, AZ), ("AZ>KA", AZ, KA)]
FORMS = [("Vig", lambda c, p: (c - p) % 26), ("Beau", lambda c, p: (c + p) % 26), ("VBeau", lambda c, p: (p - c) % 26)]
KEY = {(t, f): {i: FORMS[f][1](TABLES[t][2].index(K4[i]), TABLES[t][1].index(CRIB[i])) for i in POS}
       for t in range(4) for f in range(3)}

hits, tested = [], 0
for P in range(1, 5):
    for tpat in itertools.product(range(4), repeat=P):
        if P > 1 and len(set(tpat)) == 1:
            continue
        for fpat in ([(f,) * P for f in range(3)] + ([] if P == 1 else list(itertools.product(range(3), repeat=P)))):
            for off in range(P):
                ks = {i: KEY[(tpat[(i + off) % P], fpat[(i + off) % P])][i] for i in POS}
                for L in range(1, 31):
                    slot, ok, ch = {}, True, 0
                    for i in POS:
                        s = i % L
                        if s in slot:
                            ch += 1
                            if slot[s] != ks[i]:
                                ok = False; break
                        else:
                            slot[s] = ks[i]
                    tested += 1
                    if ok and ch >= 6:
                        hits.append((ch, P, [TABLES[t][0] for t in tpat], [FORMS[f][0] for f in fpat], off, L))
hits.sort(reverse=True)
print(f"settings tested: {tested:,}; consistent with >= 6 checks: {hits[:10] if hits else 'NONE'}")
