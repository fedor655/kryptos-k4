# -*- coding: utf-8 -*-
"""Extra-large English quadgram model from text already on this machine (no downloads):
ngram_big corpus (Python docstrings + help) + gensim's Lee news corpus + movie-review
sentences + prose-like Markdown/RST/TXT docs of installed Python and Node packages."""
import os
import re
import sys

import numpy as np

import ngram_big

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "quadgrams_xl.npy")
SITE = os.path.join(sys.base_prefix, "Lib", "site-packages")
NODE = r"C:\Program Files\nodejs\node_modules"
SKIP_DIRS = {"test", "tests", "data", "_info", "testdata", "test_data", "fixtures", "huggingface_llms_metadata"}


def prose(text):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"https?://\S+", " ", text)
    tokens = text.split()
    if len(tokens) < 50:
        return ""
    words = [t for t in tokens if re.fullmatch(r"[A-Za-z][a-z]{1,14}[,.;:!?]?", t)]
    if len(words) / len(tokens) < 0.6:
        return ""
    return " ".join(words)


def extra_texts():
    gdir = os.path.join(SITE, "gensim", "test", "test_data")
    for fn in ("lee_background.cor", "lee.cor"):
        p = os.path.join(gdir, fn)
        if os.path.exists(p):
            yield open(p, encoding="utf-8", errors="ignore").read()
    p = os.path.join(gdir, "pang_lee_polarity.cor")
    if os.path.exists(p):
        yield re.sub(r"__label__\w+", " ", open(p, encoding="utf-8", errors="ignore").read())
    for root in (SITE, NODE):
        for dp, dn, fns in os.walk(root):
            dn[:] = [d for d in dn if d.lower() not in SKIP_DIRS]
            for fn in fns:
                if fn.lower().endswith((".md", ".rst", ".txt")):
                    path = os.path.join(dp, fn)
                    try:
                        if os.path.getsize(path) > 400_000:
                            continue
                        t = prose(open(path, encoding="utf-8", errors="ignore").read())
                        if t:
                            yield t
                    except OSError:
                        pass


def build():
    letters = ngram_big.corpus() + re.sub(r"[^A-Z]", "", " ".join(extra_texts()).upper())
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
    print(f"xl corpus letters: {n:,}   distinct quadgrams: {d:,}")
