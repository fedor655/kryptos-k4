from baseline import *
from collections import Counter
import random
def ioc(vals):
    c=Counter(vals); n=len(vals)
    return sum(v*(v-1) for v in c.values())/(n*(n-1))
print("model, key IoC (random exp 0.0385, sd~0.0116), distinct values, top counts")
for name,sh in MODELS.items():
    vals=[sh[i] for i in POS]
    c=Counter(vals)
    print(f"{name:22s} {ioc(vals):.4f} distinct={len(c):2d} top={c.most_common(4)}")
# null distribution for max IoC over 12 models with random plaintext at crib positions (keeps ciphertext)
random.seed(1)
import statistics
mx=[]
for t in range(20000):
    best=0
    pt={i:random.choice(STD) for i in POS}
    for pa in (STD,KA):
        for ca in (STD,KA):
            for v in range(3):
                vals=[]
                for i in POS:
                    p=pa.index(pt[i]); c=ca.index(K4[i])
                    vals.append(((c-p),(c+p),(p-c))[v]%26)
                best=max(best,ioc(vals))
    mx.append(best)
mx.sort()
obs=max(ioc([sh[i] for i in POS]) for sh in MODELS.values())
print("observed max IoC",round(obs,4)," null: median",round(statistics.median(mx),4),"95%",round(mx[int(.95*len(mx))],4),"99%",round(mx[int(.99*len(mx))],4),"p=",sum(1 for x in mx if x>=obs)/len(mx))
# same null but with English-like plaintext letters (sample letters from K1-K3 plaintext)
src=K1PT+K2PT.replace('?','')+K3PT
mx=[]
for t in range(20000):
    best=0
    pt={i:random.choice(src) for i in POS}
    for pa in (STD,KA):
        for ca in (STD,KA):
            for v in range(3):
                vals=[]
                for i in POS:
                    p=pa.index(pt[i]); c=ca.index(K4[i])
                    vals.append(((c-p),(c+p),(p-c))[v]%26)
                best=max(best,ioc(vals))
    mx.append(best)
mx.sort()
print("null w/ English letter freq: median",round(statistics.median(mx),4),"95%",round(mx[int(.95*len(mx))],4),"99%",round(mx[int(.99*len(mx))],4),"p=",sum(1 for x in mx if x>=obs)/len(mx))
