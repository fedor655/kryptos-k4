"""Subset of work/perms.bin: the 9312 affine decimations and the 8436 K3-style double rotations (for tcheck26)."""
import numpy as np
p = np.fromfile("work/perms.bin", dtype=np.uint8).reshape(-1, 97)
dec = p[:9312]; k3 = p[9312 + 2254 + 44193:9312 + 2254 + 44193 + 8436]
np.concatenate([dec, k3]).tofile("work/perms_dec_k3.bin"); print(len(dec), "decimations +", len(k3), "K3-style rotations")
