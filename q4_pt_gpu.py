# -*- coding: utf-8 -*-
"""Quagmire IV (two hand-made alphabets + periodic key) by PARALLEL TEMPERING on the GPU.
Chains form `ladders` x `temps` (geometric temperatures Tmin..Tmax); every `swap_every` steps neighbouring temperatures
exchange states (Metropolis criterion).  Energy: text8 5-gram (-log2 P) + LAMBDA x wrong clue letters; final ranking
by the text8 LSTM.  Uses the helpers of q4_lstm.py.
usage: python q4_pt_gpu.py control|k4 [L] [ladders] [temps] [steps] [seed]"""
import math
import os
import sys
import time

import torch

import q4_lstm as Q

dev = Q.dev
AZ = Q.AZ


def run(ct, L, ladders, temps, steps, seed, Tmin=1.0, Tmax=40.0, swap_every=20, log_every=10000):
    g = torch.Generator(device=dev).manual_seed(seed)
    N = ladders * temps
    Tl = torch.tensor([Tmin * (Tmax / Tmin) ** (t / (temps - 1)) for t in range(temps)], device=dev)
    T = Tl.repeat(ladders)                                                # chain c has temperature T[c]; c = ladder*temps + t
    PA = torch.argsort(torch.rand((N, 26), generator=g, device=dev), 1)
    CA = torch.argsort(torch.rand((N, 26), generator=g, device=dev), 1)
    K = torch.randint(0, 26, (N, L), generator=g, device=dev)
    E, P, wrong = Q.energy(ct, PA, CA, K, L)
    bestE, bestP = E.clone(), P.clone()
    ar = torch.arange(N, device=dev)
    t0 = time.time()
    for s in range(steps):
        PA2, CA2, K2 = PA.clone(), CA.clone(), K.clone()
        kind = torch.randint(0, 3, (N,), generator=g, device=dev)
        i = torch.randint(0, 26, (N,), generator=g, device=dev)
        j = (i + torch.randint(1, 26, (N,), generator=g, device=dev)) % 26
        for kd, A2 in ((0, PA2), (1, CA2)):
            m = kind == kd
            a, b = A2[ar, i].clone(), A2[ar, j].clone()
            A2[ar, i] = torch.where(m, b, a)
            A2[ar, j] = torch.where(m, a, b)
        m = kind == 2
        sl = torch.randint(0, L, (N,), generator=g, device=dev)
        K2[ar, sl] = torch.where(m, torch.randint(0, 26, (N,), generator=g, device=dev), K2[ar, sl])
        E2, P2, w2 = Q.energy(ct, PA2, CA2, K2, L)
        acc = (E2 <= E) | (torch.rand(N, generator=g, device=dev) < torch.exp2((E - E2) / T))
        PA = torch.where(acc[:, None], PA2, PA); CA = torch.where(acc[:, None], CA2, CA); K = torch.where(acc[:, None], K2, K)
        E = torch.where(acc, E2, E); P = torch.where(acc[:, None], P2, P)
        upd = E < bestE
        bestE = torch.where(upd, E, bestE); bestP = torch.where(upd[:, None], P, bestP)
        if s % swap_every == 0:                                           # replica exchange between t and t+1
            off = (s // swap_every) % 2
            idx = torch.arange(off, temps - 1, 2, device=dev)
            a = (torch.arange(ladders, device=dev)[:, None] * temps + idx[None]).reshape(-1)
            b = a + 1
            delta = (E[a] - E[b]) * (1 / T[a] - 1 / T[b])
            sw = torch.rand(len(a), generator=g, device=dev) < torch.exp2(torch.clamp(delta, max=0))
            sw = sw | (delta >= 0)
            aa, bb = a[sw], b[sw]
            for X in (PA, CA, K, P):
                tmp = X[aa].clone(); X[aa] = X[bb]; X[bb] = tmp
            tmp = E[aa].clone(); E[aa] = E[bb]; E[bb] = tmp
        if s % log_every == 0 or s == steps - 1:
            k = int(bestE.argmin())
            cold = E.view(ladders, temps)[:, 0]
            print(f"   step {s:7d} best E {bestE[k].item():7.1f} coldest mean {cold.mean().item():7.1f} ({time.time() - t0:.0f}s) "
                  f"{''.join(AZ[x] for x in bestP[k].tolist())}", flush=True)
    return bestE, bestP


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "control"
    L = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    ladders = int(sys.argv[3]) if len(sys.argv) > 3 else 512
    temps = int(sys.argv[4]) if len(sys.argv) > 4 else 32
    steps = int(sys.argv[5]) if len(sys.argv) > 5 else 200000
    seed = int(sys.argv[6]) if len(sys.argv) > 6 else 2
    if mode == "control":
        pt, ct = Q.make_control(L, seed + 100)
        ctt = torch.tensor(ct, device=dev)
        Pt = torch.tensor([[AZ.index(ch) for ch in pt]], device=dev)
        print(f"control L={L}: true 5-gram energy {-Q.ngram_logprob(Pt).item():.1f}, LSTM {-Q.lm_logprob(Pt).item():.1f}\n   {pt}", flush=True)
    else:
        from kryptos_text import K4
        ctt = torch.tensor([AZ.index(ch) for ch in K4], device=dev)
        pt = None
    bestE, bestP = run(ctt, L, ladders, temps, steps, seed)
    order = torch.argsort(bestE)[:6].tolist()
    lstm = torch.cat([-Q.lm_logprob(bestP[k:k + 1]) for k in order])
    for r, k in enumerate(order):
        s = "".join(AZ[x] for x in bestP[k].tolist())
        extra = f" correct {sum(a == b for a, b in zip(s, pt))}/97" if pt else ""
        print(f"  E {bestE[k].item():.1f} LSTM {lstm[r].item():.1f}{extra}  {s}")
