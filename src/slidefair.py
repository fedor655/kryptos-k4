"""Slidefair-type digraphic rules on a tableau (first letter +k, second letter -k, and relatives)."""
from kdata import *
for an, al in (("STD", STD), ("KA", KA)):
    for par in (0, 1):
        for rule in ("c1=p1+k,c2=p2-k", "c1=p2+k,c2=p1-k", "c1=p1+k,c2=p2+k", "c1=k-p1,c2=k-p2"):
            ok = tot = 0
            for i in range(par, 96, 2):
                if i in KNOWN and i + 1 in KNOWN:
                    p1, p2, c1, c2 = [al.index(x) for x in (KNOWN[i], KNOWN[i + 1], K4[i], K4[i + 1])]; tot += 1
                    ka, kb = {"c1=p1+k,c2=p2-k": ((c1 - p1) % 26, (p2 - c2) % 26), "c1=p2+k,c2=p1-k": ((c1 - p2) % 26, (p1 - c2) % 26),
                              "c1=p1+k,c2=p2+k": ((c1 - p1) % 26, (c2 - p2) % 26), "c1=k-p1,c2=k-p2": ((c1 + p1) % 26, (c2 + p2) % 26)}[rule]
                    ok += ka == kb
            print(f"{an} pairs starting at parity {par}, rule {rule:16s}: pairs with one consistent key letter {ok}/{tot}")
