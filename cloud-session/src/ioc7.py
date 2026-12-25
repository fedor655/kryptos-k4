import numpy as np
from kdata import K4
N=97
c=np.frombuffer(K4.encode(),dtype=np.uint8)-65
perms=np.fromfile("work/perms.bin",dtype=np.uint8).reshape(-1,N)
allp=np.concatenate([perms,np.argsort(perms,axis=1).astype(np.uint8)])
bounds=[("decimation",9312),("railfence",2254),("routes",44193),("k3style",8436),("wseg",713)]
def fam(i):
    inv=i>=len(perms); j=i%len(perms); s=0
    for n,k in bounds:
        if j<s+k: return f"{n}#{j-s}{'(inv)' if inv else ''}"
        s+=k
def ioc_cols(t,p):
    tot=0
    for r in range(p):
        col=t[r::p]; n=len(col); cnt=np.bincount(col,minlength=26); tot+=(cnt*(cnt-1)).sum()/(n*(n-1))
    return tot/p
print("identity K4 column IoC by period:", {p: round(ioc_cols(c,p),4) for p in range(1,15)})
vals=np.array([ioc_cols(c[pi],7) for pi in allp])
top=np.argsort(-vals)[:25]
from collections import Counter
print(Counter(fam(i).split('#')[0] for i in np.where(vals>0.0667)[0]))
for i in top[:12]:
    pi=allp[i]; t="".join(chr(65+x) for x in c[pi])
    # how far from identity mod 7?  fraction of positions where pi[j] ≡ j + const (mod 7)
    d=Counter((int(pi[j])-j)%7 for j in range(N)).most_common(1)[0]
    print(round(vals[i],4), fam(i), "mod7-shift-consistency", d, t[:40])
