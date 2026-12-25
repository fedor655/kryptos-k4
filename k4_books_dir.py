# -*- coding: utf-8 -*-
"""Run the exact running-key + hand-made table test (k4_books_batch) over every downloads/gutenberg_<id>/pg<id>.txt not yet
listed in books_batch.txt.  usage: python k4_books_dir.py [workers]"""
import glob, os, re, sys, time
from multiprocessing import Pool
import k4_books_batch as B

HERE = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 15
    done_log = os.path.join(HERE, "books_batch.txt")
    done = open(done_log, encoding="utf-8").read() if os.path.exists(done_log) else ""
    files = sorted(glob.glob(os.path.join(HERE, "downloads", "gutenberg_*", "pg*.txt")), key=os.path.getsize)
    for path in files:
        gid = re.search(r"pg(\d+)\.txt$", path).group(1)
        raw = open(path, encoding="utf-8", errors="ignore").read()
        m = re.search(r"^Title:\s*(.+)$", raw, re.M)
        name = f"#{gid} " + (m.group(1).strip() if m else "?")
        if f"#{gid} " in done or gid in ("10", "2147", "5230", "18857", "108", "2707"):
            continue
        text = B.gutenberg_letters(raw)
        if len(text) < 200:
            continue
        jobs = [(d, lo, lo + 20000) for d in ("fwd", "rev") for lo in range(0, len(text) - 96, 20000)]
        t0 = time.time(); total = passed = 0; hits = []; und = []
        with Pool(workers, initializer=B.init, initargs=(text,)) as pool:
            for n, p, h, u in pool.imap_unordered(B.work, jobs):
                total += n; passed += p; hits += h; und += u
        line = (f"{name}: {len(text):,} letters; prefilter passed {passed:,} of {2 * (len(text) - 96):,}; exact tests {total:,}; "
                f"hits {len(hits)}; undetermined {len(und)} ({time.time() - t0:.0f}s)")
        print(line, flush=True)
        with open(done_log, "a", encoding="utf-8") as f:
            f.write(line + "\n")
            for h in hits: f.write(f"  HIT {h}\n")
            for u in und[:20]: f.write(f"  UNDETERMINED {u}\n")
