"""Crib-free scan: undo each structured transposition, look for a periodic-polyalphabetic signature
(mean column IoC) at periods 1..12.  English ~0.066, random ~0.038."""
import numpy as np, sys
from kdata import K4
N = 97
c = np.frombuffer(K4.encode(), dtype=np.uint8) - 65
perms = np.fromfile("work/perms.bin", dtype=np.uint8).reshape(-1, N)
allp = np.concatenate([perms, np.argsort(perms, axis=1).astype(np.uint8)])
print("perms:", len(allp))
def col_ioc(texts, p):
    # texts: (M, N) ints. mean over columns of IoC
    M = texts.shape[0]
    tot = np.zeros(M)
    for r in range(p):
        col = texts[:, r::p]
        n = col.shape[1]
        cnt = np.zeros((M, 26), dtype=np.int32)
        for j in range(n):
            np.add.at(cnt, (np.arange(M), col[:, j]), 1)
        tot += (cnt * (cnt - 1)).sum(axis=1) / (n * (n - 1))
    return tot / p
rng = np.random.default_rng(0)
texts = c[allp]                       # intermediate[j] = C[pi[j]]
null = np.array([rng.permutation(c) for _ in range(20000)])
for p in range(1, 13):
    obs = col_ioc(texts, p)
    nl = col_ioc(null, p)
    thr = np.quantile(nl, 1 - 1e-4)
    top = np.argsort(-obs)[:3]
    print(f"period {p:2d}: null mean {nl.mean():.4f} sd {nl.std():.4f} max-null {nl.max():.4f} | best observed {obs[top[0]]:.4f} (z={(obs[top[0]]-nl.mean())/nl.std():.1f}) 2nd {obs[top[1]]:.4f}; #>{thr:.4f}: {(obs>thr).sum()} (expected by chance ~{len(obs)*1e-4:.0f})")
