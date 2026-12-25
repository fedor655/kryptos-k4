# -*- coding: utf-8 -*-
"""'Recover the original matrix and run it through all the possible shifts' (Sanborn, 2003).
Key stream = a sculpture text written into a matrix of width w (2..60) and read out in another order
(columns top-down / bottom-up, rotated, boustrophedon rows and columns), then used as a running key with any offset,
forwards or backwards, with ONE hidden (hand-made) alphabet in any of the 11 table layouts x Vig/Beau/VBeau.
Exact (k4_rk_hidden_exact).  Sources: K3 plaintext (+Q), K1K2K3 plaintext, the cipher panel, K4 itself.
usage: python k4_gridkey_hidden.py [workers]"""
import os
import sys
import time
from multiprocessing import Pool

import k4_rk_hidden_exact as X

HERE = os.path.dirname(os.path.abspath(__file__))


def readings(text, w):
    rows = [text[i:i + w] for i in range(0, len(text), w)]
    h = len(rows)
    out = {}
    out["cols_down"] = "".join(rows[r][c] for c in range(w) for r in range(h) if c < len(rows[r]))
    out["cols_up"] = "".join(rows[r][c] for c in range(w) for r in range(h - 1, -1, -1) if c < len(rows[r]))
    out["cols_down_rtl"] = "".join(rows[r][c] for c in range(w - 1, -1, -1) for r in range(h) if c < len(rows[r]))
    out["cols_up_rtl"] = "".join(rows[r][c] for c in range(w - 1, -1, -1) for r in range(h - 1, -1, -1) if c < len(rows[r]))
    out["snake_rows"] = "".join(row if r % 2 == 0 else row[::-1] for r, row in enumerate(rows))
    out["snake_cols"] = "".join("".join(rows[r][c] for r in (range(h) if c % 2 == 0 else range(h - 1, -1, -1)) if c < len(rows[r]))
                                for c in range(w))
    return out


def sources():
    k1k2k3 = open(os.path.join(HERE, "keytexts", "sculpture_plain_K1K2K3.txt")).read().strip()
    k3 = k1k2k3[-337:]                                     # K3 plaintext incl. final Q
    panel = open(os.path.join(HERE, "keytexts", "cipher_panel.txt")).read().strip()
    return {"K3pt": k3, "K1K2K3pt": k1k2k3, "panel": panel, "K4": X.K4}


def work(job):
    name, text, w = job
    out, n = [], 0
    for rname, T in readings(text, w).items():
        for direction, S in (("fwd", T), ("rev", T[::-1])):
            if len(S) < 97:
                SS = S * (97 // len(S) + 2)
            else:
                SS = S
            for o in range(0, len(SS) - 96):
                kl = {j: SS[o + j] for j in X.POS}
                for lay in X.LAYOUTS:
                    for form in ("Vig", "Beau", "VBeau"):
                        rows, nv, letters = X.equations(kl, lay, form)
                        n += 1
                        r = X.injective_solution(rows, nv, limit=200000)
                        if r is not None:
                            out.append((name, w, rname, direction, o, lay, form, r if r == "undetermined" else "ok"))
    return n, out


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 15
    jobs = [(name, text, w) for name, text in sources().items() for w in range(2, 61)]
    t0 = time.time()
    total, hits = 0, []
    with Pool(workers) as pool:
        for k, (n, out) in enumerate(pool.imap_unordered(work, jobs)):
            total += n
            hits += out
            if k % 40 == 0:
                print(f"  {k + 1}/{len(jobs)} jobs, {total:,} tests, hits {len(hits)} ({time.time() - t0:.0f}s)", flush=True)
    print(f"done: {total:,} tests in {time.time() - t0:.0f}s; hits {len(hits)}")
    for h in hits[:40]:
        print("  HIT", h)
