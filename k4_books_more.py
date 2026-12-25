# -*- coding: utf-8 -*-
"""Run k4_books_batch on further books (same exact test + Latin-square prefilter).  usage: python k4_books_more.py"""
import os, sys, time
from multiprocessing import Pool
import k4_books_batch as B

HERE = os.path.dirname(os.path.abspath(__file__))
BOOKS = [("KJV Bible, all books (Gutenberg #10)", "downloads/gutenberg_10/pg10.txt", "The First Book of Moses: Called Genesis", None)]

if __name__ == "__main__":
    for name, path, start, end in BOOKS:
        raw = open(os.path.join(HERE, path), encoding="utf-8", errors="ignore").read()
        if start:
            i = raw.rfind(start)          # skip the table of contents
            raw = raw[i:]
        text = B.gutenberg_letters(raw)
        jobs = [(d, lo, lo + 20000) for d in ("fwd", "rev") for lo in range(0, len(text) - 96, 20000)]
        t0 = time.time(); total = passed = 0; hits = []; und = []
        with Pool(15, initializer=B.init, initargs=(text,)) as pool:
            for n, p, h, u in pool.imap_unordered(B.work, jobs):
                total += n; passed += p; hits += h; und += u
        line = (f"{name}: {len(text):,} letters; prefilter passed {passed:,} of {2 * (len(text) - 96):,}; exact tests {total:,}; "
                f"hits {len(hits)}; undetermined {len(und)} ({time.time() - t0:.0f}s)")
        print(line, flush=True)
        with open(os.path.join(HERE, "books_batch.txt"), "a", encoding="utf-8") as f:
            f.write(line + "\n")
            for h in hits: f.write(f"  HIT {h}\n")
            for u in und[:20]: f.write(f"  UNDETERMINED {u}\n")
