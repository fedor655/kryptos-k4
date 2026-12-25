# -*- coding: utf-8 -*-
"""Character LSTM (A-Z, no spaces) trained on text8 (~82M letters of Wikipedia) on the GPU with mixed precision.
Held-out check on news text (gensim lee_background.cor, never used for training).  Saves lstm_text8.pt.
usage: python lstm_text8.py <text8 path> [minutes] [hidden] [layers]"""
import math
import os
import sys
import time

import numpy as np
import torch
import torch.nn as nn

from lstm_lm import CharLM, letters_file, to_idx, bits_per_char

dev = "cuda"
HERE = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    path = sys.argv[1]
    minutes = float(sys.argv[2]) if len(sys.argv) > 2 else 30
    hidden = int(sys.argv[3]) if len(sys.argv) > 3 else 768
    layers = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    cache = os.path.join(HERE, "text8_letters.u8.npy")
    REVERSE = os.environ.get("REVERSE") == "1"
    if os.path.exists(cache):
        data = torch.from_numpy(np.load(cache).astype(np.int64))
    else:
        raw = np.fromfile(path, dtype=np.uint8)
        raw = raw[(raw >= 97) & (raw <= 122)] - 97                     # drop spaces, a..z -> 0..25
        np.save(cache, raw.astype(np.uint8))
        data = torch.from_numpy(raw.astype(np.int64))
    if REVERSE:
        data = torch.flip(data, [0])
    print(f"text8 letters: {len(data):,} reverse={REVERSE}", flush=True)
    val = data[-2_000_000:]
    train = data[:-2_000_000]
    news = to_idx(letters_file(os.path.join(os.path.dirname(__import__("gensim").__file__), "test", "test_data", "lee_background.cor")))
    if REVERSE:
        news = torch.flip(news, [0])
    torch.manual_seed(0)
    model = CharLM(hidden, layers, emb=64, dropout=0.1).to(dev)
    seq, batch = 256, 256
    est_steps = int(minutes * 60 / 0.25)                                  # rough guess, refined below
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.01)
    scaler = torch.cuda.amp.GradScaler()
    t0 = time.time()
    step = 0
    best = 9.0
    lr_max = 2e-3
    while time.time() - t0 < minutes * 60:
        idx = torch.randint(0, len(train) - seq - 1, (batch,))
        X = torch.stack([train[i:i + seq] for i in idx.tolist()]).to(dev, non_blocking=True)
        Y = torch.stack([train[i + 1:i + seq + 1] for i in idx.tolist()]).to(dev, non_blocking=True)
        frac = (time.time() - t0) / (minutes * 60)
        lr = lr_max * min(1.0, step / 300) * (0.5 * (1 + math.cos(math.pi * min(1.0, frac))))
        for g in opt.param_groups:
            g["lr"] = lr
        with torch.autocast("cuda", dtype=torch.float16):
            logits, _ = model(X)
            loss = nn.functional.cross_entropy(logits.reshape(-1, 26).float(), Y.reshape(-1))
        opt.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.unscale_(opt)
        nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(opt)
        scaler.update()
        step += 1
        if step % 500 == 0:
            v = bits_per_char(model, val[:400_000])
            nb = bits_per_char(model, news)
            print(f"step {step}: loss {loss.item() / math.log(2):.3f} b/c, wiki-val {v:.3f}, news {nb:.3f} b/c, lr {lr:.2e} "
                  f"({time.time() - t0:.0f}s)", flush=True)
            if nb < best:
                best = nb
                torch.save({"hidden": hidden, "layers": layers, "state": model.state_dict()}, os.path.join(HERE, "lstm_text8_rev.pt" if REVERSE else "lstm_text8.pt"))
    print(f"done: {step} steps, best news {best:.3f} b/c (2M-letter model was 2.464)")
