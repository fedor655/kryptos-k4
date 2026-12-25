# -*- coding: utf-8 -*-
"""Ciphertext-only structure battery for K4 against 20,000 shuffles of K4 itself (same letter counts):
  A) coincidences c_i == c_{i+lag}, lag 1..48
  B) distribution of differences (c_{i+lag} - c_i) and sums (c_{i+lag} + c_i) mod 26, numbering AZ / KA,
     lag 1..10: chi-square vs uniform and max-cell count
Reports per-statistic empirical p-values and the family-wise minimum (Bonferroni over all statistics)."""
import string

import numpy as np

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
rng = np.random.default_rng(2026)
NS = 20000


def stats(seq_az, seq_ka):
    out = {}
    n = len(seq_az)
    for lag in range(1, 49):
        out[f"coinc lag{lag}"] = float(np.sum(seq_az[:-lag] == seq_az[lag:]))
    for num, s in (("AZ", seq_az), ("KA", seq_ka)):
        for lag in range(1, 11):
            for op in ("diff", "sum"):
                v = (s[lag:] - s[:-lag]) % 26 if op == "diff" else (s[lag:] + s[:-lag]) % 26
                cnt = np.bincount(v, minlength=26)
                e = len(v) / 26
                out[f"{op} {num} lag{lag} chi2"] = float(((cnt - e) ** 2 / e).sum())
                out[f"{op} {num} lag{lag} max"] = float(cnt.max())
    return out


az = np.array([AZ.index(c) for c in K4]); ka = np.array([KA.index(c) for c in K4])
real = stats(az, ka)
keys = list(real)
null = np.zeros((NS, len(keys)))
for t in range(NS):
    perm = rng.permutation(97)
    s = stats(az[perm], ka[perm])
    null[t] = [s[k] for k in keys]
pvals = {k: float(np.mean(null[:, j] >= real[k])) for j, k in enumerate(keys)}
low = sorted(pvals.items(), key=lambda kv: kv[1])[:10]
print(f"{len(keys)} statistics; smallest one-sided p-values (K4 >= shuffles):")
for k, p in low:
    print(f"   {k:28s} K4 = {real[k]:6.1f}   p = {p:.4f}")
# family-wise: how often does a shuffle reach a min-p as small as K4's?
ranks = (null[:, None, :] >= null[None, :2000, :]).mean(axis=0) if False else None
minp_real = low[0][1]
# empirical family-wise p via a second set of shuffles
fw = 0
for t in range(2000):
    perm = rng.permutation(97)
    s = stats(az[perm], ka[perm])
    pm = min(float(np.mean(null[:, j] >= s[k])) for j, k in enumerate(keys))
    fw += pm <= minp_real
print(f"family-wise p (a shuffle reaches min p <= {minp_real:.4f}): {fw / 2000:.3f}")
