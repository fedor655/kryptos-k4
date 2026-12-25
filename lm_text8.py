# -*- coding: utf-8 -*-
"""5-gram conditional model (log10, stupid backoff) and quadgram table from text8 letters (~82M):
cond5_text8.npy, quad_text8.npy.  Uses the cached letters array written by lstm_text8.py."""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
idx = np.load(os.path.join(HERE, "text8_letters.u8.npy")).astype(np.int64)
print("letters", len(idx))
q4 = ((idx[:-3] * 26 + idx[1:-2]) * 26 + idx[2:-1]) * 26 + idx[3:]
q5 = q4[:-1] * 26 + idx[4:]
c5 = np.bincount(q5, minlength=26 ** 5).astype(np.float64).reshape(26 ** 4, 26)
c4 = np.bincount(q4, minlength=26 ** 4).astype(np.float64)
c3 = np.bincount(((idx[:-2] * 26 + idx[1:-1]) * 26 + idx[2:]), minlength=26 ** 3).astype(np.float64)
p4 = np.log10((c4.reshape(-1, 26) + 0.01) / (c3[:, None] + 0.26))
with np.errstate(divide="ignore"):
    direct = np.log10(c5 / np.maximum(c4[:, None], 1))
back = np.log10(0.4) + p4[np.arange(26 ** 4) % 26 ** 3]
cond = np.where(c5 > 0, direct, back).astype(np.float32).reshape(-1)
np.save(os.path.join(HERE, "cond5_text8.npy"), cond)
tot = c4.sum()
qg = np.where(c4 > 0, np.log10(np.maximum(c4, 1e-300) / tot), np.log10(0.01 / tot)).astype(np.float32)
np.save(os.path.join(HERE, "quad_text8.npy"), qg)
qg.tofile(os.path.join(HERE, "quadgrams_text8.f32"))
print("saved cond5_text8.npy, quad_text8.npy, quadgrams_text8.f32")
