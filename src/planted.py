"""Plant test: build synthetic 97-letter ciphertexts with the same cribs, feed through tcheck logic
(by temporarily substituting ciphertext) to make sure hits are detected."""
import subprocess, sys, random, struct
from kdata import *
random.seed(7)
PT = list("THEQUICKBROWNFOXJUMPSOVERTHELAZYDOGANDTHENRUNSAWAYFROMTHEHUNTERSINTHEFORESTWHILEITRAINSHEAVILYNOW")[:97]
for s, w in CRIBS.items():
    PT[s:s+len(w)] = list(w)
PT = "".join(PT); assert len(PT) == 97
def quag3_enc(pt, key):
    return "".join(KA[(KA.index(p) + KA.index(key[i % len(key)])) % 26] for i, p in enumerate(pt))
def beau_std(pt, key):
    return "".join(STD[(STD.index(key[i % len(key)]) - STD.index(p)) % 26] for i, p in enumerate(pt))
# model A: substitute then transpose with columnar width 7 order
import itertools
def columnar_pi(w, order):
    rows = (97 + w - 1)//w; pi = [0]*97; c = 0
    for col in order:
        for r in range(rows):
            j = r*w + col
            if j < 97: pi[j] = c; c += 1
    return pi
order = [3, 0, 6, 1, 5, 2, 4]
pi = columnar_pi(7, order)
mid = quag3_enc(PT, "ABSCISSA")
ct = [""]*97
for j in range(97): ct[pi[j]] = mid[j]
ctA = "".join(ct)
# model B: transpose (decimation) then substitute Beaufort std key PALIMPSEST over cipher index
pi2 = [(11*j + 5) % 97 for j in range(97)]
tr = [""]*97
for j in range(97): tr[pi2[j]] = PT[j]
ctB = beau_std("".join(tr), "PALIMPSEST")
src = open("tcheck.c").read()
for name, ct in (("A", ctA), ("B", ctB)):
    open(f"work/tcheck_{name}.c", "w").write(src.replace(K4, ct))
    subprocess.check_call(["gcc", "-O3", "-o", f"work/tcheck_{name}", f"work/tcheck_{name}.c"])
r = subprocess.run(["./work/tcheck_A", "columnar", "7", "7"], capture_output=True, text=True)
print("planted A (Quagmire III ABSCISSA + columnar w7):", r.stdout[:160].replace("\n", " | "), r.stderr.strip().split("\n")[-1])
r = subprocess.run("./work/tcheck_B perms < work/perms.bin", shell=True, capture_output=True, text=True)
print("planted B (decimation + Beaufort PALIMPSEST):", r.stdout[:160].replace("\n", " | "), r.stderr.strip().split("\n")[-1])
