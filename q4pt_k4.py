# -*- coding: utf-8 -*-
"""Run the parallel-tempering Quagmire IV solver (q4pt.js) on K4 for the periods that the general
periodic test leaves open (8, 11, 12, 13 by default).  English solutions of the controls have energy
about 418-436 (quadgram model); random/garbage decryptions stay far above that.
usage: python q4pt_k4.py [periods...]   (14 processes x 16 replicas x 1500 rounds x 20000 moves each)"""
import json
import subprocess
import sys
import time

from kryptos_text import K4

periods = [int(x) for x in sys.argv[1:]] or [8, 11, 12, 13]
for L in periods:
    t0 = time.time()
    ps = [subprocess.Popen(["node", "q4pt.js", K4, str(L), "16", "1500", "20000", str(9000 + 17 * j + L)],
                           stdout=subprocess.PIPE, text=True) for j in range(14)]
    res = sorted((json.loads(p.communicate()[0]) for p in ps), key=lambda r: r["e"])
    print(f"K4 period {L}: energies {[round(r['e'], 1) for r in res[:6]]}  ({time.time() - t0:.0f}s)", flush=True)
    for r in res[:3]:
        print("    ", r["pt"], flush=True)
