# -*- coding: utf-8 -*-
"""Joint beam-search decoding of (plaintext, running key) for a GIVEN hidden alphabet with the character LSTM
(lstm_lm.pt).  Used to ask: does the neural model prefer the TRUE alphabet over the look-alike alphabets that tie
with it under the n-gram models?
usage: python rk_neural.py [form] [ctrl_id] [beam]"""
import math
import os
import sys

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


@torch.no_grad()
def lm_step(x, state):
    logits, state = LM(x[:, None], state)
    return torch.log_softmax(logits[:, 0], dim=-1), state


@torch.no_grad()
def beam_decode(ct, A, form, W=2048):
    T = R.key_tables(torch.tensor(ct, device=dev), torch.tensor(A, device=dev)[None], form)[0]   # (n, 26)
    n = len(ct)
    allowed = torch.zeros((n, 26), device=dev)
    for i, x in R.CRIB.items():
        allowed[i] = -1e9
        allowed[i, x] = 0.0
    start = torch.full((2,), 26, device=dev, dtype=torch.long)
    lp, st = lm_step(start, None)                       # row 0: plaintext LM, row 1: key LM (same model)
    score = torch.zeros(1, device=dev)
    lpP, lpK = lp[0:1], lp[1:2]                         # (B, 26)
    stP = tuple(s[:, 0:1].contiguous() for s in st)
    stK = tuple(s[:, 1:2].contiguous() for s in st)
    histP = torch.zeros((1, 0), dtype=torch.long, device=dev)
    for i in range(n):
        kk = T[i]                                       # key letter for each plaintext letter
        cand = score[:, None] + lpP + lpK[:, kk] + allowed[i][None]          # (B, 26)
        flat = cand.reshape(-1)
        k = min(W, flat.numel())
        top = torch.topk(flat, k)
        parent = top.indices // 26
        letter = top.indices % 26
        score = top.values
        histP = torch.cat([histP[parent], letter[:, None]], dim=1)
        stP = tuple(s[:, parent] for s in stP)
        stK = tuple(s[:, parent] for s in stK)
        x = torch.cat([letter, kk[letter]])
        st2 = tuple(torch.cat([a, b], dim=1) for a, b in zip(stP, stK))
        lp, st2 = lm_step(x, st2)
        B = len(letter)
        lpP, lpK = lp[:B], lp[B:]
        stP = tuple(s[:, :B].contiguous() for s in st2)
        stK = tuple(s[:, B:].contiguous() for s in st2)
    best = int(score.argmax())
    p = histP[best].cpu().numpy()
    Tn = T.cpu().numpy()
    return float(score[best]) / math.log(2), "".join(AZ[x] for x in p), "".join(AZ[Tn[i][x]] for i, x in enumerate(p))


def climb_from_truth(ct, At, form):
    """same greedy 4-gram climb as rk_truthcheck.py -> the look-alike alphabet"""
    ctt = torch.tensor(ct, device=dev)
    pen = R.penalty(97)
    pairs = [(i, j) for i in range(26) for j in range(i + 1, 26)]
    A = At.copy()
    cur = R.viterbi4(R.key_tables(ctt, torch.tensor(A, device=dev)[None], form), pen).item()
    for _ in range(60):
        cands = []
        for i, j in pairs:
            B = A.copy()
            B[i], B[j] = B[j], B[i]
            cands.append(B)
        sc = np.concatenate([R.viterbi4(R.key_tables(ctt, torch.tensor(np.array(cands[k:k + 64]), device=dev), form), pen).cpu().numpy()
                             for k in range(0, len(cands), 64)])
        k = int(sc.argmax())
        if sc[k] <= cur:
            break
        A, cur = cands[k], sc[k]
    return A, cur


if __name__ == "__main__":
    form = sys.argv[1] if len(sys.argv) > 1 else "Vig"
    cid = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    W = int(sys.argv[3]) if len(sys.argv) > 3 else 2048
    pt, key, At = R.make_control(cid)
    ct = R.encrypt(pt, key, At, form)
    Af, s4f = climb_from_truth(ct, At, form)
    rnd = np.random.default_rng(cid)
    tests = [("TRUE", At), ("look-alike (4-gram climb from truth)", Af)]
    for name in ("GUDJZXLCVBWRYTHNMISEFAPKQO", "DMOURSVHKJWZIATPCGBXNLEQFY"):
        tests.append(("annealing result " + name[:6], np.array([AZ.index(ch) for ch in name])))
    for r in range(3):
        tests.append((f"random {r}", rnd.permutation(26)))
    for name, A in tests:
        s, p, k = beam_decode(ct, A, form, W)
        s5 = R.viterbi5_decode(ct, torch.tensor(A, device=dev), form)[0]
        print(f"{name:40s} LSTM {s:8.1f} bits   5-gram {s5:8.2f}   plaintext correct {sum(a == b for a, b in zip(p, pt)):2d}/97"
              f"   key correct {sum(a == b for a, b in zip(k, key)):2d}/97\n     P: {p}\n     K: {k}", flush=True)
