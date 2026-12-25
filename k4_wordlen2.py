# -*- coding: utf-8 -*-
"""Word-length keys with the published word divisions of K1-K3 and the Morse phrases (X separators kept as
words or dropped).  key_i = a*len or a*start (mod 26); one arbitrary alphabet allowed."""
import io
from contextlib import redirect_stdout

import numpy as np

with redirect_stdout(io.StringIO()):
    src = open("k4_routes.py", encoding="utf-8").read().split("panels = {")[0]
    ns = {}
    exec(src, ns)
check, POS = ns["check"], ns["POS"]
TXT = {
 "K1": "BETWEEN SUBTLE SHADING AND THE ABSENCE OF LIGHT LIES THE NUANCE OF IQLUSION",
 "K2": "IT WAS TOTALLY INVISIBLE HOWS THAT POSSIBLE THEY USED THE EARTHS MAGNETIC FIELD X THE INFORMATION WAS "
       "GATHERED AND TRANSMITTED UNDERGRUUND TO AN UNKNOWN LOCATION X DOES LANGLEY KNOW ABOUT THIS THEY SHOULD ITS "
       "BURIED OUT THERE SOMEWHERE X WHO KNOWS THE EXACT LOCATION ONLY WW THIS WAS HIS LAST MESSAGE X THIRTY EIGHT "
       "DEGREES FIFTY SEVEN MINUTES SIX POINT FIVE SECONDS NORTH SEVENTY SEVEN DEGREES EIGHT MINUTES FORTY FOUR "
       "SECONDS WEST X LAYER TWO",
 "K3": "SLOWLY DESPARATLY SLOWLY THE REMAINS OF PASSAGE DEBRIS THAT ENCUMBERED THE LOWER PART OF THE DOORWAY WAS "
       "REMOVED WITH TREMBLING HANDS I MADE A TINY BREACH IN THE UPPER LEFT HAND CORNER AND THEN WIDENING THE HOLE A "
       "LITTLE I INSERTED THE CANDLE AND PEERED IN THE HOT AIR ESCAPING FROM THE CHAMBER CAUSED THE FLAME TO FLICKER "
       "BUT PRESENTLY DETAILS OF THE ROOM WITHIN EMERGED FROM THE MIST X CAN YOU SEE ANYTHING Q",
 "morse": "VIRTUALLY INVISIBLE DIGETAL INTERPRETATIT SHADOW FORCES LUCID MEMORY T IS YOUR POSITION SOS RQ",
}
TXT["K1K2K3"] = " ".join(TXT[k] for k in ("K1", "K2", "K3"))
P = np.array(POS)
hits, total = [], 0
for name, t in TXT.items():
    for dropx in (False, True):
        ws = [w for w in t.split() if not (dropx and w in ("X", "Q"))]
        lens = [len(w) for w in ws]
        starts = list(np.cumsum([0] + lens[:-1]))
        for kind, vals in (("lengths", lens), ("starts", starts)):
            for rev in (False, True):
                v = np.array(vals[::-1] if rev else vals) % 26
                v2 = np.concatenate([v] * (200 // len(v) + 2))
                nn = len(v)
                base = v2[np.arange(nn)[:, None] + P[None, :]]
                for a in range(1, 26):
                    ok = check((a * base) % 26)
                    total += nn
                    hits += [(name, dropx, kind, rev, a, int(o)) for o in np.nonzero(ok)[0][:3]]
print(f"settings: {total:,} (x 8 combos); consistent: {hits[:10] if hits else 'NONE'}")
