"""End-to-end validation of the Quagmire IV period-8 pipeline on planted ciphers that mimic K4's constraint structure."""
import random, subprocess, sys, os
from kdata import *
from q4plan import plan
import q4final
seed = int(sys.argv[1]); random.seed(seed)
txt = open("work/txt_gutenberg_chesterton-thursday.txt.letters").read() + open("work/txt_gutenberg_melville-moby_dick.txt.letters").read()
while True:
    st = random.randrange(1000, len(txt) - 200)
    PT = list(txt[st:st + 97])
    for s_, w in CRIBS.items(): PT[s_:s_ + len(w)] = list(w)
    PT = "".join(PT)
    pa = list(STD); ca = list(STD); random.shuffle(pa); random.shuffle(ca)
    sh = [random.randrange(26) for _ in range(8)]
    CT = "".join(ca[(pa.index(p) + sh[i % 8]) % 26] for i, p in enumerate(PT))
    crib_ct = {CT[i] for i in KNOWN}
    P = plan(CT, CRIBS, 8)
    dof = (7 - len(P["cons"])) + (len(P["roots"]) - 1)
    ndet = sum(1 for i, ch in enumerate(CT) if ch in crib_ct and i not in KNOWN)
    if len(crib_ct) == 14 and dof == 9 and len(P["cons"]) >= 2 and 27 <= ndet <= 32 and (sh[1] - sh[0]) % 13 != 0: break
pre = f"work/val{seed}"
print(f"instance seed {seed}: determinable non-crib positions {ndet}, constraints {len(P['cons'])}, components {len(P['roots'])}")
print("PT", PT); print("CT", CT); sys.stdout.flush()
subprocess.run(["python3", "q4prep.py", pre, CT, "8", "21:EASTNORTHEAST", "63:BERLINCLOCK"], stdout=subprocess.DEVNULL, check=True)
procs = [subprocess.Popen(["./q4beam", "stage1", pre, "1000000", "1", "2", pre + "_a.bin"], stderr=subprocess.DEVNULL),
         subprocess.Popen(["./q4beam", "stage1", pre, "1000000", "2", "3", pre + "_b.bin"], stderr=subprocess.DEVNULL)]
for p in procs: p.wait()
r = subprocess.run(["./q4beam", "extend", pre, "2000000,2000000,2000000,1000000,500000,200000,100000,50000,20000,10000,5000,3000,2000",
                    pre + "_final.txt", pre + "_a.bin", pre + "_b.bin"], capture_output=True, text=True)
print(r.stderr.strip().split("\n")[0]); print(r.stderr.strip().split("\n")[-1])
rows = [l.split() for l in open(pre + "_final.txt")][:40]
res = sorted((q4final.finish(rw[3]) + (float(rw[0]),) for rw in rows), reverse=True)
best = res[0]
agree = sum(a == b for a, b in zip(best[1], PT))
print(f"best final: quadgram {best[0]:.3f} beam-score {best[2]:.1f}  {best[1]}")
print(f"letters agreeing with the true plaintext: {agree}/97  -> {'RECOVERED' if agree >= 90 else 'NOT recovered'}")
for f in (pre + "_a.bin", pre + "_b.bin"): os.remove(f)
