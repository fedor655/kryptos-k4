import itertools, numpy as np
from baseline import *
from score import qscore
def run(n, pa, ca, phase):
    blocks=[]
    for b in range(-1, 97//n+1):
        idx=[b*n+phase+t for t in range(n)]
        if all(0<=i<97 and i in KNOWN for i in idx): blocks.append(idx)
    Y=np.array([[pa.index(KNOWN[i]) for i in blk] for blk in blocks])   # plaintext
    X=np.array([[ca.index(K4[i]) for i in blk] for blk in blocks])      # cipher
    cand=np.array(list(itertools.product(range(26), repeat=n)))
    res=(cand@X.T)%26
    rows=[cand[np.all(res==Y[:,r],axis=1)] for r in range(n)]
    out=[]
    for combo in itertools.product(*rows):
        M=np.array(combo)
        pt=["?"]*97
        for b in range(-1, 97//n+1):
            idx=[b*n+phase+t for t in range(n)]
            if all(0<=i<97 for i in idx):
                v=np.array([ca.index(K4[i]) for i in idx])
                p=(M@v)%26
                for i,x in zip(idx,p): pt[i]=pa[x]
        s="".join(pt)
        core=s.replace("?","X")
        out.append((qscore(core), s))
    return out
for (pn,pa),(cn,ca) in itertools.product(ALPHAS.items(),ALPHAS.items()):
    for phase in range(4):
        try:
            for sc,s in run(4,pa,ca,phase):
                print(pn,cn,phase,round(sc,2),s)
        except Exception as e:
            pass
