# -*- coding: utf-8 -*-
"""5-gram conditional models with the local Wikipedia prose: cond5_wiki.npy (wiki only) and
cond5_mix.npy (wiki x2 + previous technical corpus)."""
import re

import numpy as np

import ngram_big
import ngram_xl


def build(letters, out):
    idx = np.frombuffer(letters.encode("ascii"), dtype=np.uint8).astype(np.int64) - 65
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
    np.save(out, cond)
    tot = c4.sum()
    qg = np.where(c4 > 0, np.log10(np.maximum(c4, 1e-300) / tot), np.log10(0.01 / tot)).astype(np.float32)
    np.save(out.replace("cond5", "quad"), qg)
    print(f"{out}: {len(letters):,} letters")


wiki = open("wiki_letters.txt", encoding="ascii").read()
old = ngram_big.corpus() + "".join(re.sub(r"[^A-Z]", "", t.upper()) for t in ngram_xl.extra_texts())
build(wiki, "cond5_wiki.npy")
build(wiki + wiki + old, "cond5_mix.npy")
