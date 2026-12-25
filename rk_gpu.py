# -*- coding: utf-8 -*-
"""GPU search: running English key + ONE unknown (hand-made) mixed alphabet, Quagmire-III style table
(the user's 'hand table that is not on the sculpture').  Forms (x^ = position of letter x in the hidden alphabet A):
   Vig:   c^ = p^ + k^        Beau:  c^ = k^ - p^        VBeau: c^ = p^ - k^
For a fixed A the key letter is a function of (p, c), so plaintext AND key are decoded jointly and EXACTLY by a
4-gram Viterbi over states (p_{i-3}, p_{i-2}, p_{i-1}) with the cribs forced; many annealing chains over A run in
parallel on the GPU.  The final alphabets are re-scored with the 5-gram model.
usage: python rk_gpu.py control|k4 [form] [chains] [steps] [seed] [ctrl_id]"""
import os
import random
import string
import sys
import time

import numpy as np
import torch

AZ = string.ascii_uppercase
dev = "cuda" if torch.cuda.is_available() else "cpu"
HERE = os.path.dirname(os.path.abspath(__file__))
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: AZ.index(ch) for s, w in CRIBS for i, ch in enumerate(w)}


def letters_of(path):
    raw = open(path, encoding="utf-8", errors="ignore").read().upper()
    return "".join(ch for ch in raw if "A" <= ch <= "Z")


# ---------------- language models (Wikipedia prose only; controls come from a DIFFERENT corpus) ----------------
WIKI = open(os.path.join(HERE, "wiki_letters.txt"), encoding="ascii").read()
_i = np.frombuffer(WIKI.encode("ascii"), dtype=np.uint8).astype(np.int64) - 65
c4 = np.bincount(((_i[:-3] * 26 + _i[1:-2]) * 26 + _i[2:-1]) * 26 + _i[3:], minlength=26 ** 4).astype(np.float64)
c3 = np.bincount((_i[:-2] * 26 + _i[1:-1]) * 26 + _i[2:], minlength=26 ** 3).astype(np.float64)
COND4 = torch.tensor(np.log10((c4.reshape(-1, 26) + 0.01) / (c3[:, None] + 0.26)).reshape(26, 26, 26, 26),
                     dtype=torch.float32, device=dev)                      # log10 P(d | a b c)
JOINT3 = torch.tensor(np.log10((c3 + 0.01) / c3.sum()).reshape(26, 26, 26), dtype=torch.float32, device=dev)
C5 = None


def load_c5():
    global C5
    if C5 is None:
        C5 = torch.tensor(np.load(os.path.join(HERE, "cond5_wiki.npy")).reshape(26, 26, 26, 26, 26), device=dev)
    return C5


KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
FIXED = {"AZ": list(range(26)), "KA": [AZ.index(ch) for ch in KA]}
LAYOUT = ("A", "A", "A")          # which alphabet is used for (plain, cipher, key letters): "A" = hidden, or AZ / KA


def key_tables(ct, A, form):
    """A: (B, 26) long tensor, A[b, j] = letter at position j of the hidden alphabet.  returns T: (B, n, 26):
    the key letter forced at each position for each possible plaintext letter.  Relation (positions):
    Vig: C(c) = P(p) + K(k)   Beau: C(c) = K(k) - P(p)   VBeau: C(c) = P(p) - K(k)"""
    B = A.shape[0]

    def alph(name):
        if name == "A":
            return A
        return torch.tensor(FIXED[name], device=A.device)[None].expand(B, 26)
    Pa, Ca, Ka = (alph(x) for x in LAYOUT)
    Ppos, Cpos = torch.argsort(Pa, dim=1), torch.argsort(Ca, dim=1)
    cpos = Cpos[:, ct]                                                      # (B, n)
    if form == "Vig":
        kpos = (cpos[:, :, None] - Ppos[:, None, :]) % 26
    elif form == "Beau":
        kpos = (cpos[:, :, None] + Ppos[:, None, :]) % 26
    else:
        kpos = (Ppos[:, None, :] - cpos[:, :, None]) % 26
    return torch.gather(Ka[:, None, :].expand(B, len(ct), 26), 2, kpos)    # (B, n, 26)


PEN = None


def penalty(n):
    pen = torch.zeros((n, 26), device=dev)
    for i, x in CRIB.items():
        pen[i] = -1e9
        pen[i, x] = 0.0
    return pen


def viterbi4(T, pen):
    """joint 4-gram score of (plaintext, key) maximised over plaintexts; T: (B, n, 26)"""
    B, n, _ = T.shape
    flat = COND4.reshape(-1)
    t0, t1, t2 = T[:, 0], T[:, 1], T[:, 2]
    V = (JOINT3[None] + JOINT3.reshape(-1)[((t0[:, :, None, None] * 26 + t1[:, None, :, None]) * 26 + t2[:, None, None, :])]
         + pen[0][None, :, None, None] + pen[1][None, None, :, None] + pen[2][None, None, None, :])          # (B,26,26,26)
    for i in range(3, n):
        idx = ((T[:, i - 3][:, :, None, None, None] * 26 + T[:, i - 2][:, None, :, None, None]) * 26
               + T[:, i - 1][:, None, None, :, None]) * 26 + T[:, i][:, None, None, None, :]
        tot = V[..., None] + COND4[None] + flat[idx] + pen[i][None, None, None, None, :]
        V = tot.max(dim=1).values
    return V.reshape(B, -1).max(dim=1).values


def viterbi5_decode(ct, A, form):
    """exact joint 5-gram decode for ONE alphabet (A: (26,) long); returns score, plaintext, key"""
    C = load_c5()
    T = key_tables(ct, A[None], form)[0].cpu().numpy()                    # (n, 26)
    n = len(ct)
    pen = penalty(n).cpu().numpy()
    J4 = np.load(os.path.join(HERE, "quad_wiki.npy")).reshape(26, 26, 26, 26)
    J4t = torch.tensor(J4, device=dev)
    Tt = torch.tensor(T, device=dev)
    pent = torch.tensor(pen, device=dev)
    V = (J4t + J4t[Tt[0][:, None, None, None], Tt[1][None, :, None, None], Tt[2][None, None, :, None], Tt[3][None, None, None, :]]
         + pent[0][:, None, None, None] + pent[1][None, :, None, None] + pent[2][None, None, :, None] + pent[3][None, None, None, :])
    back = []
    for i in range(4, n):
        q = C.index_select(0, Tt[i - 4]).index_select(1, Tt[i - 3]).index_select(2, Tt[i - 2]).index_select(3, Tt[i - 1]).index_select(4, Tt[i])
        tot = V[..., None] + C + q + pent[i][None, None, None, None, :]
        mx = tot.max(dim=0)
        V = mx.values
        back.append(mx.indices.to(torch.int8).cpu().numpy())
    Vn = V.cpu().numpy()
    b, c, d, e = np.unravel_index(Vn.argmax(), Vn.shape)
    score = float(Vn.max())
    seq = [e, d, c, b]
    for i in range(n - 1, 3, -1):
        a = back[i - 4][b, c, d, e]
        seq.append(a)
        b, c, d, e = a, b, c, d
    p = seq[::-1]
    return score, "".join(AZ[x] for x in p), "".join(AZ[T[i][x]] for i, x in enumerate(p))


def anneal(ct_np, form, chains, steps, seed, T0=3.0, T1=0.03, report=None):
    g = torch.Generator(device="cpu").manual_seed(seed)
    ct = torch.tensor(ct_np, device=dev)
    n = len(ct_np)
    pen = penalty(n)
    A = torch.stack([torch.randperm(26, generator=g) for _ in range(chains)]).to(dev)
    cur = viterbi4(key_tables(ct, A, form), pen)
    best_s, best_A = cur.clone(), A.clone()
    ar = torch.arange(chains, device=dev)
    for s in range(steps):
        T = T0 * (T1 / T0) ** (s / max(1, steps - 1))
        i = torch.randint(0, 26, (chains,), generator=g).to(dev)
        j = (i + torch.randint(1, 26, (chains,), generator=g).to(dev)) % 26
        Anew = A.clone()
        ai, aj = Anew[ar, i].clone(), Anew[ar, j].clone()
        Anew[ar, i], Anew[ar, j] = aj, ai
        sc = viterbi4(key_tables(ct, Anew, form), pen)
        acc = (sc >= cur) | (torch.rand(chains, generator=g).to(dev) < torch.pow(10.0, (sc - cur) / T))
        A = torch.where(acc[:, None], Anew, A)
        cur = torch.where(acc, sc, cur)
        upd = cur > best_s
        best_s = torch.where(upd, cur, best_s)
        best_A = torch.where(upd[:, None], A, best_A)
        if report and (s % report == 0 or s == steps - 1):
            print(f"   step {s:6d} T={T:.3f} best {best_s.max().item():.2f} mean cur {cur.mean().item():.2f}", flush=True)
    return best_s.cpu().numpy(), best_A.cpu().numpy()


def encrypt(pt, key, A, form):
    al = {"A": list(A), "AZ": FIXED["AZ"], "KA": FIXED["KA"]}
    Pa, Ca, Ka = (al[x] for x in LAYOUT)
    Ppos, Cpos, Kpos = (np.argsort(np.array(x)) for x in (Pa, Ca, Ka))
    out = []
    for p, k in zip(pt, key):
        pp, kk = Ppos[AZ.index(p)], Kpos[AZ.index(k)]
        cp = (pp + kk) % 26 if form == "Vig" else ((kk - pp) % 26 if form == "Beau" else (pp - kk) % 26)
        out.append(Ca[cp])
    return np.array(out)


def make_control(cid):
    """plaintext and running key from a corpus the model was NOT trained on (news), cribs put in place"""
    news = letters_of(os.path.join(os.path.dirname(__import__("gensim").__file__), "test", "test_data", "lee_background.cor"))
    r = random.Random(1000 + cid)
    s1 = r.randrange(0, len(news) - 200)
    s2 = r.randrange(0, len(news) - 200)
    pt = list(news[s1:s1 + 97])
    for i, x in CRIB.items():
        pt[i] = AZ[x]
    key = news[s2:s2 + 97]
    A = list(range(26))
    r.shuffle(A)
    return "".join(pt), key, np.array(A)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "control"
    form = sys.argv[2] if len(sys.argv) > 2 else "Vig"
    chains = int(sys.argv[3]) if len(sys.argv) > 3 else 128
    steps = int(sys.argv[4]) if len(sys.argv) > 4 else 3000
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    cid = int(sys.argv[6]) if len(sys.argv) > 6 else 0
    if len(sys.argv) > 7:
        LAYOUT = tuple(sys.argv[7].split(","))
    print(f"layout (plain, cipher, key) = {LAYOUT}, form {form}", flush=True)
    if mode == "control":
        pt, key, At = make_control(cid)
        ct = encrypt(pt, key, At, form)
        true4 = viterbi4(key_tables(torch.tensor(ct, device=dev), torch.tensor(At, device=dev)[None], form), penalty(97)).item()
        s5, p5, k5 = viterbi5_decode(ct, torch.tensor(At, device=dev), form)
        print(f"control {cid} [{form}]: TRUE alphabet 4-gram {true4:.2f}  5-gram {s5:.2f}  "
              f"(5-gram decode correct {sum(a == b for a, b in zip(p5, pt))}/97)")
    else:
        from kryptos_text import K4
        ct = np.array([AZ.index(ch) for ch in K4])
        pt = None
    t0 = time.time()
    scores, As = anneal(ct, form, chains, steps, seed, report=max(1, steps // 6))
    order = np.argsort(-scores)[:6]
    print(f"[{form}] {chains} chains x {steps} steps: {time.time() - t0:.0f}s")
    for r in order:
        s5, p, k = viterbi5_decode(ct, torch.tensor(As[r], device=dev), form)
        extra = f" correct {sum(a == b for a, b in zip(p, pt))}/97" if pt else ""
        print(f"  4-gram {scores[r]:.2f}  5-gram {s5:.2f}{extra}  A={''.join(AZ[x] for x in As[r])}\n     P: {p}\n     K: {k}")
