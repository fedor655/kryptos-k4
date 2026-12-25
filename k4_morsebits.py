# -*- coding: utf-8 -*-
"""Key from the Morse panel as BINARY (dot=0, dash=1; also the opposite): (a) per Morse letter, value of its pattern
(with a leading 1, or plain), (b) number of elements per letter, (c) the concatenated dot/dash stream cut into chunks
of 2..5 bits (any phase).  key_i = a*val[off+i] (mod 26), all offsets, both reading directions, multiplier a 1..25.
One arbitrary alphabet allowed (Quagmire I/II AZ/KA) -> covers the standard tableaux."""
import io
from contextlib import redirect_stdout

import numpy as np

from kryptos_text import MORSE
with redirect_stdout(io.StringIO()):
    src = open("k4_routes.py", encoding="utf-8").read().split("panels = {")[0]
    ns = {}
    exec(src, ns)
check, POS = ns["check"], ns["POS"]
CODE = {"A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.", "G": "--.", "H": "....", "I": "..",
        "J": ".---", "K": "-.-", "L": ".-..", "M": "--", "N": "-.", "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.",
        "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-", "Y": "-.--", "Z": "--.."}
text = "".join(ch for ch in "".join(MORSE) if ch.isalpha())
seqs = {}
for inv in (False, True):
    bits = lambda pat: [(1 if c == "-" else 0) ^ inv for c in pat]
    seqs[f"pattern+lead1 inv{inv}"] = [int("1" + "".join(map(str, bits(CODE[c]))), 2) for c in text]
    seqs[f"pattern plain inv{inv}"] = [int("".join(map(str, bits(CODE[c]))), 2) for c in text]
    stream = [b for c in text for b in bits(CODE[c])]
    for n in range(2, 6):
        for ph in range(n):
            s = stream[ph:]
            seqs[f"stream {n}-bit phase{ph} inv{inv}"] = [int("".join(map(str, s[k:k + n])), 2) for k in range(0, len(s) - n + 1, n)]
seqs["elements per letter"] = [len(CODE[c]) for c in text]
P = np.array(POS)
hits, total = [], 0
for name, vals in seqs.items():
    for rev in (False, True):
        v = np.array(vals[::-1] if rev else vals)
        v2 = np.concatenate([v] * (200 // len(v) + 2))
        n = len(v)
        base = v2[np.arange(n)[:, None] + P[None, :]]
        for a in range(1, 26):
            ok = check((a * base) % 26)
            total += n
            for off in np.nonzero(ok)[0][:3]:
                hits.append((name, rev, a, int(off)))
print(f"Morse letters: {len(text)}; key sequences: {len(seqs)}; settings: {total:,} (x 8 combos)")
print("consistent:", hits[:10] if hits else "NONE")
