"""Per-image predictions of the commons classifier by the integer reference, for the certified package to match.
usage: python -I reference_preds.py <a-artifacts> <b-artifacts> <phase0i-dir> <phaset-dir> <test-images.gz> <out-dir>"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'phase0'))
import intref

a_dir, b_dir, p0i, pt, tei, out = sys.argv[1:7]
os.makedirs(out, exist_ok=True)
A = intref.load(a_dir); B = intref.load(b_dir, intref.FRONT)
X = intref.idx(tei, 16).reshape(-1, 784)
TA = np.concatenate([intref.features(A, X[i:i + 2000]) for i in range(0, len(X), 2000)])
TB = np.concatenate([intref.features(B, X[i:i + 2000]) for i in range(0, len(X), 2000)])
CA = np.fromfile(f'{pt}/concepts-A.bin', '<i2').reshape(10, 256).astype(np.int64)
CB = np.fromfile(f'{pt}/concepts-B.bin', '<i2').reshape(10, 256).astype(np.int64)


def apply_map(m, z):
    R = np.frombuffer(m[:131072], '<i2').reshape(256, 256).astype(np.int64)
    muB = np.frombuffer(m[131072:131584], '<i2').astype(np.int64); muA = np.frombuffer(m[131584:132096], '<i2').astype(np.int64)
    s = int(np.frombuffer(m[132096:132100], '<i4')[0])
    t = ((z - muB) @ R.T) * s; q, r = np.divmod(t, 2 ** 30)
    return np.clip(q + ((r > 2 ** 29) | ((r == 2 ** 29) & (q % 2 == 1))) + muA, 0, 255)


def nearest(F, P):
    return ((F * F).sum(1)[:, None] - 2 * (F @ P.T) + (P * P).sum(1)[None, :]).argmin(1)


for m in ('rotation', 'random_rotation', 'shuffled_fit'):
    b = open(f'{p0i}/map-{m}.bin', 'rb').read()
    np.save(f'{out}/ref-borrowsB-{m}.npy', nearest(TA, apply_map(b, CB)).astype(np.int8))
    np.save(f'{out}/ref-borrowsA-{m}.npy', nearest(apply_map(b, TB), CA).astype(np.int8))
print('ok')
