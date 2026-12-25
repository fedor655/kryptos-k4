"""All coprime cyclic decimations (K3-style 'take every d-th letter') of sculpture texts, as running keys."""
from math import gcd
from kdata import *
K2PTfix = K2PT.replace("IDBYROWS", "XLAYERTWO")
base = {
 "K1PT": K1PT, "K2PT": K2PT.replace("?", ""), "K2PTq": K2PT, "K2PTfix": K2PTfix.replace("?", ""),
 "K3PT": K3PT, "K3PTq": K3PT + "?", "K3CTq": K3 + "?", "K3CT": K3, "K1CT": K1, "K2CT": K2.replace("?", ""), "K2CTq": K2,
 "K123PT": K1PT + K2PT.replace("?", "") + K3PT, "K123PTfix": K1PT + K2PTfix.replace("?", "") + K3PT,
 "K12PT": K1PT + K2PT.replace("?", ""), "K23PT": K2PT.replace("?", "") + K3PT,
 "ALLCT": ALLCT.replace("?", ""), "ALLCTq": ALLCT, "K123CT": ALLCT[:-97].replace("?", ""), "K123CTq": ALLCT[:-97],
 "K4": K4, "MORSE": "".join(MORSE), "MORSE_E": MORSE_E,
 "TAB26": "".join(r[1:27] for r in TABLEAU[1:-1]), "TAB30": "".join(r[1:31] for r in TABLEAU[1:-1]),
 "TABall": "".join(TABLEAU).replace(" ", "?"),
}
tot = 0
with open("work/sculpt_dec.txt", "w") as f:
    for name, s in base.items():
        n = len(s)
        for d in range(1, n):
            if gcd(d, n) != 1: continue
            t = "".join(s[(i * d) % n] for i in range(n))
            t = t + t[:100]          # cyclic continuation
            f.write(t + "\n"); tot += len(t)
print("letters:", tot)
