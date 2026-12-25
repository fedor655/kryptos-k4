# -*- coding: utf-8 -*-
"""Extra 'surface' cribs: K3 ends with Carnarvon's question CAN YOU SEE ANYTHING?; Carter's famous reply is
YES, WONDERFUL THINGS.  If K4 continues K3, its opening may be YESWONDERFULTHINGS.  With extra known letters the
most general periodic families become testable:
  G  = general periodic (ANY alphabet per slot): within a slot p->c must be a bijection
  Q1/Q2 = one arbitrary alphabet + AZ/KA (union-find)
  S  = 12 standard tableaux
Null: the same hypothesis with random letters in place of the extra crib."""
import itertools
import random
import string

import k4_q12_arbitrary as Q12
from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
BASE = dict(Q12.CRIB)
TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
FORMS = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}


def general_ok(crib, L):
    checks = 0
    for s in range(L):
        f, g = {}, {}
        for i in sorted(crib):
            if i % L != s:
                continue
            p, c = crib[i], K4[i]
            if p in f or c in g:
                checks += 1
                if f.get(p, c) != c or g.get(c, p) != p:
                    return False, checks
            f[p] = c; g[c] = p
    return True, checks


def standard_ok(crib, L):
    out = []
    for (tn, (PA, CA)), (fn, gf) in itertools.product(TABLES.items(), FORMS.items()):
        slot, ok = {}, True
        for i in sorted(crib):
            k = gf(CA.index(K4[i]), PA.index(crib[i]))
            if slot.setdefault(i % L, k) != k:
                ok = False; break
        if ok:
            out.append(f"{tn}/{fn}")
    return out


def q12_ok(crib, L):
    Q12.CRIB = crib; Q12.POS = sorted(crib)
    res = []
    for tn, T in (("AZ", AZ), ("KA", KA)):
        for side in ("Q1", "Q2"):
            E, lt = Q12.edges_for(K4, side, T, lambda i: (("S", i % L), 0))
            if Q12.consistent(E, lt) and Q12.checks(E, lt) >= 3:
                res.append(f"{side}/{tn}")
    Q12.CRIB = BASE; Q12.POS = sorted(BASE)
    return res


def survey(extra_word, off):
    crib = dict(BASE)
    for t, ch in enumerate(extra_word):
        crib[off + t] = ch
    rows = []
    for L in range(1, 49):
        ok, ch = general_ok(crib, L)
        if ok and ch >= 6:
            rows.append((L, "G", ch))
        for v in standard_ok(crib, L):
            rows.append((L, v, None))
        for v in q12_ok(crib, L):
            rows.append((L, v, None))
    return rows


rnd = random.Random(4)
for word in ("YESWONDERFULTHINGS", "WONDERFULTHINGS", "XYESWONDERFULTHINGS", "YESXWONDERFULTHINGS"):
    for off in range(0, 21 - len(word) + 1):
        rows = survey(word, off)
        G = [r for r in rows if r[1] == "G"]
        other = [r for r in rows if r[1] != "G"]
        null = []
        for _ in range(40):
            fake = "".join(rnd.choice(AZ) for _ in word)
            null.append(sum(1 for r in survey(fake, off) if r[1] == "G"))
        print(f"{word}@{off}: general-periodic periods alive with >=6 checks: {[(r[0], r[2]) for r in G]}"
              f" (random words: mean {sum(null) / len(null):.1f} such periods); standard/Q1/Q2 alive: {other[:6] or 'none'}")
