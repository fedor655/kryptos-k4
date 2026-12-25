# -*- coding: utf-8 -*-
"""Stronger Q4 'signature' test with the Wikipedia quadgram model: K4 vs random ciphertext vs a true Q4 control,
periods 8 and 13, 14 processes x 16 replicas x 600 rounds each.  Results appended to q4_signature_wiki.txt."""
import json
import os
import random
import string
import subprocess
import time

from kryptos_text import K4

AZ = string.ascii_uppercase
CRIBPOS = set(range(21, 34)) | set(range(63, 74))
env = dict(os.environ, Q4_QUAD="quadgrams_wiki.f32")
pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
out = open("q4_signature_wiki.txt", "a", encoding="utf-8")
for L in (8, 13):
    rnd = random.Random(500 + L)
    a = list(range(26)); rnd.shuffle(a); b = list(range(26)); rnd.shuffle(b)
    binv = {v: y for y, v in enumerate(b)}; k = [rnd.randrange(26) for _ in range(L)]
    texts = {"K4": K4,
             "random": "".join(K4[i] if i in CRIBPOS else rnd.choice(AZ) for i in range(97)),
             "true-Q4": "".join(AZ[binv[(a[AZ.index(ch)] + k[i % L]) % 26]] for i, ch in enumerate(pt))}
    for tag, ct in texts.items():
        t0 = time.time()
        ps = [subprocess.Popen(["node", "q4pt.js", ct, str(L), "16", "600", "20000", str(8000 + 31 * j)],
                               stdout=subprocess.PIPE, text=True, env=env) for j in range(14)]
        res = sorted((json.loads(p.communicate()[0]) for p in ps), key=lambda r: r["e"])
        line = f"L={L} {tag}: best {[round(r['e'], 1) for r in res[:4]]} ({time.time() - t0:.0f}s)  {res[0]['pt']}"
        print(line, flush=True); out.write(line + "\n"); out.flush()
