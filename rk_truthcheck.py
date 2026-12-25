# -*- coding: utf-8 -*-
"""Is the TRUE hidden alphabet a local maximum of the joint (plaintext + running key) 4-gram score?
Greedy hill-climb from the truth with all 325 swaps; if the climb moves far and ends above the truth, the
language model (not the search) is the limit for this cipher family.
usage: python rk_truthcheck.py [form] [ctrl_id] [layout]"""
import sys

import numpy as np
import torch

import rk_gpu as R

form = sys.argv[1] if len(sys.argv) > 1 else "Vig"
cid = int(sys.argv[2]) if len(sys.argv) > 2 else 0
if len(sys.argv) > 3:
    R.LAYOUT = tuple(sys.argv[3].split(","))
pt, key, At = R.make_control(cid)
ct = R.encrypt(pt, key, At, form)
ctt = torch.tensor(ct, device=R.dev)
pen = R.penalty(97)
pairs = [(i, j) for i in range(26) for j in range(i + 1, 26)]


def score_many(As):
    out = []
    for k in range(0, len(As), 64):
        out.append(R.viterbi4(R.key_tables(ctt, torch.tensor(np.array(As[k:k + 64]), device=R.dev), form), pen).cpu().numpy())
    return np.concatenate(out)


A = At.copy()
cur = score_many([A])[0]
print(f"control {cid} {form} layout {R.LAYOUT}: truth 4-gram {cur:.2f}")
for it in range(60):
    cands = []
    for i, j in pairs:
        B = A.copy()
        B[i], B[j] = B[j], B[i]
        cands.append(B)
    sc = score_many(cands)
    better = int((sc > cur).sum())
    k = int(sc.argmax())
    if it == 0:
        print(f"  swaps from the truth that score higher: {better} of {len(pairs)} (best +{sc[k] - cur:.2f})")
    if sc[k] <= cur:
        break
    A, cur = cands[k], sc[k]
diff = int((A != At).sum())
s5, p, kk = R.viterbi5_decode(ct, torch.tensor(A, device=R.dev), form)
s5t, pt5, _ = R.viterbi5_decode(ct, torch.tensor(At, device=R.dev), form)
print(f"  local max after {it} climbs: 4-gram {cur:.2f}, alphabet differs from truth in {diff} places; "
      f"5-gram {s5:.2f} (truth {s5t:.2f}); decode correct {sum(a == b for a, b in zip(p, pt))}/97 "
      f"(truth decodes {sum(a == b for a, b in zip(pt5, pt))}/97)")
