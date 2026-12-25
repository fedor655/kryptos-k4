"""Falsifiable predictions: if K4 is a periodic polyalphabetic cipher with p INDEPENDENT alphabets, the cribs force
some further plaintext letters (same cipher letter in the same column). Listed for every period the cribs do not contradict."""
from kdata import *
POS = sorted(KNOWN)
def reveal(p):
    f, g = {}, {}
    for i in POS:
        r = i % p
        if f.setdefault((r, K4[i]), KNOWN[i]) != KNOWN[i] or g.setdefault((r, KNOWN[i]), K4[i]) != K4[i]: return None
    return "".join(KNOWN[i] if i in KNOWN else f.get((i % p, ch), ".") for i, ch in enumerate(K4))
print("period: plaintext skeleton (positions are 1-based in the list that follows)")
for p in range(1, 27):
    s = reveal(p)
    if s is None: continue
    extra = [(i + 1, c) for i, c in enumerate(s) if c != "." and i not in KNOWN]
    print(f"p={p:2d} {s}")
    print(f"      forced letters: {extra}")
print("\nperiod 8, further equalities implied (same cipher letter, same column) among unknown positions (1-based):")
cols = {}
for i, ch in enumerate(K4):
    if i not in KNOWN: cols.setdefault((i % 8, ch), []).append(i + 1)
for (r, ch), v in sorted(cols.items()):
    if len(v) > 1: print(f"   column {r}, cipher {ch}: positions {v} carry the same plaintext letter")
