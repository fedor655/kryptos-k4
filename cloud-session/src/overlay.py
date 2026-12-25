"""'LAYER TWO' test: key letter for each K4 letter = the letter at the corresponding cell of another layer
(tableau side or the cipher side itself), under shifts / mirror / flips. Direct + mask-agnostic checks."""
import itertools
from kdata import *
from baseline import MODELS, POS, ALPHAS
# cell coordinates of K4 letters on the cipher side
cells = {}
r0 = 24
row = ROWS[24]; start = row.index("?") + 1
k = 0
for c in range(start, len(row)): cells[k] = (24, c); k += 1
for r in (25, 26, 27):
    for c in range(len(ROWS[r])): cells[k] = (r, c); k += 1
assert k == 97 and all(ROWS[cells[i][0]][cells[i][1]] == K4[i] for i in range(97))
layers = {
    "tableau": TABLEAU,                                  # 28 rows, col 0 = row label / blank
    "tableau_nolabel": [r[1:] for r in TABLEAU],
    "cipher": ROWS,
    "cipher_rightaligned": [r.rjust(33) for r in ROWS],
    "tableau_rightaligned": [r.rjust(32) for r in TABLEAU],
}
def get(layer, r, c):
    if 0 <= r < len(layer) and 0 <= c < len(layer[r]):
        ch = layer[r][c]
        return ch if ch.isalpha() else None
    return None
hits = []; n = 0
for lname, layer in layers.items():
    H = len(layer); W = max(len(x) for x in layer)
    for fv, fh in itertools.product((0, 1), (0, 1)):
        for dr in range(-H, H + 1):
            for dc in range(-W, W + 1):
                key = {}
                ok = True
                for i in POS:
                    r, c = cells[i]
                    rr = (H - 1 - r) if fv else r
                    cc = (W - 1 - c) if fh else c
                    ch = get(layer, rr + dr, cc + dc)
                    if ch is None: ok = False; break
                    key[i] = ch
                if not ok: continue
                n += 1
                tag = (lname, fv, fh, dr, dc)
                for mname, sh in MODELS.items():
                    for an, al in ALPHAS.items():
                        m = sum(al.index(key[i]) == sh[i] for i in POS)
                        if m >= 8: hits.append((m, "DIRECT", mname, an) + tag)
                    # KMASK: key letter -> shift injective function
                    f = {}; g = {}; good = True
                    for i in POS:
                        if f.setdefault(key[i], sh[i]) != sh[i] or g.setdefault(sh[i], key[i]) != key[i]: good = False; break
                    if good: hits.append((24, "KMASK", mname) + tag)
                for ca, ka, sg in itertools.product(ALPHAS.values(), ALPHAS.values(), (1, -1)):
                    f = {}; g = {}; good = True
                    for i in POS:
                        v = (ca.index(K4[i]) + sg * ka.index(key[i])) % 26
                        if f.setdefault(KNOWN[i], v) != v or g.setdefault(v, KNOWN[i]) != KNOWN[i]: good = False; break
                    if good: hits.append((24, "PMASK") + tag)
                    f = {}; g = {}; good = True
                    for i in POS:
                        v = (ca.index(KNOWN[i]) + sg * ka.index(key[i])) % 26
                        if f.setdefault(K4[i], v) != v or g.setdefault(v, K4[i]) != K4[i]: good = False; break
                    if good: hits.append((24, "CMASK") + tag)
print("overlay placements with all 24 crib cells covered:", n)
hits.sort(reverse=True)
print("hits (DIRECT with >=8 of 24 matching, or any mask-consistent):", len(hits))
for h in hits[:15]: print(h)
