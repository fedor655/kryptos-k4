# -*- coding: utf-8 -*-
"""Quagmire-IV 'signature' test: how low does parallel tempering get on K4 vs on random ciphertexts with the
same cribs (no Q4 structure) vs on true Q4 controls (~445 at L=8 with these settings)?"""
import json
import random
import string
import subprocess
import sys
import time

from kryptos_text import K4

AZ = string.ascii_uppercase
CRIBPOS = set(range(21, 34)) | set(range(63, 74))
L = int(sys.argv[1]) if len(sys.argv) > 1 else 8


def run(ct, tag, procs=7):
    ps = [subprocess.Popen(["node", "q4pt.js", ct, str(L), "16", "300", "20000", str(7000 + 31 * j)],
                           stdout=subprocess.PIPE, text=True) for j in range(procs)]
    res = sorted((json.loads(p.communicate()[0]) for p in ps), key=lambda r: r["e"])
    return res


rnd = random.Random(77)
texts = {"K4": K4}
for t in range(int(sys.argv[2]) if len(sys.argv) > 2 else 2):
    texts[f"random{t}"] = "".join(K4[i] if i in CRIBPOS else rnd.choice(AZ) for i in range(97))
if len(sys.argv) > 3 and sys.argv[3] == "control":
    pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    a = list(range(26)); rnd.shuffle(a); b = list(range(26)); rnd.shuffle(b)
    binv = {v: y for y, v in enumerate(b)}; k = [rnd.randrange(26) for _ in range(L)]
    texts["true-Q4 control"] = "".join(AZ[binv[(a[AZ.index(ch)] + k[i % L]) % 26]] for i, ch in enumerate(pt))
t0 = time.time()
for tag, ct in texts.items():
    res = run(ct, tag)
    print(f"L={L} {tag}: best energies {[round(r['e'], 1) for r in res[:4]]}  ({time.time() - t0:.0f}s)", flush=True)
    print("    ", res[0]["pt"], flush=True)
