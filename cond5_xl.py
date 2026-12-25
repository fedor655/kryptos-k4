# -*- coding: utf-8 -*-
"""Bigger 5-gram model: previous corpus (Python docstrings/help, Lee news, package docs) + Git for Windows
HTML documentation (tags stripped, prose lines only).  Writes cond5_xl.npy; compare on the K5 self-test."""
import html
import os
import re

import numpy as np

import ngram_big
import ngram_xl

GITDOC = r"C:\Program Files\Git\mingw64\share\doc\git-doc"


def git_text():
    out = []
    for dp, dn, fns in os.walk(GITDOC):
        for fn in fns:
            if fn.lower().endswith((".html", ".txt")):
                try:
                    t = open(os.path.join(dp, fn), encoding="utf-8", errors="ignore").read()
                except OSError:
                    continue
                t = re.sub(r"(?is)<(script|style|pre|code).*?</\1>", " ", t)
                t = html.unescape(re.sub(r"<[^>]+>", " ", t))
                p = ngram_xl.prose(t)
                if p:
                    out.append(p)
    return " ".join(out)


if __name__ == "__main__":
    base = ngram_big.corpus() + "".join(re.sub(r"[^A-Z]", "", t.upper()) for t in ngram_xl.extra_texts())
    extra = re.sub(r"[^A-Z]", "", git_text().upper())
    letters = base + extra
    print(f"letters: base {len(base):,} + git docs {len(extra):,} = {len(letters):,}")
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
    np.save("cond5_xl.npy", cond)
    print("saved cond5_xl.npy")
