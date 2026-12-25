# -*- coding: utf-8 -*-
"""Parallel two-alphabet Gromark annealing over many (primer, rule) candidates.
usage: python gromark_parallel.py ext|std <steps> <restarts> <procs> [topN_full]"""
import glob
import json
import re
import subprocess
import sys
import time

import numpy as np

from k4_gromark2 import K4, CRIB, keystream
from k4_gromark3 import expand


def load_jobs(kind):
    jobs = []
    if kind == "ext":
        for fn in sorted(glob.glob("gromark3_surv_*.txt")):
            m = re.search(r"b(\d+)_l(\d+)_t(\d+)_([pm])", fn)
            base, L, t, sign = int(m.group(1)), int(m.group(2)), int(m.group(3)), (1 if m.group(4) == "p" else -1)
            for ln in open(fn):
                if ln.strip():
                    pr = [int(x) for x in ln.strip().split(",")]
                    jobs.append({"name": f"b{base}L{L}t{t}{'+' if sign > 0 else '-'}:{ln.strip()}",
                                 "keys": expand(pr, base, t, sign)})
    else:
        for base, L in ((8, 4), (8, 5), (10, 4), (10, 5), (12, 4), (12, 5)):
            for s in (ln.strip() for ln in open(f"gromark2_survivors_b{base}_l{L}.txt")):
                if s:
                    d = [int(ch, 16) for ch in s] if base > 10 else [int(ch) for ch in s]
                    jobs.append({"name": f"b{base}:{s}", "keys": keystream(d, base)})
    return jobs


def run_parallel(jobs, steps, restarts, procs, tag):
    chunks = [jobs[i::procs] for i in range(procs)]
    running = []
    for c, chunk in enumerate(chunks):
        if not chunk:
            continue
        jf, of = f"gp_{tag}_{c}.json", f"gp_{tag}_{c}_out.json"
        json.dump({"ct": K4, "crib": {str(k): v for k, v in CRIB.items()}, "jobs": chunk,
                   "steps": steps, "restarts": restarts}, open(jf, "w"))
        running.append((subprocess.Popen(["node", "gromark2_sa.js", jf, of]), of))
    rows = []
    for p, of in running:
        p.wait()
        rows += json.load(open(of))
    return sorted(rows, key=lambda r: -r["score"])


if __name__ == "__main__":
    kind, steps, restarts, procs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    topn = int(sys.argv[5]) if len(sys.argv) > 5 else 0
    t0 = time.time()
    jobs = load_jobs(kind)
    rows = run_parallel(jobs, steps, restarts, procs, kind)
    sc = np.array([r["score"] for r in rows])
    print(f"{kind}: {len(rows)} candidates, screening {steps:,}x{restarts}: best {sc[0]:.1f}, "
          f"median {np.median(sc):.1f}  ({time.time() - t0:.0f}s)", flush=True)
    for r in rows[:10]:
        print(f"  {r['score']:7.1f} {r['name']:30s} viol {r['viol']}  {r['pt']}")
    json.dump(rows, open(f"gp_{kind}_screen.json", "w"))
    if topn:
        names = {r["name"] for r in rows[:topn]}
        top_jobs = [j for j in jobs if j["name"] in names]
        rows2 = run_parallel(top_jobs, 3_000_000, 6, procs, kind + "_full")
        print(f"\nFULL strength (3M x 6) on top {topn}:  ({time.time() - t0:.0f}s)")
        for r in rows2[:10]:
            print(f"  {r['score']:7.1f} {r['name']:30s} viol {r['viol']}  {r['pt']}")
        json.dump(rows2, open(f"gp_{kind}_full.json", "w"))
