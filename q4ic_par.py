# -*- coding: utf-8 -*-
"""Run q4ic.js in parallel (many seeds) and keep the best by final quadgram score.
usage: python q4ic_par.py <ct> <L> <procs> <restarts_per_proc> [truth]"""
import json
import subprocess
import sys


def run(ct, L, procs=12, restarts=6, it1=2000000, it3=3000000, reheat=2, seed0=100):
    ps = [subprocess.Popen(["node", "q4ic.js", ct, str(L), str(restarts), str(it1), str(it3), str(seed0 + j), "0.5",
                            str(reheat)], stdout=subprocess.PIPE, text=True) for j in range(procs)]
    recs = []
    for p in ps:
        out, _ = p.communicate()
        for line in out.splitlines():
            if line.startswith("{"):
                recs.append(json.loads(line))
    recs.sort(key=lambda r: -r["s3"])
    return recs


if __name__ == "__main__":
    ct, L = sys.argv[1], int(sys.argv[2])
    recs = run(ct, L, int(sys.argv[3]), int(sys.argv[4]))
    truth = sys.argv[5] if len(sys.argv) > 5 else None
    for r in recs[:5]:
        extra = f"  correct {sum(a == b for a, b in zip(r['pt'], truth))}/97" if truth else ""
        print(f"{r['s3']:.1f}{extra}  {r['pt']}")
