"""Validation of the hash-join test (q4dict.py): plant a Quagmire IV with PALIMPSEST plaintext alphabet, reversed-fill
ABSCISSA cipher alphabet and a random period-8 key at K4's crib positions; the test must find it at period 8 only."""
import random
from kdata import *
src = open("q4dict.py").read()
random.seed(9)
def mixed(w, rev=False):
    seen = []
    for ch in w:
        if ch not in seen: seen.append(ch)
    rest = [c for c in STD if c not in seen]
    return "".join(seen + (rest[::-1] if rev else rest))
pa = mixed("PALIMPSEST"); ca = mixed("ABSCISSA", True); key = [random.randrange(26) for _ in range(8)]
fake = list(K4)
for i, ch in KNOWN.items(): fake[i] = ca[(pa.index(ch) + key[i % 8]) % 26]
src = src.replace("from kdata import *", "from kdata import *\nK4=%r" % "".join(fake)).replace("for p in range(1, 17):", "for p in (7, 8, 9):")
exec(compile(src, "q4dict_planted", "exec"))
