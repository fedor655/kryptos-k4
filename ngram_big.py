# -*- coding: utf-8 -*-
"""Bigger English quadgram model from text already on this machine (no downloads):
docstrings + comments of the whole Python standard library + pydoc help topics."""
import io
import os
import re
import sys
import tokenize

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "quadgrams_big.npy")
SKIP = {"test", "tests", "idle_test", "site-packages", "__pycache__", "lib2to3"}


def corpus():
    parts = []
    from pydoc_data.topics import topics
    parts.extend(topics.values())
    root = os.path.join(sys.base_prefix, "Lib")
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for fn in filenames:
            if not fn.endswith(".py"):
                continue
            try:
                with open(os.path.join(dirpath, fn), "rb") as f:
                    for tok in tokenize.tokenize(f.readline):
                        s = tok.string
                        if tok.type == tokenize.COMMENT or (
                                tok.type == tokenize.STRING and s.lstrip("rbuRBU")[:3] in ('"""', "'''")):
                            words = re.findall(r"[A-Za-z]+", s)
                            if len(words) >= 4 and sum(len(w) > 1 for w in words) / len(words) > 0.8:
                                parts.append(" ".join(words))
            except (tokenize.TokenError, SyntaxError, UnicodeDecodeError, IndentationError):
                pass
    return re.sub(r"[^A-Z]", "", " ".join(parts).upper())


def build():
    letters = corpus()
    idx = np.frombuffer(letters.encode("ascii"), dtype=np.uint8).astype(np.int64) - 65
    q = ((idx[:-3] * 26 + idx[1:-2]) * 26 + idx[2:-1]) * 26 + idx[3:]
    counts = np.bincount(q, minlength=26 ** 4).astype(np.float64)
    total = counts.sum()
    logp = np.where(counts > 0, np.log10(np.maximum(counts, 1e-300) / total), np.log10(0.01 / total))
    np.save(CACHE, logp.astype(np.float32))
    return len(letters), int((counts > 0).sum())


def load():
    if not os.path.exists(CACHE):
        build()
    return np.load(CACHE)


if __name__ == "__main__":
    n, d = build()
    print(f"big corpus letters: {n:,}   distinct quadgrams: {d:,}")
