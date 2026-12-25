# -*- coding: utf-8 -*-
"""Exact running-key test over a WHOLE book (OCR text) with a hand-made Quagmire-style table (one hidden alphabet,
11 layouts x Vig/Beau/VBeau), every offset, forwards and backwards, on many cores.  'Undetermined' cases (kernel too
large for the quick enumeration) are re-solved with the vectorised search.
usage: python k4_book_hidden.py <ocr_text_file> [workers]"""
import re
import sys
import time
from multiprocessing import Pool

import k4_rk_hidden_exact as X


def clean_ocr(raw):
    keep = []
    for line in raw.split("\n"):
        s = line.strip()
        if not s:
            continue
        if re.fullmatch(r"[ivxlcdmIVXLCDM\d]+", s):
            continue
        if re.match(r"The\s+Tomb\s+of\s+Tut", s, re.I) and len(s) < 30:
            continue
        if re.match(r"(Plate|CHAPTER|Fig)\b", s, re.I):
            continue
        nl = sum(ch.isalpha() and ch.isascii() for ch in s)
        if nl < 0.6 * len(s.replace(" ", "")) or nl < 4:
            continue
        keep.append(s)
    txt = "\n".join(keep).replace("-\n", "").replace("\n", " ").upper()
    return "".join(ch for ch in txt if "A" <= ch <= "Z")


TEXT = None


def init(text):
    global TEXT
    TEXT = text


def work(job):
    direction, lo, hi = job
    T = TEXT if direction == "fwd" else TEXT[::-1]
    hits, und, n = [], [], 0
    for o in range(lo, min(hi, len(T) - 96)):
        kl = {j: T[o + j] for j in X.POS}
        for lay in X.LAYOUTS:
            for form in ("Vig", "Beau", "VBeau"):
                rows, nv, letters = X.equations(kl, lay, form)
                n += 1
                r = X.injective_solution(rows, nv)          # quick enumeration, then vectorised search up to 13^6*...
                if r == "undetermined":
                    und.append((direction, o, lay, form))
                elif r is not None:
                    hits.append((direction, o, lay, form, "".join(T[o + j] for j in X.POS)))
    return n, hits, und


if __name__ == "__main__":
    raw = open(sys.argv[1], encoding="utf-8", errors="ignore").read()
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 15
    text = clean_ocr(raw)
    print(f"{sys.argv[1]}: {len(text):,} letters after cleaning; K3 passage at {text.find('SLOWLYDESPERATELYSLOWLY')}", flush=True)
    step = 4000
    jobs = [(d, lo, lo + step) for d in ("fwd", "rev") for lo in range(0, len(text) - 96, step)]
    t0 = time.time()
    total, hits, und = 0, [], []
    with Pool(workers, initializer=init, initargs=(text,)) as pool:
        for k, (n, h, u) in enumerate(pool.imap_unordered(work, jobs)):
            total += n
            hits += h
            und += u
            if k % 20 == 0:
                print(f"  {k + 1}/{len(jobs)} chunks, {total:,} tests, hits {len(hits)}, undetermined {len(und)} ({time.time() - t0:.0f}s)", flush=True)
    print(f"done: {total:,} tests in {time.time() - t0:.0f}s; hits {len(hits)}; undetermined {len(und)}")
    for h in hits[:30]:
        print("  HIT", h)
    for u in und[:30]:
        print("  UNDETERMINED", u)
