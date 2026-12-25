# -*- coding: utf-8 -*-
"""English quadgram scorer built from text that ships with Python (no downloads).

Corpus: pydoc_data.topics (the Python language reference / help topics, ~English prose).
Score = sum of log10 P(quadgram); higher = more English-like.
"""
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "quadgrams.npy")


def _corpus():
    from pydoc_data.topics import topics
    text = " ".join(topics.values())
    return re.sub(r"[^A-Z]", "", text.upper())


def build():
    letters = _corpus()
    idx = np.frombuffer(letters.encode("ascii"), dtype=np.uint8).astype(np.int64) - 65
    q = ((idx[:-3] * 26 + idx[1:-2]) * 26 + idx[2:-1]) * 26 + idx[3:]
    counts = np.bincount(q, minlength=26 ** 4).astype(np.float64)
    total = counts.sum()
    floor = np.log10(0.01 / total)
    logp = np.where(counts > 0, np.log10(np.maximum(counts, 1e-300) / total), floor)
    np.save(CACHE, logp.astype(np.float32))
    return len(letters), int((counts > 0).sum())


def load():
    if not os.path.exists(CACHE):
        build()
    return np.load(CACHE)


QG = None


def score(text):
    global QG
    if QG is None:
        QG = load()
    idx = np.frombuffer(text.encode("ascii"), dtype=np.uint8).astype(np.int64) - 65
    q = ((idx[:-3] * 26 + idx[1:-2]) * 26 + idx[2:-1]) * 26 + idx[3:]
    return float(QG[q].sum())


if __name__ == "__main__":
    import random
    n, distinct = build()
    print(f"corpus letters: {n:,}   distinct quadgrams seen: {distinct:,}")
    K3 = ("SLOWLYDESPARATLYSLOWLYTHEREMAINSOFPASSAGEDEBRISTHATENCUMBEREDTHELOWER"
          "PARTOFTHEDOORWAYWASREMOVEDWITHTREMBLINGHANDSIMADEATINYBREACHINTHEUPPER"
          "LEFTHANDCORNERANDTHENWIDENINGTHEHOLEALITTLEIINSERTEDTHECANDLEANDPEERED")
    rnd = random.Random(0)
    eng = [score(K3[i:i + 97]) for i in range(0, len(K3) - 97, 7)]
    rand = [score("".join(rnd.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(97))) for _ in range(2000)]
    k4 = score("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKUHUAUEKCAR")
    print(f"97-letter English (K3 text, unseen by corpus): mean {np.mean(eng):.1f}  min {np.min(eng):.1f}")
    print(f"97-letter random strings: mean {np.mean(rand):.1f}  max {np.max(rand):.1f}")
    print(f"K4 ciphertext itself: {k4:.1f}")
