# -*- coding: utf-8 -*-
"""Exact running-key + hand-made Quagmire-style table test over several whole books (k4_book_hidden logic), with a
lossless Latin-square prefilter: in ANY table whose rows and columns are permutations,
  same (plain, cipher) pair  -> same key letter   (R->P at 27 and 65: k27 == k65)
  same plain, different cipher, or same cipher, different plain -> different key letters.
usage: python k4_books_batch.py [workers]   (book list below; results appended to books_batch.txt)"""
import os
import re
import sys
import time
from itertools import combinations
from multiprocessing import Pool

import k4_rk_hidden_exact as X
from k4_book_hidden import clean_ocr

HERE = os.path.dirname(os.path.abspath(__file__))
def latin_pairs():
    """pairs of clue positions whose key letters must be equal / different in any Latin-square table"""
    eq, diff = [], []
    for a, b in combinations(X.POS, 2):
        pa, pb, ca, cb = X.CRIB[a], X.CRIB[b], X.K4[a], X.K4[b]
        if pa == pb and ca == cb:
            eq.append((a, b))
        elif (pa == pb) != (ca == cb):    # same plain & different cipher, or same cipher & different plain
            diff.append((a, b))
    return eq, diff


EQUAL, DIFF = latin_pairs()


def gutenberg_letters(raw, start_pat=None, end_pat=None):
    s = raw
    m = re.search(r"\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\n", s, re.I)
    if m:
        s = s[m.end():]
    m = re.search(r"\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG EBOOK", s, re.I)
    if m:
        s = s[:m.start()]
    if start_pat:
        i = s.find(start_pat)
        s = s[i:] if i >= 0 else s
    if end_pat:
        j = s.find(end_pat, 1)
        s = s[:j] if j > 0 else s
    return "".join(ch for ch in s.upper() if "A" <= ch <= "Z")


TEXT = None


def init(text, k4=None):
    global TEXT, EQUAL, DIFF
    TEXT = text
    if k4:
        X.K4 = k4
    EQUAL, DIFF = latin_pairs()


def work(job):
    direction, lo, hi = job
    T = TEXT if direction == "fwd" else TEXT[::-1]
    hits, und, n, passed = [], [], 0, 0
    for o in range(lo, min(hi, len(T) - 96)):
        if any(T[o + a] != T[o + b] for a, b in EQUAL):
            continue
        if any(T[o + a] == T[o + b] for a, b in DIFF):
            continue
        passed += 1
        kl = {j: T[o + j] for j in X.POS}
        for lay in X.LAYOUTS:
            for form in ("Vig", "Beau", "VBeau"):
                rows, nv, letters = X.equations(kl, lay, form)
                n += 1
                r = X.injective_solution(rows, nv)
                if r == "undetermined":
                    und.append((direction, o, lay, form))
                elif r is not None:
                    hits.append((direction, o, lay, form, "".join(T[o + j] for j in X.POS)))
    return n, passed, hits, und


BOOKS = [
    ("Carter vol. II (OCR)", "downloads/carter_v2/carter_v2_djvu.txt", "ocr", None, None),
    ("Poe, Works vol. 1 (incl. The Gold-Bug)", "downloads/gutenberg_2147/pg2147.txt", "pg", None, None),
    ("Wells, The Invisible Man", "downloads/gutenberg_5230/pg5230.txt", "pg", None, None),
    ("Verne, A Journey to the Centre of the Earth", "downloads/gutenberg_18857/pg18857.txt", "pg", None, None),
    ("Doyle, The Return of Sherlock Holmes (incl. The Dancing Men)", "downloads/gutenberg_108/pg108.txt", "pg", None, None),
    ("Herodotus, History vol. 1 (Macaulay; Book II = Egypt)", "downloads/gutenberg_2707/pg2707.txt", "pg", None, None),
    ("KJV: Genesis + Exodus", "downloads/gutenberg_10/pg10.txt", "pg", "The First Book of Moses: Called Genesis", "The Third Book of Moses: Called Leviticus"),
    ("KJV: Gospel of John", "downloads/gutenberg_10/pg10.txt", "pg", "The Gospel According to Saint John", "The Acts of the Apostles"),
    ("Carter vol. I (OCR) - recheck with prefilter", "downloads/carter_v1/carter_v1_djvu.txt", "ocr", None, None),
]

if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 15
    print(f"prefilter: must-equal pairs {EQUAL} and {len(DIFF)} must-differ pairs", flush=True)
    for name, path, mode, a, b in BOOKS:
        raw = open(os.path.join(HERE, path), encoding="utf-8", errors="ignore").read()
        text = clean_ocr(raw) if mode == "ocr" else gutenberg_letters(raw, a, b)
        step = 20000
        jobs = [(d, lo, lo + step) for d in ("fwd", "rev") for lo in range(0, len(text) - 96, step)]
        t0 = time.time()
        total, passed, hits, und = 0, 0, [], []
        with Pool(workers, initializer=init, initargs=(text,)) as pool:
            for n, p, h, u in pool.imap_unordered(work, jobs):
                total += n
                passed += p
                hits += h
                und += u
        line = (f"{name}: {len(text):,} letters; offsets passing the Latin-square prefilter {passed:,} of {2 * (len(text) - 96):,}; "
                f"exact tests {total:,}; hits {len(hits)}; undetermined {len(und)} ({time.time() - t0:.0f}s)")
        print(line, flush=True)
        with open(os.path.join(HERE, "books_batch.txt"), "a", encoding="utf-8") as f:
            f.write(line + "\n")
            for h in hits:
                f.write(f"  HIT {h}\n")
            for u in und[:20]:
                f.write(f"  UNDETERMINED {u}\n")
