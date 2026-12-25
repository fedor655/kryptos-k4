import subprocess, random
from kdata import *
random.seed(3)
PT = list("THEQUICKBROWNFOXJUMPSOVERTHELAZYDOGANDTHENRUNSAWAYFROMTHEHUNTERSINTHEFORESTWHILEITRAINSHEAVILYNOW")[:97]
for s, w in CRIBS.items(): PT[s:s+len(w)] = list(w)
PT = "".join(PT)
key = open("work/txt_gutenberg_carroll-alice.txt.letters").read()[5000:5097]
mask = list(STD); random.shuffle(mask); mask = "".join(mask)
# PMASK plant: C = KA[ idxKA(mask(P)) ... ] -> sigma arbitrary; cipher alphabet KA, key idx STD, sign '-': sigma(P) = idxKA(C) - idxSTD(T)
ct1 = "".join(KA[(STD.index(mask[STD.index(p)]) + STD.index(k)) % 26] for p, k in zip(PT, key))
# KMASK plant: plain Beaufort std with key letters relabeled by mask
ct2 = "".join(STD[(STD.index(mask[STD.index(k)]) - STD.index(p)) % 26] for p, k in zip(PT, key))
src = open("drag.c").read()
for n, ct in (("p", ct1), ("k", ct2)):
    open(f"work/drag_{n}.c", "w").write(src.replace(K4, ct))
    subprocess.run(["gcc", "-O3", "-w", "-o", f"work/drag_{n}", f"work/drag_{n}.c"], check=True)
    r = subprocess.run([f"./work/drag_{n}", "work/txt_gutenberg_carroll-alice.txt.letters"], capture_output=True, text=True)
    print(n, r.stdout.strip()[:230], "|", r.stderr.strip())
