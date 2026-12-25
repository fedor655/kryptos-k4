"""Key-text candidates derived from the sculpture itself (+ decimations, cyclic extension)."""
from kdata import *
texts = {}
def add(name, s):
    s = "".join(ch for ch in s if ch.isalpha())
    if len(s) >= 2: texts[name] = s
add("K1PT", K1PT); add("K2PT", K2PT); add("K3PT", K3PT)
K2PTfix = K2PT.replace("IDBYROWS", "XLAYERTWO")
add("K2PTfix", K2PTfix)
add("K123PT", K1PT + K2PT + K3PT); add("K123PTfix", K1PT + K2PTfix + K3PT)
add("K1CT", K1); add("K2CT", K2); add("K3CT", K3); add("ALLCT", ALLCT); add("K4", K4)
add("K123CT", ALLCT[:-97])
rows = [r[1:] for r in TABLEAU[1:-1]]
add("TAB_rows", "".join(rows)); add("TAB_rows_lbl", "".join(TABLEAU[1:-1])); add("TAB_all", "".join(TABLEAU))
add("TAB_rows26", "".join(r[:26] for r in rows))
add("TAB_cols", "".join(rows[r][c] for c in range(30) for r in range(26)))
add("TAB_cols26", "".join(rows[r][c] for c in range(26) for r in range(26)))
add("TAB_diag", "".join(rows[r][(r*k) % 26] for k in range(26) for r in range(26)))
add("MORSE", "".join(MORSE)); add("MORSE_E", MORSE_E)
add("KA", KA); add("STD", STD)
# sculpture layout: cipher side rows interleaved with tableau rows etc.
add("CT_cols", "".join(ROWS[r][c] for c in range(32) for r in range(28) if c < len(ROWS[r])))
kw = """KRYPTOS PALIMPSEST ABSCISSA BERLIN CLOCK BERLINCLOCK EAST NORTHEAST EASTNORTHEAST WELTZEITUHR ALEXANDERPLATZ
URANIA MENGENLEHREUHR SANBORN SCHEIDT WEBSTER LANGLEY SHADOW IQLUSION ILLUSION UNDERGRUUND UNDERGROUND DESPARATLY
DESPERATELY DIGETAL DIGITAL LUCIDMEMORY SHADOWFORCES VIRTUALLYINVISIBLE TISYOURPOSITION HOWARDCARTER TUTANKHAMUN
EGYPT CAIRO GIZA PYRAMID SPHINX NILE LODESTONE COMPASS MAGNETIC POINT LAYERTWO XLAYERTWO IDBYROWS INTERPRETATIU
INTERPRETATION CENTRALINTELLIGENCEAGENCY WHOKNOWSTHEEXACTLOCATION ONLYWW WILLIAMWEBSTER BERLINWALL CHECKPOINTCHARLIE
WORLDCLOCK WORLDTIMECLOCK EDSCHEIDT JIMSANBORN KRYPTOSABCDEFGHIJLMNQUVWXZ NOVEMBER NINETEENEIGHTYNINE
NINETEENEIGHTYSIX MESSAGE DELIVERINGAMESSAGE CANYOUSEEANYTHING WONDERFULTHINGS YESWONDERFULTHINGS""".split()
for w in kw: add("KW_" + w, w)
out = []
for name, s in texts.items():
    base = s if len(s) >= 200 else s * (200 // len(s) + 2)
    out.append((name, base))
    if len(s) <= 1200:
        n = len(s)
        for d in range(2, 60):
            # decimation over the cyclic text (only meaningful if gcd(d,n)==1) and plain skip-read
            from math import gcd
            if gcd(d, n) == 1:
                out.append((f"{name}_cycdec{d}", "".join(s[(i*d) % n] for i in range(max(n, 200)))))
            for st in range(d):
                sk = s[st::d]
                if len(sk) >= 74: out.append((f"{name}_skip{d}_{st}", sk))
with open("work/sculpt_keys.txt", "w") as f:
    for name, s in out: f.write(s + "\n")
with open("work/sculpt_keys.idx", "w") as f:
    pos = 0
    for name, s in out:
        f.write(f"{pos}\t{name}\n"); pos += len(s) + 1
print(len(out), "key texts,", sum(len(s) for _, s in out), "letters")
