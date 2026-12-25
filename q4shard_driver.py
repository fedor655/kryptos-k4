# -*- coding: utf-8 -*-
"""Полный перебор Quagmire IV для случаев с 10 параметрами: работа делится на N независимых частей (по значению второй
ветвящейся переменной), части считаются параллельно, итоги сливаются.
  python q4shard_driver.py k4 L d [N]            python q4shard_driver.py control номер L d [N]"""
import json, subprocess, sys, time
from k4_polyphonic import CT
import q4p8_driver as D

def run_shards(job, tag, N):
    procs = []
    for k in range(N):
        jf, rf = f"q4shard_job_{tag}_{k}.json", f"q4shard_res_{tag}_{k}.json"
        json.dump(dict(job, shard=[k, N], name=job["name"] + f" часть {k}/{N}"), open(jf, "w"))
        procs.append((subprocess.Popen(["node", "--max-old-space-size=3000", "q4p8_enum.js", jf, rf], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL), rf))
    res = []
    for p, rf in procs:
        if p.wait() != 0: raise RuntimeError("часть завершилась с ошибкой: " + rf)
        res.append(json.load(open(rf)))
    return res

if __name__ == "__main__":
    mode = sys.argv[1]; a = sys.argv[2:]
    if mode == "control": idx = int(a[0]); a = a[1:]
    L, d = int(a[0]), int(a[1]); N = int(a[2]) if len(a) > 2 else 13
    t0 = time.time()
    base = {"cribs": D.CRIBS, "L": L, "d": d, "K1": 100000, "K2": 1000}
    if mode == "k4":
        res = run_shards(dict(base, name=f"K4 L={L} d={d}", ct=CT), f"k4_{L}_{d}", N)
        top = [t for r in res for t in r["top"]]; leaves = sum(r["leaves"] for r in res)
        for t in top: t["w"] = D.wordscore(t["text"])
        b2 = max(top, key=lambda t: t["s2"]); b3 = max(top, key=lambda t: t["s3"]); bw = max(top, key=lambda t: t["w"])
        print(f"K4, период {L}, сдвиг фазы {d}: полный перебор, решений {int(leaves)}, {time.time() - t0:.0f} с | этап 2: {b2['s2']:.1f} | четырёхбуквенная: {b3['s3']:.1f} | слова: {bw['w']:.1f}")
        print("   лучший по этапу 2:         ", b2["text"]); print("   лучший по четырёхбуквенной:", b3["text"]); print("   лучший по словам:          ", bw["text"])
    else:
        p, c = D.make_control(idx, L, d)
        res = run_shards(dict(base, name=f"контроль {idx} L={L} d={d}", ct=c, truth=p), f"ctl{idx}_{L}_{d}", N)
        top = [t for r in res for t in r["top"]]; leaves = sum(r["leaves"] for r in res); better = sum(r["better1"] for r in res)
        tr = max(top, key=lambda t: t["match"]); r2 = 1 + sum(1 for t in top if t["s2"] > tr["s2"]); r3 = 1 + sum(1 for t in top if t["s3"] > tr["s3"])
        fake = [t for t in top if t["match"] < 45]
        print(f"контроль {idx}, период {L}, сдвиг фазы {d}: решений {int(leaves)}, {time.time() - t0:.0f} с | этап 1: истина {res[0]['truthScore1']:.1f}, лучше неё {int(better)} | ближайший к истине: {tr['match']}/97, место на этапе 2: {r2}, по четырёхбуквенной: {r3}, оценки {tr['s2']:.1f} / {tr['s3']:.1f}" +
              (f" | потолок ложных: {max(t['s2'] for t in fake):.1f} / {max(t['s3'] for t in fake):.1f}" if fake else ""))
