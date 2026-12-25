# -*- coding: utf-8 -*-
"""Kryptos K4 - (1) Slidefair-type digraphic ciphers on a 26-letter tableau;
(2) keys that restart at every word of the plaintext.

(1) Slidefair (ACA): per digraph (P1,P2) one key letter k selects a shifted alphabet under the
    straight one; C1 = letter under P1, C2 = letter above P2 (rectangle rule); if P2 sits right
    under P1, both move one step right.  For Vigenere/Variant/Beaufort types this gives a KEY-FREE
    check per crib digraph, then the key per digraph must be periodic.
(2) Word-restart key: the key index resets to 0 at every word start; the crib words are known.
"""
import string

import k4_lfsr as LF

AZ, KA = LF.AZ, LF.KA
K4, CRIB, POS = LF.K4, LF.CRIB, LF.POS


def slidefair(P1, P2, k, kind, A):
    """returns (C1, C2) as indices in alphabet A for one digraph."""
    n = 26
    if kind == "Vig":
        below = lambda x: (x + k) % n          # bottom alphabet position of letter x (in A-index)
        above = lambda y: (y - k) % n
    elif kind == "Var":
        below = lambda x: (x - k) % n
        above = lambda y: (y + k) % n
    else:                                      # Beaufort: bottom alphabet reversed and shifted
        below = lambda x: (k - x) % n
        above = lambda y: (k - y) % n
    if below(P1) == P2:                        # vertical: shift one right
        return (P1 + 1) % n, (P2 + 1) % n
    return below(P1), above(P2)


print("(1) Slidefair-type digraphic (Vigenere/Variant/Beaufort, alphabets AZ and KA, both alignments)")
hits = []
for an, A in (("AZ", AZ), ("KA", KA)):
    for kind in ("Vig", "Var", "Beau"):
        for align in (0, 1):
            pairs = [(i, i + 1) for i in range(align, 96, 2) if i in CRIB and i + 1 in CRIB]
            keys, ok = [], True
            for i, j in pairs:
                P1, P2 = A.index(CRIB[i]), A.index(CRIB[j])
                C1, C2 = A.index(K4[i]), A.index(K4[j])
                cands = [k for k in range(26) if slidefair(P1, P2, k, kind, A) == (C1, C2)]
                if not cands:
                    ok = False
                    break
                keys.append((i // 2, cands))
            if ok:
                hits.append((an, kind, align, keys))
            print(f"   {an} {kind:4s} align {align}: {len(pairs)} crib digraphs -> "
                  f"{'ALL consistent (check key periodicity)' if ok else 'impossible'}")
print("   consistent:", hits or "NONE")

print("\n(2) Key restarting at every word (12 tableau variants, any keyword)")
SEGMENTATIONS = {
    "EAST|NORTH|EAST + BERLIN|CLOCK": [(21, 4), (25, 5), (30, 4), (63, 6), (69, 5)],
    "EAST|NORTHEAST + BERLIN|CLOCK": [(21, 4), (25, 9), (63, 6), (69, 5)],
    "EASTNORTHEAST + BERLIN|CLOCK": [(21, 13), (63, 6), (69, 5)],
    "EAST|NORTH|EAST + BERLINCLOCK": [(21, 4), (25, 5), (30, 4), (63, 11)],
    "EAST|NORTHEAST + BERLINCLOCK": [(21, 4), (25, 9), (63, 11)],
}
for name, words in SEGMENTATIONS.items():
    alive = []
    for vn, ks in LF.VARIANTS:
        kmap = dict(zip(POS, ks))
        seen, ok, checks = {}, True, 0
        for start, L in words:
            for t in range(L):
                v = kmap[start + t]
                if t in seen:
                    checks += 1
                    if seen[t] != v:
                        ok = False
                        break
                else:
                    seen[t] = v
            if not ok:
                break
        if ok:
            alive.append((vn, checks))
    print(f"   {name:32s}: {alive or 'impossible for all 12 variants'}")
