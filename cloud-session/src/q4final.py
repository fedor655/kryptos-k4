"""Stage 3: take final beam candidates (all cipher letters placed), assign the remaining plaintext letters to the
'star' slots by hill-climbing on quadgram score, rank and print."""
import sys, random, numpy as np
from kdata import STD
Q = np.load("work/quad.npy")
def qs(a):
    return float(Q[a[:-3] * 17576 + a[1:-2] * 676 + a[2:-1] * 26 + a[3:]].sum()) / (len(a) - 3)
ENGORDER = "ETAOINSHRDLCUMWFGYPBVKJXQZ"
def finish(red, iters=3):
    known = set(ch for ch in red if ch.isupper())
    slots = sorted(set(ch for ch in red if ch.islower()), key=lambda c: -red.count(c))
    free = [c for c in ENGORDER if c not in known]
    best_s, best_t = -99, None
    for r in range(iters):
        letters = free[:]
        if r: 
            head = letters[:len(slots)]; random.shuffle(head); letters = head + letters[len(slots):]
        m = dict(zip(slots, letters)); pool = letters[len(slots):]
        def text(m): return np.array([ord(m.get(ch, ch)) - 65 for ch in red], dtype=np.int64)
        cur = qs(text(m)); improved = True
        while improved:
            improved = False
            for i in range(len(slots)):
                for j in range(i + 1, len(slots)):
                    a, b = slots[i], slots[j]; m[a], m[b] = m[b], m[a]
                    sc = qs(text(m))
                    if sc > cur + 1e-9: cur = sc; improved = True
                    else: m[a], m[b] = m[b], m[a]
                for k in range(len(pool)):
                    a = slots[i]; old = m[a]; m[a] = pool[k]; pool[k] = old
                    sc = qs(text(m))
                    if sc > cur + 1e-9: cur = sc; improved = True
                    else: pool[k] = m[a]; m[a] = old
        if cur > best_s: best_s, best_t = cur, "".join(m.get(ch, ch) for ch in red)
    return best_s, best_t
if __name__ == "__main__":
    fn, M = sys.argv[1], int(sys.argv[2]); random.seed(1)
    rows = [l.split() for l in open(fn)][:M]
    out = []
    for r in rows:
        sc, t = finish(r[3])
        out.append((sc, float(r[0]), t, r[1]))
    out.sort(reverse=True)
    print("top candidates after assigning the remaining letters (quadgram score: English ~ -4.3, junk ~ -5.5 or lower):")
    for o in out[:10]: print(f"{o[0]:.3f} beam={o[1]:.1f} shifts={o[3]} {o[2]}")
