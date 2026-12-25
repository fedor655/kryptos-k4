# -*- coding: utf-8 -*-
"""Kryptos K4 round 4: keys taken from the sculpture itself, two-keyword keys, polynomial keys.

Validation first: the transcript must decrypt K1 (PALIMPSEST) and K2 (ABSCISSA), and a
double grid rotation must turn K3 into English - this also validates the rotation code
on real Sanborn data.
"""
import itertools
import math
import string

import numpy as np

import ngram

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
LEFT = """EMUFPHZLRFAXYUSDJKZLDKRNSHGNFIVJ
YQTQUXQBQVYUVLLTREVJYQTMKYRDMFD
VFPJUDEEHZWETZYVGWHKKQETGFQJNCE
GGWHKK?DQMCPFQZDQMMIAGPFXHQRLG
TIMVMZJANQLVKQEDAGDVFRPJUNGEUNA
QZGZLECGYUXUEENJTBJLBQCRTBJDFHRR
YIZETKZEMVDUFKSJHKFWHKUWQLSZFTI
HHDDDUVH?DWKBFUFPWNTDFIYCUQZERE
EVLDKFEZMOQQJLTTUGSYQPFEUNLAVIDX
FLGGTEZ?FKZBSFDQVGOGIPUFXHHDRKF
FHQNTGPUAECNUVPDJMQCLQUMUNEDFQ
ELZZVRRGKFFVOEEXBDMVPNFQXEZLGRE
DNQFMPNZGLFLPMRJQYALMGNUVPDXVKP
DQUMEBEDMHDAFMJGZNUPLGEWJLLAETG
ENDYAHROHNLSRHEOCPTEOIBIDYSHNAIA
CHTNREYULDSLLSLLNOHSNOSMRWXMNE
TPRNGATIHNRARPESLNNELEBLPIIACAE
WMTWNDITEENRAHCTENEUDRETNHAEOE
TFOLSEDTIWENHAEIOYTEYQHEENCTAYCR
EIFTBRSPAMHHEWENATAMATEGYEERLB
TEEFOASFIOTUETUAEOTOARMAEERTNRTI
BSEDDNIAAHTTMSTEWPIEROAGRIEWFEB
AECTDDHILCEIHSITEGOEAOSDDRYDLORIT
RKLMLEHAGTDHARDPNEOHMGFMFEUHE
ECDMRIPFEIMEHNLSSTTRTVDOHW?OBKR
UOXOGHULBSOLIFBBWFLRVQQPRNGKSSO
TWTQSJQSSEKZZWATJKLUDIAWINFBNYP
VTTMZFPKWGDKZXTJCDIGKUHUAUEKCAR""".split("\n")
TABLEAU = """ABCDEFGHIJKLMNOPQRSTUVWXYZABCD
AKRYPTOSABCDEFGHIJLMNQUVWXZKRYP
BRYPTOSABCDEFGHIJLMNQUVWXZKRYPT
CYPTOSABCDEFGHIJLMNQUVWXZKRYPTO
DPTOSABCDEFGHIJLMNQUVWXZKRYPTOS
ETOSABCDEFGHIJLMNQUVWXZKRYPTOSA
FOSABCDEFGHIJLMNQUVWXZKRYPTOSAB
GSABCDEFGHIJLMNQUVWXZKRYPTOSABC
HABCDEFGHIJLMNQUVWXZKRYPTOSABCD
IBCDEFGHIJLMNQUVWXZKRYPTOSABCDE
JCDEFGHIJLMNQUVWXZKRYPTOSABCDEF
KDEFGHIJLMNQUVWXZKRYPTOSABCDEFG
LEFGHIJLMNQUVWXZKRYPTOSABCDEFGH
MFGHIJLMNQUVWXZKRYPTOSABCDEFGHI
NGHIJLMNQUVWXZKRYPTOSABCDEFGHIJL
OHIJLMNQUVWXZKRYPTOSABCDEFGHIJL
PIJLMNQUVWXZKRYPTOSABCDEFGHIJLM
QJLMNQUVWXZKRYPTOSABCDEFGHIJLMN
RLMNQUVWXZKRYPTOSABCDEFGHIJLMNQ
SMNQUVWXZKRYPTOSABCDEFGHIJLMNQU
TNQUVWXZKRYPTOSABCDEFGHIJLMNQUV
UQUVWXZKRYPTOSABCDEFGHIJLMNQUVW
VUVWXZKRYPTOSABCDEFGHIJLMNQUVWX
WVWXZKRYPTOSABCDEFGHIJLMNQUVWXZ
XWXZKRYPTOSABCDEFGHIJLMNQUVWXZK
YXZKRYPTOSABCDEFGHIJLMNQUVWXZKR
ZZKRYPTOSABCDEFGHIJLMNQUVWXZKRY
ABCDEFGHIJKLMNOPQRSTUVWXYZABCD""".split("\n")
MORSE = ("EEVIRTUALLYEEEEEEEINVISIBLE" "DIGETALEEEINTERPRETATIT" "EESHADOWEEFORCESEEEEE"
         "LUCIDEEEMEMORYE" "TISYOURPOSITIONE" "SOS" "RQ")

full = "".join(LEFT)
k4_start = full.index("?OBKR") + 1
K4 = full[k4_start:]
assert K4 == ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
              "MZFPKWGDKZXTJCDIGKUHUAUEKCAR"), "transcript K4 mismatch"
K1_CT = "".join(LEFT[:2])
K2_CT = "".join(LEFT[2:14])
K3_CT = full[len(K1_CT) + len(K2_CT):k4_start]
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = sorted(CRIB)
KEY = {"Vigenere": lambda c, p: (c - p) % 26, "Beaufort": lambda c, p: (c + p) % 26,
       "VarBeaufort": lambda c, p: (p - c) % 26}
ENC = {"Vigenere": lambda p, k: (p + k) % 26, "Beaufort": lambda p, k: (k - p) % 26,
       "VarBeaufort": lambda p, k: (p - k) % 26}


def hdr(t):
    print("\n" + "=" * 76 + "\n" + t + "\n" + "=" * 76, flush=True)


def quag_dec(ct, key):
    out, j = [], 0
    for ch in ct:
        if ch == "?":
            continue
        out.append(KA[(KA.index(ch) - KA.index(key[j % len(key)])) % 26])
        j += 1
    return "".join(out)


hdr("0. Transcript validation")
print("K1 (PALIMPSEST):", quag_dec(K1_CT, "PALIMPSEST")[:63])
print("K2 (ABSCISSA)  :", quag_dec(K2_CT, "ABSCISSA")[:80], "...")
print("K2 ending      :", quag_dec(K2_CT, "ABSCISSA")[-30:])
print(f"K3 ciphertext: {len(K3_CT)} chars incl. '?': {K3_CT.count('?')}")


def rot_src(n, w, cw):
    rows = -(-n // w)
    cols = range(w) if cw else range(w - 1, -1, -1)
    return [r * w + c for c in cols for r in (range(rows - 1, -1, -1) if cw else range(rows)) if r * w + c < n]


best = (-1e9,)
for text in (K3_CT, K3_CT.replace("?", "")):
    n = len(text)
    singles = [((w, cw), rot_src(n, w, cw)) for w in range(2, n // 2 + 1) for cw in (True, False)]
    for (k1, s1) in singles:
        for (k2, s2) in singles:
            src = [s1[i] for i in s2]
            for direction in ("fwd", "inv"):
                if direction == "fwd":
                    out = "".join(text[i] for i in src)
                else:
                    o = [None] * n
                    for j, i in enumerate(src):
                        o[i] = text[j]
                    out = "".join(o)
                letters = out.replace("?", "")
                sc = ngram.score(letters[:120])
                if sc > best[0]:
                    best = (sc, n, k1, k2, direction, out)
sc, n, k1, k2, d, out = best
print(f"K3 best double rotation: len {n}, rot1 {k1}, rot2 {k2}, {d}, score(120) {sc:.1f}")
print("   ", out[:110])

# ---------------------------------------------------------------- running keys
hdr("1. Running key taken from the sculpture itself (every offset, fwd & reversed)")
rows_tab = TABLEAU
sources = {
    "left side K1-K3 ciphertext": full[:k4_start].replace("?", ""),
    "left side incl. K4": full.replace("?", ""),
    "tableau by rows": "".join(rows_tab),
    "tableau rows w/o labels": "".join(r[1:] if r[0] != "A" or len(r) > 30 else r for r in rows_tab),
    "tableau by columns": "".join(r[c] for c in range(32) for r in rows_tab if c < len(r)),
    "Morse phrases": MORSE,
    "Morse without E fillers": "VIRTUALLYINVISIBLEDIGETALINTERPRETATITSHADOWFORCESLUCIDMEMORYTISYOURPOSITIONSOSRQ",
}
sources.update({k + " (reversed)": v[::-1] for k, v in list(sources.items())})
layouts = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA->AZ": (KA, AZ), "AZ->KA": (AZ, KA)}
trials, top = 0, []
for sn, S in sources.items():
    L = len(S)
    for ln, (PA, CA) in layouts.items():
        for m, g in KEY.items():
            ks = [g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS]
            for KN in {AZ, CA, PA}:
                Sidx = [KN.index(ch) for ch in S]
                for o in range(L):
                    sc = sum(Sidx[(o + i) % L] == k for i, k in zip(POS, ks))
                    trials += 1
                    top.append((sc, sn, ln, m, o))
top.sort(reverse=True)
q = 1 / 26
p_ge = lambda k: sum(math.comb(24, j) * q ** j * (1 - q) ** (24 - j) for j in range(k, 25))
print(f"{trials:,} trials; best {top[0][0]}/24; chance expectation of >= {top[0][0]}: {trials * p_ge(top[0][0]):.1f}")
for t in top[:3]:
    print("  ", t)

# ---------------------------------------------------------------- two periodic keys, same alphabet
hdr("2. Sum of two periodic keys in the SAME alphabet (k_i = a[i%p1] + b[i%p2]), p1,p2 <= 20, exact")


def two_key_same(A, m, p1, p2):
    adj = {}
    for i in POS:
        k = KEY[m](A.index(K4[i]), A.index(CRIB[i]))       # a + b = k (mod 26)
        u, v = ("a", i % p1), ("b", i % p2)
        adj.setdefault(u, []).append((v, k))
        adj.setdefault(v, []).append((u, k))
    seen, checks = {}, 0
    for start in adj:
        if start in seen:
            continue
        seen[start] = 0
        stack, comp, ok = [start], [start], True
        while stack:
            u = stack.pop()
            for v, k in adj[u]:
                val = (k - seen[u]) % 26
                if v in seen:
                    if seen[v] != val:
                        return False, None
                else:
                    seen[v] = val
                    stack.append(v)
                    comp.append(v)
        checks += sum(len(adj[u]) for u in comp) // 2 - len(comp) + 1
    return True, checks


hits, weak, n = [], 0, 0
for an, A in (("AZ", AZ), ("KA", KA)):
    for m in KEY:
        for p1 in range(1, 21):
            for p2 in range(p1, 21):
                n += 1
                ok, checks = two_key_same(A, m, p1, p2)
                if ok:
                    (hits.append((an, m, p1, p2, checks)) if checks >= 6 else None)
                    weak += checks < 6
print(f"{n} (alphabet, model, p1, p2) combos; consistent with >=6 checks: {hits or 'NONE'}; too weak: {weak}")

# ---------------------------------------------------------------- polynomial keys
hdr("3. Polynomial keystreams k_i = a + b*i + c*i^2 + d*i^3 (mod 26), i 0- or 1-based")
hits = []
for an, A in (("AZ", AZ), ("KA", KA)):
    for m in KEY:
        ks = np.array([KEY[m](A.index(K4[i]), A.index(CRIB[i])) for i in POS])
        for base in (0, 1):
            x = np.array(POS) + base
            for c in range(26):
                for d in range(26):
                    rest = (ks - c * x ** 2 - d * x ** 3) % 26      # must equal a + b*x
                    # solve a, b from first two points by brute force over b
                    for b in range(26):
                        a = (rest[0] - b * x[0]) % 26
                        if np.all((a + b * x) % 26 == rest):
                            hits.append((an, m, base, a, b, c, d))
print("consistent polynomial keys (degree <= 3):", hits or "NONE")
