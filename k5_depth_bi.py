# -*- coding: utf-8 -*-
"""Bidirectional K4/K5 depth decoder: forward beam (lstm_text8.pt) + backward beam (lstm_text8_rev.pt, run on the
reversed texts), spliced where the two agree, re-scored by BOTH models.
usage: python k5_depth_bi.py selftest [beam] | python k5_depth_bi.py <K5 ciphertext> [beam]"""
import math
import os
import random
import string
import sys
import time

import numpy as np
import torch

from kryptos_text import K4
from lstm_lm import CharLM

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
dev = "cuda"
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    ck = torch.load(os.path.join(HERE, name), map_location=dev, weights_only=False)
    m = CharLM(ck["hidden"], ck.get("layers", 2)).to(dev)
    m.load_state_dict(ck["state"])
    m.eval()
    return m


FWD, BWD = load("lstm_text8.pt"), load("lstm_text8_rev.pt")
CRIBS4 = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIBS5 = [(63, "BERLINCLOCK")]


def mapping(c4, c5, alpha, sign):
    ai = {ch: i for i, ch in enumerate(alpha)}
    F = np.zeros((len(c4), 26), dtype=np.int64)
    for j, (a, b) in enumerate(zip(c4, c5)):
        d = (ai[a] - ai[b]) % 26
        for x in range(26):
            F[j, x] = AZ.index(alpha[(ai[AZ[x]] - sign * d) % 26])
    return F


def allowed_mask(F, n, cribs4, cribs5):
    al = torch.zeros((n, 26), device=dev)
    for s, w in cribs4:
        for k, ch in enumerate(w):
            al[s + k] = -1e9
            al[s + k, AZ.index(ch)] = 0.0
    for s, w in cribs5:
        for k, ch in enumerate(w):
            al[s + k] = torch.where(F[s + k] == AZ.index(ch), al[s + k], torch.full_like(al[s + k], -1e9))
    return al


@torch.no_grad()
def step(model, x, state):
    logits, state = model(x[:, None], state)
    return torch.log_softmax(logits[:, 0].float(), dim=-1), state


@torch.no_grad()
def beam(model, F, allowed, W, topn):
    n = F.shape[0]
    lp, st = step(model, torch.full((2,), 26, device=dev, dtype=torch.long), None)
    lp4, lp5 = lp[0:1], lp[1:2]
    st4 = tuple(s[:, 0:1].contiguous() for s in st)
    st5 = tuple(s[:, 1:2].contiguous() for s in st)
    score = torch.zeros(1, device=dev)
    hist = torch.zeros((1, 0), dtype=torch.long, device=dev)
    for i in range(n):
        cand = score[:, None] + lp4 + lp5[:, F[i]] + allowed[i][None]
        top = torch.topk(cand.reshape(-1), min(W, cand.numel()))
        parent, letter, score = top.indices // 26, top.indices % 26, top.values
        hist = torch.cat([hist[parent], letter[:, None]], dim=1)
        st4 = tuple(s[:, parent] for s in st4)
        st5 = tuple(s[:, parent] for s in st5)
        lp, st2 = step(model, torch.cat([letter, F[i][letter]]), tuple(torch.cat([a, b], 1) for a, b in zip(st4, st5)))
        B = len(letter)
        lp4, lp5 = lp[:B], lp[B:]
        st4 = tuple(s[:, :B].contiguous() for s in st2)
        st5 = tuple(s[:, B:].contiguous() for s in st2)
    order = torch.argsort(score, descending=True)[:topn]
    return [hist[i].cpu().numpy() for i in order]


@torch.no_grad()
def seq_logprob(model, seqs):
    """log2-probability of each sequence (list of int arrays) under model"""
    X = torch.tensor(np.stack(seqs), device=dev)
    inp = torch.cat([torch.full((len(seqs), 1), 26, device=dev, dtype=torch.long), X[:, :-1]], 1)
    logits, _ = model(inp)
    lp = torch.log_softmax(logits.float(), -1).gather(2, X[:, :, None])[:, :, 0].sum(1)
    return (lp / math.log(2)).cpu().numpy()


def decode(c4, c5, alpha, sign, W=4096, topn=40):
    n = len(c4)
    F = torch.tensor(mapping(c4, c5, alpha, sign), device=dev)
    fw = beam(FWD, F, allowed_mask(F, n, CRIBS4, CRIBS5), W, topn)
    Fr = torch.flip(F, [0])
    cr4 = [(n - s - len(w), w[::-1]) for s, w in CRIBS4]
    cr5 = [(n - s - len(w), w[::-1]) for s, w in CRIBS5]
    bw = [b[::-1] for b in beam(BWD, Fr, allowed_mask(Fr, n, cr4, cr5), W, topn)]
    cands = {tuple(x) for x in fw} | {tuple(x) for x in bw}
    for b in bw[:15]:
        for f in fw[:15]:
            for s in range(8, n - 8):
                if np.array_equal(b[s - 4:s], f[s - 4:s]):
                    cands.add(tuple(np.concatenate([b[:s], f[s:]])))
    cands = [np.array(c) for c in cands]
    Fn = F.cpu().numpy()
    p5s = [np.array([Fn[j][x] for j, x in enumerate(c)]) for c in cands]
    sc = (seq_logprob(FWD, cands) + seq_logprob(FWD, p5s) + seq_logprob(BWD, [c[::-1] for c in cands]) + seq_logprob(BWD, [p[::-1] for p in p5s]))
    b = int(np.argmax(sc))
    return float(sc[b]) / 2, "".join(AZ[x] for x in cands[b]), "".join(AZ[x] for x in p5s[b]), len(cands)


def selftest(W):
    p4 = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    p5 = "ITSBURIEDOUTTHERESOMEWHEREXTHEMESSAGEWASDELIVEREDTOTHEOLDSQUAREBERLINCLOCKANDTHECROWDSWAITEDTHERE"
    rnd = random.Random(2026)
    for an, A in (("KA", KA), ("AZ", AZ)):
        key = [rnd.randrange(26) for _ in range(97)]
        enc = lambda p: "".join(A[(A.index(ch) + k) % 26] for ch, k in zip(p, key))
        t0 = time.time()
        s, r4, r5, nc = decode(enc(p4), enc(p5), A, +1, W)
        print(f"selftest {an} (bidirectional, beam {W}, {nc} candidates): K4 {sum(a == b for a, b in zip(r4, p4))}/97, "
              f"K5 {sum(a == b for a, b in zip(r5, p5))}/97 ({time.time() - t0:.0f}s)\n    {r4}\n    {r5}", flush=True)


if __name__ == "__main__":
    W = int(sys.argv[2]) if len(sys.argv) > 2 else 4096
    if len(sys.argv) < 2 or sys.argv[1] == "selftest":
        selftest(W)
    else:
        c5 = sys.argv[1].upper()
        res = []
        for an, A in (("AZ", AZ), ("KA", KA)):
            for name, sign in (("Vigenere/VarBeaufort", +1), ("Beaufort", -1)):
                s, r4, r5, nc = decode(K4, c5, A, sign, W)
                res.append((s, an, name, r4, r5))
        for s, an, name, r4, r5 in sorted(res, reverse=True):
            print(f"[{an} {name}] score {s:.1f} bits\n  K4: {r4}\n  K5: {r5}")
