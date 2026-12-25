import numpy as np, sys
from kdata import K4
N=97
c=np.frombuffer(K4.encode(),dtype=np.uint8)-65
perms=np.fromfile("work/perms.bin",dtype=np.uint8).reshape(-1,N)
allp=np.concatenate([perms,np.argsort(perms,axis=1).astype(np.uint8)])
M=len(allp); ar=np.arange(M)
def col_ioc(texts,p):
    tot=np.zeros(M)
    for r in range(p):
        col=texts[:,r::p]; n=col.shape[1]
        cnt=np.zeros((M,26),dtype=np.int16)
        for j in range(n): np.add.at(cnt,(ar,col[:,j]),1)
        tot+=(cnt.astype(np.int32)*(cnt-1)).sum(axis=1)/(n*(n-1))
    return tot/p
rng=np.random.default_rng(42)
obs=col_ioc(c[allp],7).max()
mx=[]
for t in range(60):
    s=rng.permutation(c)
    mx.append(col_ioc(s[allp],7).max())
mx=np.array(mx)
print("observed max period-7 col IoC over all structured perms:",round(obs,4))
print("null (random shuffles of K4, same perms): mean max",round(mx.mean(),4),"sd",round(mx.std(),4),"range",round(mx.min(),4),round(mx.max(),4),"frac>=obs",(mx>=obs).mean())
