# -*- coding: utf-8 -*-
"""Finish the searches interrupted on 21.12.2026 (session restart):
  k4_mono_transpose  : direction A, widths 20, 21, 22
  k4_stack_transpose : direction A, widths 19, 20 (key length 1..8)
  k4_mono_transpose2 : row permutations, widths 5 and 6, both directions
Results appended to finish_runs.txt."""
import time
from multiprocessing import Pool

import k4_mono_transpose as M1
import k4_stack_transpose as S1
import k4_mono_transpose2 as M2


def job(spec):
    kind, a = spec
    t0 = time.time()
    if kind == "mono":
        w, d = a
        h = M1.search(w, d)
        return spec, len(h), [(o, M1.decrypt(w, o, d, p)) for o, p in h[:3]], time.time() - t0
    if kind == "stack":
        w, d = a
        h = S1.search_columnar(w, d, 8)
        return spec, len(h), h[:3], time.time() - t0
    w, d = a
    h = M2.search(M2.rows_of(w), d, None, True)
    return spec, len(h), [o for o, _ in h[:3]], time.time() - t0


if __name__ == "__main__":
    specs = [("mono", (22, "A")), ("mono", (21, "A")), ("mono", (20, "A")),
             ("stack", (20, "A")), ("stack", (19, "A")),
             ("rows", (5, "A")), ("rows", (5, "B")), ("rows", (6, "A")), ("rows", (6, "B"))]
    with Pool(9) as pool:
        for spec, nh, detail, dt in pool.imap_unordered(job, specs):
            line = f"{spec}: consistent {nh} ({dt:.0f}s) {detail if nh else ''}"
            print(line, flush=True)
            with open("finish_runs.txt", "a", encoding="utf-8") as f:
                f.write(line + "\n")
    print("all done")
