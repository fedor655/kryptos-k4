# -*- coding: utf-8 -*-
"""Kryptos K4 - Scheidt: 'I used a bit of stego when designing the fourth part'.
If nulls (stego letters) sit between the two cribs, the key index of BERLINCLOCK is shifted by an
UNKNOWN amount delta.  For a periodic key only delta mod p matters, so every shift is tested:
periodic Vigenere/Beaufort/VarBeaufort (AZ, KA, mixed) and periodic substitution with ANY alphabets."""
import itertools
import k4_lfsr as LF

K4, CRIB, POS, VARIANTS = LF.K4, LF.CRIB, LF.POS, LF.VARIANTS
C1 = [i for i in POS if i < 40]
C2 = [i for i in POS if i > 40]

hits = []
for p in range(1, 27):
    for d in range(p):
        idx = {i: i for i in C1}
        idx.update({j: j + d for j in C2})
        checks = 24 - len({v % p for v in idx.values()})
        if checks < 5:
            continue
        for k, (vn, ks) in enumerate(VARIANTS):
            seen, ok = {}, True
            for j, i in enumerate(POS):
                if seen.setdefault(idx[i] % p, ks[j]) != ks[j]:
                    ok = False
                    break
            if ok:
                hits.append(("tableau", vn, p, d, checks))
        # any alphabets: within a key slot, equal plain <=> equal cipher
        ok, ch = True, 0
        for a, b in itertools.combinations(POS, 2):
            if (idx[a] - idx[b]) % p:
                continue
            sp, sc = CRIB[a] == CRIB[b], K4[a] == K4[b]
            if sp or sc:
                ch += 1
                ok &= sp == sc
        if ok and ch >= 4:
            hits.append(("any alphabets", "-", p, d, ch))
print("periodic key + unknown number of nulls between the cribs (all shifts):")
print("  consistent:", hits or "NONE")
