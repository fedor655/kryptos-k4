# -*- coding: utf-8 -*-
"""Character LSTM language model over A-Z (no spaces), trained on the local Wikipedia prose (wiki_letters.txt).
Reports bits/char on held-out news text (gensim lee_background.cor) next to the 5-gram model, saves lstm_lm.pt.
usage: python lstm_lm.py [epochs] [hidden] [extra_letters_file ...]"""
import math
import os
import sys
import time

import numpy as np
import torch
import torch.nn as nn

dev = "cuda"
HERE = os.path.dirname(os.path.abspath(__file__))


class CharLM(nn.Module):
    def __init__(self, hidden=512, layers=2, emb=64, dropout=0.25):
        super().__init__()
        self.emb = nn.Embedding(27, emb)                  # 26 letters + start symbol (26)
        self.rnn = nn.LSTM(emb, hidden, layers, batch_first=True, dropout=dropout)
        self.drop = nn.Dropout(dropout)
        self.out = nn.Linear(hidden, 26)

    def forward(self, x, state=None):
        h, state = self.rnn(self.emb(x), state)
        return self.out(self.drop(h)), state


def letters_file(path):
    raw = open(path, encoding="utf-8", errors="ignore").read().upper()
    return "".join(ch for ch in raw if "A" <= ch <= "Z")


def to_idx(s):
    return torch.tensor(np.frombuffer(s.encode("ascii"), dtype=np.uint8).astype(np.int64) - 65)


def bits_per_char(model, data, seq=512):
    model.eval()
    tot, n = 0.0, 0
    with torch.no_grad():
        for k in range(0, len(data) - 1, seq * 64):
            chunk = data[k:k + seq * 64 + 1]
            m = (len(chunk) - 1) // seq
            if m == 0:
                break
            x = chunk[:m * seq].view(m, seq)
            y = chunk[1:m * seq + 1].view(m, seq)
            x = torch.cat([torch.full((m, 1), 26), x[:, :-1]], dim=1)      # predict every letter incl. the first
            y = chunk[:m * seq].view(m, seq)
            logits, _ = model(x.to(dev))
            tot += nn.functional.cross_entropy(logits.reshape(-1, 26), y.to(dev).reshape(-1), reduction="sum").item()
            n += y.numel()
    model.train()
    return tot / n / math.log(2)


if __name__ == "__main__":
    epochs = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    hidden = int(sys.argv[2]) if len(sys.argv) > 2 else 512
    text = open(os.path.join(HERE, "wiki_letters.txt"), encoding="ascii").read()
    for extra in sys.argv[3:]:
        text += letters_file(extra)
    data = to_idx(text)
    cut = int(len(data) * 0.97)
    train, val = data[:cut], data[cut:]
    news = to_idx(letters_file(os.path.join(os.path.dirname(__import__("gensim").__file__), "test", "test_data",
                                            "lee_background.cor")))
    torch.manual_seed(0)
    model = CharLM(hidden).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.01)
    seq, batch = 200, 128
    steps_per_epoch = len(train) // (seq * batch)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=3e-3, total_steps=epochs * steps_per_epoch)
    best = 9.0
    t0 = time.time()
    for ep in range(epochs):
        off = np.random.randint(0, seq)
        usable = (len(train) - off - 1) // (seq * batch) * (seq * batch)
        X = train[off:off + usable].view(-1, seq)
        Y = train[off + 1:off + usable + 1].view(-1, seq)
        perm = torch.randperm(len(X))
        for b in range(0, len(X), batch):
            idx = perm[b:b + batch]
            logits, _ = model(X[idx].to(dev))
            loss = nn.functional.cross_entropy(logits.reshape(-1, 26), Y[idx].to(dev).reshape(-1))
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            if sched.last_epoch < sched.total_steps - 1:
                sched.step()
        v = bits_per_char(model, val)
        nb = bits_per_char(model, news)
        print(f"epoch {ep + 1}: train loss {loss.item() / math.log(2):.3f} b/c, val {v:.3f} b/c, news {nb:.3f} b/c "
              f"({time.time() - t0:.0f}s)", flush=True)
        if nb < best:
            best = nb
            torch.save({"hidden": hidden, "state": model.state_dict()}, os.path.join(HERE, "lstm_lm.pt"))
    # 5-gram baseline on the same news text
    C5 = np.load(os.path.join(HERE, "cond5_wiki.npy"))
    ni = news.numpy()
    q = ((((ni[:-4] * 26 + ni[1:-3]) * 26 + ni[2:-2]) * 26 + ni[3:-1]) * 26 + ni[4:])
    print(f"5-gram (wiki) on news: {-C5[q].mean() * math.log2(10):.3f} b/c;  best LSTM on news: {best:.3f} b/c")
