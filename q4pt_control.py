# -*- coding: utf-8 -*-
"""Controls for q4pt.js (parallel tempering): same two control plaintexts as q4ic_control, period L."""
import json
import random
import string
import subprocess
import sys
import time

AZ = string.ascii_uppercase
PTS = ["THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER",
       "PASSAGEDEBRISTHATENCUEASTNORTHEASTRPARTOFTHEDOORWAYWASREMOVEDWIBERLINCLOCKHANDSIMADEATINYBREACHIN"]
L = int(sys.argv[1]); NR, ROUNDS, SWEEP = sys.argv[2], sys.argv[3], sys.argv[4]
procs = int(sys.argv[5]) if len(sys.argv) > 5 else 8
rnd = random.Random(1)
for ti, pt in enumerate(PTS):
    a = list(range(26)); rnd.shuffle(a); b = list(range(26)); rnd.shuffle(b)
    binv = {v: y for y, v in enumerate(b)}
    k = [rnd.randrange(26) for _ in range(L)]
    ct = "".join(AZ[binv[(a[AZ.index(ch)] + k[i % L]) % 26]] for i, ch in enumerate(pt))
    t0 = time.time()
    ps = [subprocess.Popen(["node", "q4pt.js", ct, str(L), NR, ROUNDS, SWEEP, str(1000 + 37 * j + ti)],
                           stdout=subprocess.PIPE, text=True) for j in range(procs)]
    res = [json.loads(p.communicate()[0]) for p in ps]
    res.sort(key=lambda r: r["e"])
    oks = [sum(x == y for x, y in zip(r["pt"], pt)) for r in res]
    print(f"control {ti} L={L}: best energy {res[0]['e']:.1f} -> {oks[0]}/97 correct; all runs {oks} ({time.time()-t0:.0f}s)")
    print("   ", res[0]["pt"])
