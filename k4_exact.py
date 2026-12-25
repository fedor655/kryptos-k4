# -*- coding: utf-8 -*-
"""Exact (no search) exclusions for K4 that hold for ANY unknown alphabet.

1. Quagmire III, Vigenere form  c = A[A^-1(p) + k]  (the K1/K2 system, any alphabet A):
   a self-encrypting crib letter (S->S at 33, K->K at 74) forces k = 0 in its key slot,
   so every other crib letter in that slot must also encrypt to itself.
2. Any periodic system whose per-slot substitution is an INVOLUTION (Beaufort form with
   any alphabet incl. Quagmire III Beaufort, Porta, reciprocal tables): within a key slot
   p->c implies c->p.  Checked as a partial-involution consistency test.
"""
import itertools

K4 = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = sorted(CRIB)
SELF = [i for i in POS if K4[i] == CRIB[i]]
print("self-encrypting crib positions (1-based):", [i + 1 for i in SELF])


def testable(L):
    return len(POS) - len({i % L for i in POS}) > 0


# ---- 1. Quagmire III Vigenere-form
alive_q3v = []
for L in range(1, 61):
    bad = any(K4[j] != CRIB[j] for s in SELF for j in POS if j != s and (j - s) % L == 0)
    if not bad:
        alive_q3v.append(L)
print("\n1. Quagmire III (Vigenere form, ANY alphabet): periods NOT excluded in 1..60:", alive_q3v)
print("   untestable by cribs at all:", [L for L in range(1, 61) if not testable(L)])

# ---- 2. periodic involutory substitution (any alphabets per slot)
alive_inv, unt = [], []
for L in range(1, 61):
    ok, checks = True, 0
    for r in range(L):
        m = {}
        pairs = [(CRIB[i], K4[i]) for i in POS if i % L == r]
        for p, c in pairs:
            for a, b in ((p, c), (c, p)):
                if a in m:
                    checks += 1
                    if m[a] != b:
                        ok = False
                m[a] = b
    if ok:
        (alive_inv if checks else unt).append(L)
print("\n2. Periodic INVOLUTORY substitution (Beaufort-type, any alphabets): periods NOT excluded in 1..60:")
print("  ", alive_inv, "  (+ untestable:", unt, ")")
