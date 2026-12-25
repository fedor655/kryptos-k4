# -*- coding: utf-8 -*-
"""Controls for q4ic.js: English plaintexts with the K4 cribs at the K4 positions, two random alphabets,
random periodic key.  Reports how many letters the solver recovers, and the true solution's stage-1 score."""
import json
import random
import string
import subprocess
import sys

AZ = string.ascii_uppercase
P_TEXTS = [
    "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER",
]
import k4_panel_overlay as PO  # noqa: E402  (K3 plaintext as English source for more controls)
src = PO.K3.replace("?", "")
rnd = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
for _ in range(3):
    st = rnd.randrange(0, len(src) - 97)
    t = list(src[st:st + 97])
    for i, ch in enumerate("EASTNORTHEAST"):
        t[21 + i] = ch
    for i, ch in enumerate("BERLINCLOCK"):
        t[63 + i] = ch
    P_TEXTS.append("".join(t))

L = int(sys.argv[1]) if len(sys.argv) > 1 else 8
for ti, pt in enumerate(P_TEXTS[:int(sys.argv[3]) if len(sys.argv) > 3 else 2]):
    a = list(range(26)); rnd.shuffle(a)
    b = list(range(26)); rnd.shuffle(b)
    binv = {v: y for y, v in enumerate(b)}
    k = [rnd.randrange(26) for _ in range(L)]
    ct = "".join(AZ[binv[(a[AZ.index(ch)] + k[i % L]) % 26]] for i, ch in enumerate(pt))
    out = subprocess.run(["node", "q4ic.js", ct, str(L), sys.argv[4] if len(sys.argv) > 4 else "6", "2000000", "3000000", str(17 + ti), "0.5", sys.argv[5] if len(sys.argv) > 5 else "4"],
                         capture_output=True, text=True).stdout.splitlines()
    best = json.loads(out[-1][5:])
    ok = sum(x == y for x, y in zip(best["pt"], pt))
    # true stage-1 objective for reference
    z = [(b[AZ.index(c)] - k[i % L]) % 26 for i, c in enumerate(ct)]
    ic = sum(z.count(v) * (z.count(v) - 1) for v in range(26))
    bgs = [z[i] * 26 + z[i + 1] for i in range(96)]
    bc = sum(bgs.count(v) * (bgs.count(v) - 1) for v in set(bgs))
    print(f"control {ti} L={L}: recovered {ok}/97; solver stage1 {best['stage1']:.1f} (viol {best['viol1']}), "
          f"TRUE stage1 {ic + 0.5 * bc:.1f}; quadgram {best['s3']:.1f}")
    print("   got :", best["pt"]); print("   true:", pt)
