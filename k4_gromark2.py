# -*- coding: utf-8 -*-
"""Kryptos K4 - Bean's (HistoCrypt 2021) hypothesis: Gromark with BOTH alphabets unknown.

C(c_i) = P(p_i) + k_i  (mod 26), where P, C are unknown permutations (letter -> position) and
k_i are Gromark key digits: primer of length L in base B, then d_n = d_(n-L) + d_(n-L+1) (mod B).
Filter: weighted union-find over plaintext-letter nodes and cipher-letter nodes; a primer
survives if all crib equations are cycle-consistent AND within every connected component
distinct plaintext letters (and distinct cipher letters) get distinct positions.
Bean found 39 survivors for base 10, length 5.  Here: bases 5, 8, 10, 12; lengths 4, 5.
"""
import itertools
import sys

K4 = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)


def keystream(primer, base, n=97):
    d = list(primer)
    L = len(primer)
    while len(d) < n:
        k = len(d)
        d.append((d[k - L] + d[k - L + 1]) % base)
    return d


def consistent(keys, ct=K4, crib=CRIB, pos=POS):
    parent, pot = {}, {}            # pot[x] = position(x) - position(root)

    def find(x):
        if parent.setdefault(x, x) == x:
            pot.setdefault(x, 0)
            return x
        r = find(parent[x])
        pot[x] = (pot[x] + pot[parent[x]]) % 26 if parent[x] != r else pot[x]
        parent[x] = r
        return r

    def find2(x):                   # iterative find with path compression and potentials
        path = []
        while parent.setdefault(x, x) != x:
            path.append(x)
            x = parent[x]
        pot.setdefault(x, 0)
        root = x
        acc = 0
        for node in reversed(path):
            acc = (acc + pot[node]) % 26
        # recompute properly
        for node in path:
            total, y = 0, node
            while y != root:
                total = (total + pot[y]) % 26
                y = parent[y]
            pot[node] = total
        for node in path:
            parent[node] = root
        return root

    for i in pos:
        a, b, k = "p" + crib[i], "c" + ct[i], keys[i]   # pos(b) - pos(a) = k
        ra, rb = find2(a), find2(b)
        if ra == rb:
            if (pot[b] - pot[a]) % 26 != k % 26:
                return False
        else:
            parent[rb] = ra
            pot[rb] = (pot[a] + k - pot[b]) % 26
    groups = {}
    for x in list(parent):
        r = find2(x)
        groups.setdefault((r, x[0]), []).append(pot[x])
    return all(len(v) == len(set(v)) for v in groups.values())


if __name__ == "__main__":
    for base, L in ((5, 4), (5, 5), (8, 4), (8, 5), (10, 4), (10, 5), (12, 4), (12, 5)):
        survivors = []
        for primer in itertools.product(range(base), repeat=L):
            if not any(primer):
                continue
            if consistent(keystream(primer, base)):
                survivors.append("".join("0123456789AB"[x] for x in primer))
        print(f"base {base:2d}, primer length {L}: {base ** L - 1:7,d} primers -> {len(survivors):5d} survive"
              f"   {survivors[:12]}{' ...' if len(survivors) > 12 else ''}", flush=True)
        with open(f"gromark2_survivors_b{base}_l{L}.txt", "w") as f:
            f.write("\n".join(survivors))
