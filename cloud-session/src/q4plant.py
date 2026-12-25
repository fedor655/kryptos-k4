"""Create a planted Quagmire IV instance with period p whose crib structure mimics K4 (14 distinct crib cipher letters)."""
import random, sys
from kdata import *
from q4plan import plan
import q4lin
p, seed, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
random.seed(seed)
txt = open("work/txt_gutenberg_chesterton-thursday.txt.letters").read() + open("work/txt_gutenberg_melville-moby_dick.txt.letters").read()
while True:
    st = random.randrange(1000, len(txt) - 200)
    PT = list(txt[st:st + 97])
    for s_, w in CRIBS.items(): PT[s_:s_ + len(w)] = list(w)
    PT = "".join(PT)
    pa = list(STD); ca = list(STD); random.shuffle(pa); random.shuffle(ca)
    sh = [random.randrange(26) for _ in range(p)]
    CT = "".join(ca[(pa.index(c) + sh[i % p]) % 26] for i, c in enumerate(PT))
    if len(set(CT)) != 26: continue
    if len({CT[i] for i in KNOWN}) == 14:
        try: L, nb = q4lin.export(out + ".lin", CT, p, CRIBS)
        except SystemExit: continue
        break
open(out + ".truth", "w").write(PT + "\n" + CT + "\n")
print("planted period", p, "seed", seed, "linear parameters", L); print("PT", PT)
