# -*- coding: utf-8 -*-
"""K4/K5 depth attack with the text8 character LSTM (beam search over both plaintexts at once).
If K4 and K5 share the key position by position, P5[j] is a fixed function of P4[j] (given the table), so we search
P4 and score log P(P4) + log P(P5) with the neural model; clues are forced in both texts.
usage: python k5_depth_nn.py selftest [beam]   |   python k5_depth_nn.py <K5 ciphertext> [beam]"""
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
dev = "cuda" if torch.cuda.is_available() else "cpu"
HERE = os.path.dirname(os.path.abspath(__file__))
ck = torch.load(os.path.join(HERE, os.environ.get("LM_PATH", "lstm_text8.pt")), map_location=dev, weights_only=False)
LM = CharLM(ck["hidden"], ck.get("layers", 2)).to(dev)
LM.load_state_dict(ck["state"])
LM.eval()
CRIBS4 = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIBS5 = [(63, "BERLINCLOCK")]


def mapping(c4, c5, alpha, sign):
    """F[j][x] = P5 letter at position j when P4 letter is x (shared key, table on alphabet `alpha`)"""
    ai = {ch: i for i, ch in enumerate(alpha)}
    F = np.zeros((len(c4), 26), dtype=np.int64)
    for j, (a, b) in enumerate(zip(c4, c5)):
        d = (ai[a] - ai[b]) % 26
        for x in range(26):
            F[j, x] = AZ.index(alpha[(ai[AZ[x]] - sign * d) % 26])
    return F


@torch.no_grad()
def lm_step(x, state):
    logits, state = LM(x[:, None], state)
    return torch.log_softmax(logits[:, 0].float(), dim=-1), state


@torch.no_grad()
def beam(c4, c5, alpha, sign, W=4096, cribs4=CRIBS4, cribs5=CRIBS5):
    n = len(c4)
    F = torch.tensor(mapping(c4, c5, alpha, sign), device=dev)
    allowed = torch.zeros((n, 26), device=dev)
    for s, w in cribs4:
        for k, ch in enumerate(w):
            allowed[s + k] = -1e9
            allowed[s + k, AZ.index(ch)] = 0.0
    for s, w in cribs5:
        for k, ch in enumerate(w):
            allowed[s + k] = torch.where(F[s + k] == AZ.index(ch), allowed[s + k], torch.full_like(allowed[s + k], -1e9))
    lp, st = lm_step(torch.full((2,), 26, device=dev, dtype=torch.long), None)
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
        x = torch.cat([letter, F[i][letter]])
        st2 = tuple(torch.cat([a, b], dim=1) for a, b in zip(st4, st5))
        lp, st2 = lm_step(x, st2)
        B = len(letter)
        lp4, lp5 = lp[:B], lp[B:]
        st4 = tuple(s[:, :B].contiguous() for s in st2)
        st5 = tuple(s[:, B:].contiguous() for s in st2)
    b = int(score.argmax())
    p4 = hist[b].cpu().numpy()
    Fn = F.cpu().numpy()
    return float(score[b]) / math.log(2), "".join(AZ[x] for x in p4), "".join(AZ[Fn[j][x]] for j, x in enumerate(p4))


def selftest(W):
    p4 = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    p5 = "ITSBURIEDOUTTHERESOMEWHEREXTHEMESSAGEWASDELIVEREDTOTHEOLDSQUAREBERLINCLOCKANDTHECROWDSWAITEDTHERE"
    rnd = random.Random(2026)
    for an, A in (("KA", KA), ("AZ", AZ)):
        key = [rnd.randrange(26) for _ in range(97)]
        enc = lambda p: "".join(A[(A.index(ch) + k) % 26] for ch, k in zip(p, key))
        t0 = time.time()
        s, r4, r5 = beam(enc(p4), enc(p5), A, +1, W)
        print(f"selftest {an} (beam {W}): K4 {sum(a == b for a, b in zip(r4, p4))}/97, K5 {sum(a == b for a, b in zip(r5, p5))}/97 "
              f"({time.time() - t0:.0f}s)\n    {r4}\n    {r5}", flush=True)


if __name__ == "__main__":
    W = int(sys.argv[2]) if len(sys.argv) > 2 else 4096
    if len(sys.argv) < 2 or sys.argv[1] == "selftest":
        selftest(W)
    else:
        c5 = sys.argv[1].upper()
        res = []
        for an, A in (("AZ", AZ), ("KA", KA)):
            for name, sign in (("Vigenere/VarBeaufort", +1), ("Beaufort", -1)):
                s, r4, r5 = beam(K4, c5, A, sign, W)
                res.append((s, an, name, r4, r5))
        for s, an, name, r4, r5 in sorted(res, reverse=True):
            print(f"[{an} {name}] score {s:.1f} bits\n  K4: {r4}\n  K5: {r5}")
