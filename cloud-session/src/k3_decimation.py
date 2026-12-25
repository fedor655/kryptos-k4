"""K3 is exactly an affine decimation of the 337-cell block (336 letters + '?'): pt[i] = block[(192*i + 191) mod 337]."""
from kdata import *
blk = K3 + "?"
for a in range(1, 337):
    for b in range(337):
        if all(blk[(a * i + b) % 337] == K3PT[i] for i in range(40)):
            ok = sum(blk[(a * i + b) % 337] == K3PT[i] for i in range(336))
            fixed = [i for i in range(337) if (a * i + b) % 337 == 336]
            print(f"pt[i] = block[({a}*i + {b}) mod 337]: {ok}/336 letters match; the '?' cell (index 336) is read at i={fixed}")
print("=> 1-based: plaintext letter i is ciphertext letter (192*i mod 337). 337 and 97 (K4) are both prime.")
