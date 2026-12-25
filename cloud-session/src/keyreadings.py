"""Could the implied key be English text under some simple relabelling? 12 tableau models x 2 index alphabets x 26 Caesar shifts x sign."""
from baseline import *
from score import qscore
res = []
for name, sh in MODELS.items():
    for an, al in ALPHAS.items():
        for s in range(26):
            for mult in (1, -1):
                k1 = "".join(al[(mult * sh[i] + s) % 26] for i in range(21, 34)); k2 = "".join(al[(mult * sh[i] + s) % 26] for i in range(63, 74))
                res.append(((qscore(k1) * 10 + qscore(k2) * 8) / 18, name, an, s, mult, k1, k2))
res.sort(reverse=True)
print("best readings (English text scores about -4.3 per quadgram, random letters about -7.5):")
for r in res[:8]: print(round(r[0], 2), r[1:])
