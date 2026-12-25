# -*- coding: utf-8 -*-
"""Driver: two-alphabet Gromark annealing in Node.js.  usage: python gromark2_driver.py control|k4 [steps] [restarts]"""
import itertools
import json
import random
import subprocess
import sys
import time

import numpy as np

from k4_gromark2 import K4, CRIB, POS, keystream, consistent

AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def digits(pr, base):
    return [int(ch, 16) for ch in pr] if base > 10 else [int(ch) for ch in pr]


def run_node(ct, crib, jobs, steps, restarts, tag):
    jf, of = f"g2job_{tag}.json", f"g2out_{tag}.json"
    with open(jf, "w") as f:
        json.dump({"ct": ct, "crib": {str(k): v for k, v in crib.items()}, "jobs": jobs,
                   "steps": steps, "restarts": restarts}, f)
    subprocess.run(["node", "gromark2_sa.js", jf, of], check=True)
    return sorted(json.load(open(of)), key=lambda r: -r["score"])


if __name__ == "__main__":
    mode = sys.argv[1]
    steps = int(sys.argv[2]) if len(sys.argv) > 2 else 150000
    restarts = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    t0 = time.time()
    if mode == "control":
        R = random.Random(42)
        pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
        P = list(range(26)); R.shuffle(P)
        C = list(range(26)); R.shuffle(C)
        Cinv = [0] * 26
        for l, p in enumerate(C):
            Cinv[p] = l
        keys = keystream((2, 7, 1, 8, 2), 10)
        ct = "".join(AZ[Cinv[(P[AZ.index(ch)] + k) % 26]] for ch, k in zip(pt, keys))
        crib = {i: pt[i] for i in POS}
        surv = ["".join(map(str, p)) for p in itertools.product(range(10), repeat=5)
                if any(p) and consistent(keystream(p, 10), ct=ct, crib=crib)]
        print(f"control: {len(surv)} primers survive; planted 27182 survives: {'27182' in surv}", flush=True)
        jobs = [{"name": s, "keys": keystream(digits(s, 10), 10)} for s in surv]
        rows = run_node(ct, crib, jobs, steps, restarts, "control")
        for r in rows[:5]:
            same = sum(a == b for a, b in zip(r["pt"], pt))
            print(f"  {r['score']:7.1f} {r['name']} viol {r['viol']} recovered {same}/97 "
                  f"{'<== planted' if r['name'] == '27182' else ''}  {r['pt']}")
        rank = [r["name"] for r in rows].index("27182") + 1
        print(f"planted primer rank {rank} of {len(rows)}  ({time.time() - t0:.0f}s)")
    elif mode == "k4ext":
        import glob
        import re
        from k4_gromark3 import expand
        jobs = []
        for fn in sorted(glob.glob("gromark3_surv_*.txt")):
            m = re.search(r"b(\d+)_l(\d+)_t(\d+)_([pm])", fn)
            base, L, t, sign = int(m.group(1)), int(m.group(2)), int(m.group(3)), (1 if m.group(4) == "p" else -1)
            for ln in open(fn):
                if ln.strip():
                    pr = [int(x) for x in ln.strip().split(",")]
                    jobs.append({"name": f"{fn[14:-4]}:{ln.strip()}", "keys": expand(pr, base, t, sign)})
        print(f"{len(jobs)} extended primer/rule combinations", flush=True)
        rows = run_node(K4, CRIB, jobs, steps, restarts, "k4ext")
        sc = np.array([r["score"] for r in rows])
        print(f"K4 ext: best {sc[0]:.1f}, 2nd {sc[1]:.1f}, median {np.median(sc):.1f}  ({time.time() - t0:.0f}s)")
        for r in rows[:8]:
            print(f"  {r['score']:7.1f} {r['name']:28s} viol {r['viol']}  {r['pt']}")
    else:
        jobs = []
        for base, L in ((8, 4), (8, 5), (10, 4), (10, 5), (12, 4), (12, 5)):
            for s in (ln.strip() for ln in open(f"gromark2_survivors_b{base}_l{L}.txt")):
                if s:
                    jobs.append({"name": f"b{base}/{s}", "keys": keystream(digits(s, base), base)})
        rows = run_node(K4, CRIB, jobs, steps, restarts, "k4")
        sc = np.array([r["score"] for r in rows])
        print(f"K4: {len(rows)} primers; best {sc[0]:.1f}, 2nd {sc[1]:.1f}, median {np.median(sc):.1f}, "
              f"gap best-2nd {sc[0] - sc[1]:.1f}  ({time.time() - t0:.0f}s)")
        for r in rows[:8]:
            print(f"  {r['score']:7.1f} {r['name']:10s} viol {r['viol']}  {r['pt']}")
