# -*- coding: utf-8 -*-
"""Последовательный досчёт полного перебора Quagmire IV по частям: ОДНА часть за раз, один поток, приоритет IDLE.
  python q4shard_seq.py k4 L d [N]        python q4shard_seq.py control номер L d [N]
Готовые части (q4shard_res_*.json) не пересчитываются."""
import json, os, subprocess, sys, time
from k4_polyphonic import CT
import q4p8_driver as D
LOW = 0x00000040
mode = sys.argv[1]; a = sys.argv[2:]
if mode == "control": idx = int(a[0]); a = a[1:]
L, d = int(a[0]), int(a[1]); N = int(a[2]) if len(a) > 2 else 13
base = {"cribs": D.CRIBS, "L": L, "d": d, "K1": 100000, "K2": 1000, "reuse": True}
if mode == "k4": job = dict(base, name=f"K4 L={L} d={d}", ct=CT); tag = f"k4_{L}_{d}"
else:
    p, c = D.make_control(idx, L, d); job = dict(base, name=f"контроль {idx} L={L} d={d}", ct=c, truth=p); tag = f"ctl{idx}_{L}_{d}"
res = []; t0 = time.time()
for k in range(N):
    jf, rf = f"q4shard_job_{tag}_{k}.json", f"q4shard_res_{tag}_{k}.json"
    if not os.path.exists(rf):
        json.dump(dict(job, shard=[k, N], name=job["name"] + f" часть {k}/{N}"), open(jf, "w"))
        subprocess.run(["node", "--max-old-space-size=3000", "q4p8_enum.js", jf, rf], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=LOW)
    r = json.load(open(rf)); res.append(r)
    print(f"часть {k}/{N}: решений {int(r['leaves'])}, лучший этап 2 {r['best2']:.1f}, прошло {time.time() - t0:.0f} с", flush=True)
top = [t for r in res for t in r["top"]]; leaves = sum(r["leaves"] for r in res)
if mode == "k4":
    for t in top: t["w"] = D.wordscore(t["text"])
    b2 = max(top, key=lambda t: t["s2"]); b3 = max(top, key=lambda t: t["s3"]); bw = max(top, key=lambda t: t["w"])
    print(f"ИТОГ K4, период {L}, сдвиг фазы {d}: решений {int(leaves)} | этап 2: {b2['s2']:.1f} | четырёхбуквенная: {b3['s3']:.1f} | слова: {bw['w']:.1f}")
    print("   лучший по этапу 2:         ", b2["text"]); print("   лучший по четырёхбуквенной:", b3["text"]); print("   лучший по словам:          ", bw["text"])
else:
    better = sum(r["better1"] for r in res); tr = max(top, key=lambda t: t["match"])
    r2 = 1 + sum(1 for t in top if t["s2"] > tr["s2"]); fake = [t for t in top if t["match"] < 45]
    print(f"ИТОГ контроль {idx}, период {L}, сдвиг {d}: решений {int(leaves)} | этап 1: истина {res[0]['truthScore1']:.1f}, лучше неё {int(better)} | ближайший к истине {tr['match']}/97, место на этапе 2: {r2}, оценка {tr['s2']:.1f}, четырёхбуквенная {tr['s3']:.1f}" +
          (f" | потолок ложных: {max(t['s2'] for t in fake):.1f} / {max(t['s3'] for t in fake):.1f}" if fake else ""))
