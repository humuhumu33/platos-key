"""Fit phase 0's maps from B's L2 codes to A's, in fixed point, and score them with the integer reference.

usage: python -I fit_map.py <a-artifacts> <b-artifacts> <train-images.gz> <test-images.gz> <test-labels.gz> <out-dir>
Map bytes (little-endian): R int16 Q1.14 [256][256] row-major, then mu_B int16 [256], mu_A int16 [256], s int32 Q16.16.
"""
import json, os, sys
import numpy as np
from blake3 import blake3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import intref

a_dir, b_dir, tri, tei, tel, out = sys.argv[1:7]
os.makedirs(out, exist_ok=True)
A = intref.load(a_dir); B = intref.load(b_dir, intref.FRONT)
feats = lambda P, X: np.concatenate([intref.features(P, X[i:i + 2000]) for i in range(0, len(X), 2000)])
Xtr = intref.idx(tri, 16).reshape(-1, 784); Xte = intref.idx(tei, 16).reshape(-1, 784); Yte = intref.idx(tel, 8)
FA, FB = feats(A, Xtr), feats(B, Xtr)


def fit(ZB, ZA):
    muB, muA = ZB.mean(0), ZA.mean(0)
    b, a = ZB - muB, ZA - muA
    U, _, Vt = np.linalg.svd(a.T @ b)                 # R maps centred B codes to centred A codes
    return U @ Vt, float(np.linalg.norm(a) / np.linalg.norm(b)), muB, muA


def encode(R, s, muB, muA):
    Rq = np.clip(np.round(R * 2 ** 14), -32768, 32767).astype('<i2')
    return (Rq.tobytes() + np.round(muB).astype('<i2').tobytes() + np.round(muA).astype('<i2').tobytes()
            + np.array([round(s * 2 ** 16)], '<i4').tobytes())


def decode(m):
    R = np.frombuffer(m[:131072], '<i2').reshape(256, 256).astype(np.int64)
    muB = np.frombuffer(m[131072:131584], '<i2').astype(np.int64); muA = np.frombuffer(m[131584:132096], '<i2').astype(np.int64)
    return R, muB, muA, int(np.frombuffer(m[132096:132100], '<i4')[0])


def apply_map(m, z):
    """Exact: acc = R (z - muB) in int64; t = acc * s (Q1.14 x Q16.16 = Q30); round half to even; + muA; clamp 0..255."""
    R, muB, muA, s = decode(m)
    t = ((z - muB) @ R.T) * s
    q, r = np.divmod(t, 2 ** 30)                      # floor division, 0 <= r < 2^30
    half = 2 ** 29
    q = q + ((r > half) | ((r == half) & (q % 2 == 1)))
    return np.clip(q + muA, 0, 255)


rng = np.random.default_rng(11)
R, s, muB, muA = fit(FB, FA)
Rr, _ = np.linalg.qr(rng.standard_normal((256, 256)))
Rs, ss, smB, smA = fit(FB, FA[rng.permutation(len(FA))])
maps = {'rotation': encode(R, s, muB, muA), 'random_rotation': encode(Rr, s, muB, muA), 'shuffled_fit': encode(Rs, ss, smB, smA)}
TA, TB = feats(A, Xte), feats(B, Xte)
res = {'design': 'research/PHASE0-DESIGN.md', 'n': 10000, 'own_A': int((intref.classify(A, TA) == Yte).sum()), 'scale': s}
for name, m in maps.items():
    open(f'{out}/map-{name}.bin', 'wb').write(m)
    pred = intref.classify(A, apply_map(m, TB))
    res[name] = int((pred == Yte).sum()); res[f'{name}_kappa'] = 'blake3:' + blake3(m).hexdigest()
    np.save(f'{out}/reference-{name}.npy', pred.astype(np.int8))
json.dump(res, open(f'{out}/reference.json', 'w'), indent=1); print(json.dumps(res, indent=1))
