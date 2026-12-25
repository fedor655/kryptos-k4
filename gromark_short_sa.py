# -*- coding: utf-8 -*-
"""Отжиг двух алфавитов для выживших затравок Gromark (короткие затравки и затравки из слов)."""
import ast, json, subprocess, sys, time
from k4_gromark2 import K4, CRIB
from k4_gromark3 import expand
rows = [ast.literal_eval(l) for l in open("gromark_short_surv.txt", encoding="utf-8") if l.strip()]
jobs = []
for r in rows:
    if isinstance(r[0], str): w, how, base, t, sign, p = r; name = f"{w}/{how}/b{base}/t{t}/{'+' if sign > 0 else '-'}"
    else: base, L, t, sign, p = r; name = f"{p}/b{base}/t{t}/{'+' if sign > 0 else '-'}"
    jobs.append({"name": name, "keys": expand(p, base, t, sign)})
lim = int(sys.argv[1]) if len(sys.argv) > 1 else len(jobs)
steps = int(sys.argv[2]) if len(sys.argv) > 2 else 1000000
restarts = int(sys.argv[3]) if len(sys.argv) > 3 else 3
jobs = jobs[:lim]
json.dump({"ct": K4, "crib": {str(k): v for k, v in CRIB.items()}, "jobs": jobs, "steps": steps, "restarts": restarts}, open("g2job_short.json", "w"))
t0 = time.time()
subprocess.run(["node", "gromark2_sa.js", "g2job_short.json", "g2out_short.json"], check=True)
res = sorted(json.load(open("g2out_short.json")), key=lambda r: -r["score"])
print(f"задач {len(jobs)}, шагов {steps} x {restarts}, время {time.time() - t0:.0f} c")
for r in res[:12]: print("  %.1f нарушений=%s %s\n      %s" % (r["score"], r.get("viol"), r["name"], r["pt"]))
print("худший из лучших:", "%.1f" % res[-1]["score"])
