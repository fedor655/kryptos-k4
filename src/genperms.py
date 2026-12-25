"""Generate structured transposition permutations for K4 (pi[j] = cipher index of plaintext position j)."""
import sys, itertools
N = 97
out = sys.stdout.buffer
seen = set()
count = 0
def emit(pi):
    global count
    pi = tuple(pi)
    if len(pi) != N or sorted(pi) != list(range(N)): return
    if pi in seen: return
    seen.add(pi); out.write(bytes(pi)); count += 1
def from_read_order(order):
    """order = list of plaintext positions in the order they are read off to form ciphertext"""
    pi = [0]*N
    for c, j in enumerate(order): pi[j] = c
    emit(pi)
# 1. affine decimations
for a in range(1, N):
    for b in range(N):
        emit([(a*j + b) % N for j in range(N)])
n1 = count
# 2. rail fence with offsets
for rails in range(2, 49):
    cyc = 2*(rails-1)
    for off in range(cyc):
        rows = [[] for _ in range(rails)]
        for j in range(N):
            t = (j + off) % cyc
            r = t if t < rails else cyc - t
            rows[r].append(j)
        from_read_order([j for r in rows for j in r])
        from_read_order([j for r in reversed(rows) for j in r])
n2 = count
# 3. grid routes: write row-wise into width w with start offset o, read by many routes
def grid_cells(w, o):
    cells = {}
    for j in range(N):
        t = j + o
        cells[(t // w, t % w)] = j
    return cells, (N + o + w - 1) // w
def routes(w, o):
    cells, h = grid_cells(w, o)
    R = range(h); C = range(w)
    def take(seq):
        return [cells[rc] for rc in seq if rc in cells]
    for rdir in (R, reversed(range(h))):
        rl = list(rdir)
        for cdir in (C, reversed(range(w))):
            cl = list(cdir)
            yield take([(r, c) for c in cl for r in rl])                      # columns
            yield take([(r, c) for i, c in enumerate(cl) for r in (rl if i % 2 == 0 else rl[::-1])])  # snake cols
            yield take([(r, c) for i, r in enumerate(rl) for c in (cl if i % 2 == 0 else cl[::-1])])  # snake rows
            yield take([(r, c) for r in rl for c in cl])                      # rows (mirror variants)
            # diagonals
            for sgn in (1, -1):
                d = {}
                for r in rl:
                    for c in cl:
                        d.setdefault(r + sgn*c, []).append((r, c))
                keys = sorted(d)
                yield take([rc for k in keys for rc in d[k]])
                yield take([rc for i, k in enumerate(keys) for rc in (d[k] if i % 2 == 0 else d[k][::-1])])
    # spirals from 4 corners, cw and ccw
    for flipr in (0, 1):
        for flipc in (0, 1):
            for transpose in (0, 1):
                top, bot, left, right = 0, h-1, 0, w-1
                seq = []
                while top <= bot and left <= right:
                    for c in range(left, right+1): seq.append((top, c))
                    for r in range(top+1, bot+1): seq.append((r, right))
                    if top < bot:
                        for c in range(right-1, left-1, -1): seq.append((bot, c))
                    if left < right:
                        for r in range(bot-1, top, -1): seq.append((r, left))
                    top += 1; bot -= 1; left += 1; right -= 1
                if transpose:
                    # spiral on transposed grid = other rotation sense
                    top, bot, left, right = 0, h-1, 0, w-1
                    seq = []
                    while top <= bot and left <= right:
                        for r in range(top, bot+1): seq.append((r, left))
                        for c in range(left+1, right+1): seq.append((bot, c))
                        if left < right:
                            for r in range(bot-1, top-1, -1): seq.append((r, right))
                        if top < bot:
                            for c in range(right-1, left, -1): seq.append((top, c))
                        top += 1; bot -= 1; left += 1; right -= 1
                seq2 = [((h-1-r) if flipr else r, (w-1-c) if flipc else c) for r, c in seq]
                yield take(seq2)
                yield take(seq2[::-1])
for w in range(2, 49):
    for o in range(w):
        for order in routes(w, o):
            if len(order) == N: from_read_order(order)
n3 = count
# 4. K3-style double rotation: write rows width w1, rotate (cw/ccw), read rows; write rows width w2, rotate, read
def rot_read(seq, w, cw):
    h = (len(seq) + w - 1) // w
    cells = {(i // w, i % w): x for i, x in enumerate(seq)}
    outl = []
    if cw:   # rotate clockwise: new rows are old columns read bottom-up, left to right
        for c in range(w):
            for r in range(h-1, -1, -1):
                if (r, c) in cells: outl.append(cells[(r, c)])
    else:    # counter-clockwise: old columns right-to-left, read top-down
        for c in range(w-1, -1, -1):
            for r in range(h):
                if (r, c) in cells: outl.append(cells[(r, c)])
    return outl
for w1 in range(2, 49):
    for cw1 in (0, 1):
        s1 = rot_read(list(range(N)), w1, cw1)
        for w2 in range(2, 49):
            for cw2 in (0, 1):
                from_read_order(rot_read(s1, w2, cw2))
n4 = count
# 5. W-delimited segment reorderings / reversals (W kept in place or moved with following segment)
K4 = "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKUHUAUEKCAR"
segs = []; cur = []
for i, ch in enumerate(K4):
    if ch == "W":
        segs.append(cur); cur = [i]
    else: cur.append(i)
segs.append(cur)
for perm in itertools.permutations(range(len(segs))):
    order = [i for s in perm for i in segs[s]]
    # here 'order' lists cipher indices in plaintext order -> pi[j] = order[j]
    emit(order)
n5 = count
sys.stderr.write(f"decimation {n1}, railfence {n2-n1}, routes {n3-n2}, k3style {n4-n3}, wseg {n5-n4}, total {count}\n")
