import numpy as np, os
_Q = np.load(os.path.join(os.path.dirname(__file__), "work", "quad.npy"))
def qscore(s):
    a = np.frombuffer(s.encode(), dtype=np.uint8).astype(np.int64) - 65
    idx = a[:-3]*17576 + a[1:-2]*676 + a[2:-1]*26 + a[3:]
    return float(_Q[idx].sum()) / len(idx)
if __name__ == "__main__":
    from kdata import *
    import random
    print("English K1 PT:", round(qscore(K1PT), 3), " K3 PT:", round(qscore(K3PT), 3))
    print("K4 ciphertext:", round(qscore(K4), 3))
    r = "".join(random.choice(STD) for _ in range(97))
    print("random:", round(qscore(r), 3))
