# -*- coding: utf-8 -*-
"""Quagmire IV (two hand-made alphabets + periodic key of length L) searched by massively parallel annealing on the GPU
with the text8 character LSTM as the energy:  E = -log2 P(plaintext) + LAMBDA * (wrong clue letters).
Decryption: c = CA[(PApos(p) + k_slot) mod 26]  ->  p = PA[(CApos(c) - k_slot) mod 26].
usage: python q4_lstm.py control|k4 [L] [chains] [steps] [seed]"""
import math
import os
import random
import string
import sys
import time

import numpy as np
import torch

from lstm_lm import CharLM

AZ = string.ascii_uppercase
dev = "cuda"
HERE = os.path.dirname(os.path.abspath(__file__))
ck = torch.load(os.path.join(HERE, "lstm_text8.pt"), map_location=dev, weights_only=False)
LM = CharLM(ck["hidden"], ck.get("layers", 2)).to(dev)
LM.load_state_dict(ck["state"])
LM.eval()
CRIB = {21 + i: AZ.index(ch) for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: AZ.index(ch) for i, ch in enumerate("BERLINCLOCK")})
CPOS = torch.tensor(sorted(CRIB), device=dev)
CVAL = torch.tensor([CRIB[j] for j in sorted(CRIB)], device=dev)
LAMBDA = float(os.environ.get('Q4_LAMBDA', '40'))
C5 = torch.tensor(__import__("numpy").load(os.path.join(HERE, "cond5_text8.npy")), device=dev)   # log10 P(e|abcd), flat 26^5
Q4J = torch.tensor(__import__("numpy").load(os.path.join(HERE, "quad_text8.npy")), device=dev)    # log10 P(abcd) joint
USE_LSTM = os.environ.get("Q4_ENERGY", "ngram") == "lstm"


def ngram_logprob(P):
    """log2 P(plaintext) under the text8 5-gram model (first 4 letters by the joint 4-gram)"""
    P = P.long()
    q = ((P[:, :-4] * 26 + P[:, 1:-3]) * 26 + P[:, 2:-2]) * 26 + P[:, 3:-1]
    s = C5[q * 26 + P[:, 4:]].sum(1) + Q4J[((P[:, 0] * 26 + P[:, 1]) * 26 + P[:, 2]) * 26 + P[:, 3]]
    return s * 3.321928


@torch.no_grad()
def lm_logprob(P):
    """P: (N, n) letters -> log2 P under the LSTM (N,)"""
    N = P.shape[0]
    inp = torch.cat([torch.full((N, 1), 26, device=dev, dtype=torch.long), P[:, :-1]], 1)
    with torch.autocast("cuda", dtype=torch.float16):
        logits, _ = LM(inp)
    lp = torch.log_softmax(logits.float(), -1).gather(2, P[:, :, None])[:, :, 0].sum(1)
    return lp / math.log(2)


def decrypt(ct, PA, CA, K, L):
    """ct (n,), PA/CA (N,26) letter at position, K (N,L) -> plaintext (N,n)"""
    N = PA.shape[0]
    CApos = torch.argsort(CA, 1)
    cpos = CApos[:, ct]                                                   # (N, n)
    slots = torch.arange(len(ct), device=dev) % L
    ppos = (cpos - K[:, slots]) % 26
    return torch.gather(PA, 1, ppos)


def energy(ct, PA, CA, K, L):
    P = decrypt(ct, PA, CA, K, L)
    wrong = (P[:, CPOS] != CVAL[None]).sum(1).float()
    lp = lm_logprob(P) if USE_LSTM else ngram_logprob(P)
    return -lp + LAMBDA * wrong, P, wrong


def anneal(ct, L, chains, steps, seed, T0=float(os.environ.get('Q4_T0', '30')), T1=1.0, log_every=5000):
    g = torch.Generator(device=dev).manual_seed(seed)
    PA = torch.argsort(torch.rand((chains, 26), generator=g, device=dev), 1)
    CA = torch.argsort(torch.rand((chains, 26), generator=g, device=dev), 1)
    K = torch.randint(0, 26, (chains, L), generator=g, device=dev)
    E, P, wrong = energy(ct, PA, CA, K, L)
    bestE, bestP, best = E.clone(), P.clone(), (PA.clone(), CA.clone(), K.clone())
    ar = torch.arange(chains, device=dev)
    t0 = time.time()
    for s in range(steps):
        T = T0 * (T1 / T0) ** (s / max(1, steps - 1))
        PA2, CA2, K2 = PA.clone(), CA.clone(), K.clone()
        kind = torch.randint(0, 3, (chains,), generator=g, device=dev)
        i = torch.randint(0, 26, (chains,), generator=g, device=dev)
        j = (i + torch.randint(1, 26, (chains,), generator=g, device=dev)) % 26
        m = kind == 0                                                     # swap in plain alphabet
        a, b = PA2[ar, i].clone(), PA2[ar, j].clone()
        PA2[ar[m], i[m]], PA2[ar[m], j[m]] = b[m], a[m]
        m = kind == 1                                                     # swap in cipher alphabet
        a, b = CA2[ar, i].clone(), CA2[ar, j].clone()
        CA2[ar[m], i[m]], CA2[ar[m], j[m]] = b[m], a[m]
        m = kind == 2                                                     # change one key letter
        sl = torch.randint(0, L, (chains,), generator=g, device=dev)
        K2[ar, sl] = torch.where(m, torch.randint(0, 26, (chains,), generator=g, device=dev), K2[ar, sl])
        E2, P2, w2 = energy(ct, PA2, CA2, K2, L)
        acc = (E2 <= E) | (torch.rand(chains, generator=g, device=dev) < torch.exp2((E - E2) / T))
        PA, CA, K, E, P, wrong = (torch.where(acc[:, None], PA2, PA), torch.where(acc[:, None], CA2, CA),
                                  torch.where(acc[:, None], K2, K), torch.where(acc, E2, E), torch.where(acc[:, None], P2, P),
                                  torch.where(acc, w2, wrong))
        upd = E < bestE
        bestE = torch.where(upd, E, bestE)
        bestP = torch.where(upd[:, None], P, bestP)
        if s % log_every == 0 or s == steps - 1:
            k = int(bestE.argmin())
            print(f"   step {s:6d} T={T:6.2f} best E {bestE[k].item():8.1f} mean E {E.mean().item():8.1f} "
                  f"({time.time() - t0:.0f}s)  {''.join(AZ[x] for x in bestP[k].tolist())}", flush=True)
    return bestE, bestP


def make_control(L, seed):
    news_path = os.path.join(os.path.dirname(__import__("gensim").__file__), "test", "test_data", "lee_background.cor")
    from lstm_lm import letters_file
    news = letters_file(news_path)
    r = random.Random(seed)
    s = r.randrange(0, len(news) - 200)
    pt = list(news[s:s + 97])
    for j, x in CRIB.items():
        pt[j] = AZ[x]
    PA = list(range(26)); CA = list(range(26)); r.shuffle(PA); r.shuffle(CA)
    K = [r.randrange(26) for _ in range(L)]
    PApos = {AZ[PA[i]]: i for i in range(26)}
    ct = [CA[(PApos[ch] + K[j % L]) % 26] for j, ch in enumerate(pt)]
    return "".join(pt), np.array(ct)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "control"
    L = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    chains = int(sys.argv[3]) if len(sys.argv) > 3 else 2048
    steps = int(sys.argv[4]) if len(sys.argv) > 4 else 20000
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    if mode == "control":
        pt, ct = make_control(L, seed + 100)
        ctt = torch.tensor(ct, device=dev)
        Pt = torch.tensor([[AZ.index(ch) for ch in pt]], device=dev)
        print(f"control L={L}: true plaintext 5-gram energy {-ngram_logprob(Pt).item():.1f}, LSTM {-lm_logprob(Pt).item():.1f}\n   {pt}", flush=True)
    else:
        from kryptos_text import K4
        ctt = torch.tensor([AZ.index(ch) for ch in K4], device=dev)
        pt = None
    bestE, bestP = anneal(ctt, L, chains, steps, seed)
    order = torch.argsort(bestE)[:5].tolist()
    final = torch.cat([-lm_logprob(bestP[i:i + 512]) for i in range(0, len(bestP), 512)])
    print("LSTM re-scoring of the 5 best (bits):", [round(final[k].item(), 1) for k in order])
    for k in order:
        s = "".join(AZ[x] for x in bestP[k].tolist())
        extra = f" correct {sum(a == b for a, b in zip(s, pt))}/97" if pt else ""
        print(f"  E {bestE[k].item():.1f}{extra}  {s}")
