# -*- coding: utf-8 -*-
"""Key = WORD LENGTHS of a known text (K1, K2, K3 plaintexts, Morse phrases): key_i = a*len_{off+i} (+const, absorbed),
also cumulative lengths (word start positions).  Word segmentation of the unspaced texts by dictionary DP.
One arbitrary alphabet allowed (covers standard tableaux)."""
import io
import math
from contextlib import redirect_stdout

import numpy as np

with redirect_stdout(io.StringIO()):
    import k4_panel_overlay as PO
    src = open("k4_routes.py", encoding="utf-8").read().split("panels = {")[0]
    ns = {}
    exec(src, ns)
check, POS = ns["check"], ns["POS"]
words = {ln.split("\t")[0].strip() for ln in open("vocab.txt", encoding="utf-8")}
words |= {w.strip() for w in open("vocab_extra.txt", encoding="utf-8")}
words |= set("IQLUSION UNDERGRUUND DESPARATLY WW X Q LANGLEY ID BY ROWS LAYER TWO".split())
words = {w for w in words if w.isalpha() and (len(w) > 1 or w in ("A", "I", "X", "Q"))}


def segment(t):
    n = len(t)
    best = [(0.0, None)] + [(-math.inf, None)] * n
    for i in range(1, n + 1):
        for j in range(max(0, i - 16), i):
            w = t[j:i]
            if best[j][0] > -math.inf:
                sc = best[j][0] + (math.log(len(w)) - 2.0 if w in words else -12.0 - len(w))
                if sc > best[i][0]:
                    best[i] = (sc, j)
    out, i = [], n
    while i > 0:
        j = best[i][1]
        if j is None:
            return None
        out.append(t[j:i]); i = j
    return out[::-1]


texts = {"K1": PO.K1, "K2": PO.k2p.replace("?", ""), "K3": PO.K3,
         "morse": "VIRTUALLYINVISIBLEDIGETALINTERPRETATITSHADOWFORCESLUCIDMEMORYTISYOURPOSITIONSOSRQ"}
P = np.array(POS)
hits, total = [], 0
for name, t in texts.items():
    seg = segment(t)
    if not seg:
        print(name, "could not be segmented"); continue
    print(f"{name}: {len(seg)} words, e.g. {' '.join(seg[:12])}")
    lens = [len(w) for w in seg]
    cum = list(np.cumsum([0] + lens[:-1]) % 26)
    for kind, vals in (("lengths", lens), ("word starts", cum)):
        for rev in (False, True):
            v = np.array(vals[::-1] if rev else vals)
            v2 = np.concatenate([v] * (200 // len(v) + 2))
            nn = len(v)
            base = v2[np.arange(nn)[:, None] + P[None, :]]
            for a in range(1, 26):
                ok = check((a * base) % 26)
                total += nn
                hits += [(name, kind, rev, a, int(o)) for o in np.nonzero(ok)[0][:3]]
print(f"settings: {total:,} (x 8 combos); consistent: {hits[:10] if hits else 'NONE'}")
