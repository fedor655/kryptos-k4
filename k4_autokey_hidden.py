# -*- coding: utf-8 -*-
"""Autokey with ONE hidden (hand-made) alphabet, exact, all 11 table layouts x Vig/Beau/VBeau:
  ciphertext autokey: k_j = c_{j-L}  (every crib position with j-L >= 0 gives an equation; L = 1..63)
  plaintext  autokey: k_j = p_{j-L}  (only crib positions whose p_{j-L} is itself a known clue letter)
Uses only the positions where the key letter is known; reports decisive checks (>= 14 equations) separately."""
import k4_rk_hidden_exact as X

SIGNS = X.SIGNS


def equations_known(keyletters, layout, form):
    cC, cP, cK = SIGNS[form]
    letters, rows = [], []
    for j, k in keyletters.items():
        coef, const = {}, 0
        for role, ch, sgn in (("P", X.CRIB[j], cP), ("C", X.K4[j], cC), ("K", k, cK)):
            al = layout["PCK".index(role)]
            if al == "A":
                coef[ch] = coef.get(ch, 0) + sgn
            else:
                const += sgn * X.FIX[al][ch]
        for ch in coef:
            if ch not in letters:
                letters.append(ch)
        rows.append((coef, -const))
    return [([r[0].get(ch, 0) for ch in letters], r[1]) for r in rows], len(letters), letters


if __name__ == "__main__":
    res = []
    for kind in ("cipher", "plain"):
        for L in range(1, 97):
            if kind == "cipher":
                kl = {j: X.K4[j - L] for j in X.POS if j - L >= 0}
            else:
                kl = {j: X.CRIB[j - L] for j in X.POS if (j - L) in X.CRIB}
            if len(kl) < 6:
                continue
            for lay in X.LAYOUTS:
                for form in ("Vig", "Beau", "VBeau"):
                    rows, nv, letters = equations_known(kl, lay, form)
                    r = X.injective_solution(rows, nv)
                    res.append((kind, L, len(kl), lay, form, r is not None and r != "undetermined", r == "undetermined"))
    dec = [r for r in res if r[2] >= 14]
    print(f"configurations: {len(res)}; with >= 14 known key letters: {len(dec)}")
    print("  passing among decisive:", [(r[0], r[1], r[2], r[3], r[4]) for r in dec if r[5]] or "NONE",
          "; undetermined:", sum(r[6] for r in dec))
    weak = [r for r in res if r[2] < 14 and r[5]]
    print(f"  weak configurations (6-13 known letters) that pass: {len(weak)} of {sum(1 for r in res if r[2] < 14)} (expected to pass often)")
