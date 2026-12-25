# -*- coding: utf-8 -*-
"""Batched neural scoring + search over the hidden alphabet (running key + hand-made Quagmire table).
score(A) = best joint log2-probability of (plaintext, key) found by beam search with the character LSTM.
Many alphabets are decoded at once (batch = alphabets x beam).
usage: python rk_nsearch.py climb  [form] [ctrl] [beam]     LSTM hill-climb from the 4-gram look-alike of the truth
       python rk_nsearch.py anneal [form] [ctrl|k4] [chains] [steps] [beam] [seed] [layout]"""
import math
import os
import sys
import time

import numpy as np
import torch

import rk_gpu as R
from lstm_lm import CharLM

dev = R.dev
HERE = os.path.dirname(os.path.abspath(__file__))
ck = torch.load(os.path.join(HERE, os.environ.get("LM_PATH", "lstm_lm.pt")), map_location=dev, weights_only=False)
LM = CharLM(ck["hidden"], ck.get("layers", 2)).to(dev)
LM.load_state_dict(ck["state"])
LM.eval()
AZ = R.AZ
LN2 = math.log(2)


@torch.no_grad()
def lm_step(x, state):
    logits, state = LM(x[:, None], state)
    return torch.log_softmax(logits[:, 0].float(), dim=-1), state


@torch.no_grad()
def batch_scores(ct, As, form, W=256, want_text=False):
    """As: (N, 26) numpy/tensor of alphabets.  returns (N,) best joint score in bits (and texts if asked)"""
    As = torch.as_tensor(np.asarray(As), device=dev)
    N = As.shape[0]
    T = R.key_tables(torch.as_tensor(ct, device=dev), As, form)           # (N, n, 26)
    n = T.shape[1]
    allowed = torch.zeros((n, 26), device=dev)
    for i, x in R.CRIB.items():
        allowed[i] = -1e9
        allowed[i, x] = 0.0
    # initial: one hypothesis per alphabet
    start = torch.full((2 * N,), 26, device=dev, dtype=torch.long)
    lp, st = lm_step(start, None)
    lpP, lpK = lp[:N], lp[N:]                                           # (H, 26), H = hypotheses
    stP = tuple(s[:, :N].contiguous() for s in st)
    stK = tuple(s[:, N:].contiguous() for s in st)
    owner = torch.arange(N, device=dev)                                 # alphabet of each hypothesis
    score = torch.zeros(N, device=dev)
    hist = torch.zeros((N, 0), dtype=torch.long, device=dev)
    for i in range(n):
        Ti = T[owner, i]                                                # (H, 26) key letter per plaintext letter
        cand = score[:, None] + lpP + torch.gather(lpK, 1, Ti) + allowed[i][None]   # (H, 26)
        # top-W per alphabet
        H = cand.shape[0]
        k = W
        # group hypotheses by owner: owner is sorted (we keep it that way)
        counts = torch.bincount(owner, minlength=N)
        maxh = int(counts.max())
        # pad to (N, maxh*26)
        pos = torch.arange(H, device=dev) - torch.repeat_interleave(torch.cumsum(counts, 0) - counts, counts)
        grid = torch.full((N, maxh * 26), -1e30, device=dev)
        flat_idx = (pos[:, None] * 26 + torch.arange(26, device=dev)[None]).reshape(-1)
        grid[owner.repeat_interleave(26), flat_idx] = cand.reshape(-1)
        kk = min(k, maxh * 26)
        top = torch.topk(grid, kk, dim=1)
        valid = top.values > -1e29
        sel_owner = torch.arange(N, device=dev)[:, None].expand(N, kk)[valid]
        sel = top.indices[valid]
        base = (torch.cumsum(counts, 0) - counts)[sel_owner]
        parent = base + sel // 26
        letter = sel % 26
        score = top.values[valid]
        hist = torch.cat([hist[parent], letter[:, None]], dim=1)
        owner = sel_owner
        keyl = T[owner, i].gather(1, letter[:, None])[:, 0]
        stP = tuple(s[:, parent] for s in stP)
        stK = tuple(s[:, parent] for s in stK)
        x = torch.cat([letter, keyl])
        st2 = tuple(torch.cat([a, b], dim=1) for a, b in zip(stP, stK))
        lp, st2 = lm_step(x, st2)
        Hn = len(letter)
        lpP, lpK = lp[:Hn], lp[Hn:]
        stP = tuple(s[:, :Hn].contiguous() for s in st2)
        stK = tuple(s[:, Hn:].contiguous() for s in st2)
    best = torch.full((N,), -1e30, device=dev).scatter_reduce(0, owner, score, reduce="amax")
    out = (best / LN2).cpu().numpy()
    if not want_text:
        return out
    texts = []
    for a in range(N):
        m = (owner == a).nonzero()[:, 0]
        j = m[score[m].argmax()]
        p = hist[j].cpu().numpy()
        Tn = T[a].cpu().numpy()
        texts.append(("".join(AZ[x] for x in p), "".join(AZ[Tn[q][x]] for q, x in enumerate(p))))
    return out, texts


PAIRS = [(i, j) for i in range(26) for j in range(i + 1, 26)]


def neighbours(A):
    out = []
    for i, j in PAIRS:
        B = A.copy()
        B[i], B[j] = B[j], B[i]
        out.append(B)
    return out


def climb(ct, A, form, W, batch=40, maxit=40, log=None):
    cur = batch_scores(ct, [A], form, W)[0]
    for it in range(maxit):
        cands = neighbours(A)
        sc = np.concatenate([batch_scores(ct, cands[k:k + batch], form, W) for k in range(0, len(cands), batch)])
        k = int(sc.argmax())
        if log:
            log(it, cur, sc[k])
        if sc[k] <= cur + 1e-6:
            break
        A, cur = cands[k], sc[k]
    return A, cur


def anneal(ct, form, chains, steps, W, seed, T0=12.0, T1=0.5, log_every=50):
    rng = np.random.default_rng(seed)
    A = np.stack([rng.permutation(26) for _ in range(chains)])
    cur = batch_scores(ct, A, form, W)
    best, bestA = cur.copy(), A.copy()
    t0 = time.time()
    for s in range(steps):
        T = T0 * (T1 / T0) ** (s / max(1, steps - 1))
        B = A.copy()
        i = rng.integers(0, 26, chains)
        j = (i + rng.integers(1, 26, chains)) % 26
        B[np.arange(chains), i], B[np.arange(chains), j] = A[np.arange(chains), j], A[np.arange(chains), i]
        sc = batch_scores(ct, B, form, W)
        acc = (sc >= cur) | (rng.random(chains) < np.exp2((sc - cur) / T))
        A[acc], cur[acc] = B[acc], sc[acc]
        upd = cur > best
        best[upd], bestA[upd] = cur[upd], A[upd]
        if s % log_every == 0 or s == steps - 1:
            print(f"   step {s:5d} T={T:6.2f} best {best.max():8.1f} mean {cur.mean():8.1f} ({time.time() - t0:.0f}s)", flush=True)
    return best, bestA


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "climb"
    form = sys.argv[2] if len(sys.argv) > 2 else "Vig"
    if mode == "climb":
        cid = int(sys.argv[3]) if len(sys.argv) > 3 else 0
        W = int(sys.argv[4]) if len(sys.argv) > 4 else 256
        pt, key, At = R.make_control(cid)
        ct = R.encrypt(pt, key, At, form)
        from rk_neural import climb_from_truth
        Af, _ = climb_from_truth(ct, At, form)
        t0 = time.time()
        st = batch_scores(ct, [At, Af], form, W)
        print(f"beam {W}: truth {st[0]:.1f} bits, look-alike {st[1]:.1f} bits ({time.time() - t0:.1f}s for 2)")
        A, s = climb(ct, Af, form, W, log=lambda it, c, b: print(f"   climb {it}: current {c:.1f}, best neighbour {b:.1f}", flush=True))
        sc, tx = batch_scores(ct, [A], form, W, want_text=True)
        p, k = tx[0]
        same = int((A == At).sum())
        print(f"LSTM climb from look-alike ends at {s:.1f} bits; alphabet equal to truth in {same}/26 places; "
              f"plaintext correct {sum(a == b for a, b in zip(p, pt))}/97\n  P: {p}\n  K: {k}")
    else:
        target = sys.argv[3] if len(sys.argv) > 3 else "0"
        chains = int(sys.argv[4]) if len(sys.argv) > 4 else 32
        steps = int(sys.argv[5]) if len(sys.argv) > 5 else 500
        W = int(sys.argv[6]) if len(sys.argv) > 6 else 64
        seed = int(sys.argv[7]) if len(sys.argv) > 7 else 1
        if len(sys.argv) > 8:
            R.LAYOUT = tuple(sys.argv[8].split(","))
        if target == "k4":
            from kryptos_text import K4
            ct = np.array([AZ.index(ch) for ch in K4])
            pt = None
        else:
            pt, key, At = R.make_control(int(target))
            ct = R.encrypt(pt, key, At, form)
            print(f"control {target}: truth scores {batch_scores(ct, [At], form, W)[0]:.1f} bits at beam {W}", flush=True)
        best, bestA = anneal(ct, form, chains, steps, W, seed)
        order = np.argsort(-best)[:5]
        sc, tx = batch_scores(ct, bestA[order], form, 512, want_text=True)
        for r, s, (p, k) in zip(order, sc, tx):
            extra = f" correct {sum(a == b for a, b in zip(p, pt))}/97" if pt else ""
            print(f"  beam-512 score {s:.1f}{extra} A={''.join(AZ[x] for x in bestA[r])}\n     P: {p}\n     K: {k}")
