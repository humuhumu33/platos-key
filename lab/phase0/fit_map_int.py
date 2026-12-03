"""Phase 0i: fit the B-to-A map with the integer fitter and score it with the integer reference. No floating point.

usage: python -I fit_map_int.py <exe> <a-artifacts> <b-artifacts> <train-images.gz> <test-images.gz> <test-labels.gz> <out-dir>
"""
import json, os, subprocess, sys
import numpy as np
from blake3 import blake3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import intref

exe, a_dir, b_dir, tri, tei, tel, out = sys.argv[1:8]
exe = os.path.abspath(exe); os.makedirs(out, exist_ok=True)
A = intref.load(a_dir); B = intref.load(b_dir, intref.FRONT)
feats = lambda P, X: np.concatenate([intref.features(P, X[i:i + 2000]) for i in range(0, len(X), 2000)])
Xtr = intref.idx(tri, 16).reshape(-1, 784); Xte = intref.idx(tei, 16).reshape(-1, 784); Yte = intref.idx(tel, 8)
FA, FB = feats(A, Xtr), feats(B, Xtr)


def bits(n):
    """Binary32 bits of the whole number n in 0..255, by integers."""
    n = n.astype(np.int64); e = np.zeros_like(n)
    for k in range(8):
        e = np.where(n >= (1 << k), k, e)
    mant = (n << (23 - e)) & 0x7FFFFF
    return np.where(n == 0, 0, ((127 + e) << 23) | mant).astype('<u4')


def rhe(x, k):
    """round_half_even(x / 2^k) for int64 arrays."""
    q = x >> k; r = x - (q << k); half = 1 << (k - 1)
    return q + ((r > half) | ((r == half) & (q & 1 == 1)))


def convert(path):
    """plato-probe map (i64: dIn, dOut, F, S, muIn, muOut, s, R Q2.30) -> Phase 0 map bytes."""
    w = np.fromfile(path, '<i8'); din, dout = int(w[0]), int(w[1]); at = 4
    mu_in = w[at:at + din]; at += din; mu_out = w[at:at + dout]; at += dout; s = int(w[at]); at += 1
    R = w[at:at + din * dout].reshape(dout, din)
    Rq = rhe(R, 16); assert np.abs(Rq).max() < 32768
    return (Rq.astype('<i2').tobytes() + rhe(mu_in, 8).astype('<i2').tobytes() + rhe(mu_out, 8).astype('<i2').tobytes()
            + np.array([s], '<i4').tobytes())


bits(FB).tofile(f'{out}/trainB.bits'); bits(FA).tofile(f'{out}/trainA.bits')
n = str(len(FA))
subprocess.run([exe, 'fit', f'{out}/trainA.bits', f'{out}/trainB.bits', n, '256', '256', f'{out}/fit.map'], check=True)
subprocess.run([exe, 'random', f'{out}/fit.map', '11', f'{out}/random.map'], check=True)
subprocess.run([exe, 'fit', f'{out}/trainA.bits', f'{out}/trainB.bits', n, '256', '256', f'{out}/shuffled.map', '12'], check=True)


def apply_map(m, z):
    """As fit_map.apply_map: acc = R (z - muB) in int64; t = acc * s; round half to even of t / 2^30; + muA; clamp."""
    R = np.frombuffer(m[:131072], '<i2').reshape(256, 256).astype(np.int64)
    muB = np.frombuffer(m[131072:131584], '<i2').astype(np.int64); muA = np.frombuffer(m[131584:132096], '<i2').astype(np.int64)
    s = int(np.frombuffer(m[132096:132100], '<i4')[0])
    t = ((z - muB) @ R.T) * s
    q, r = np.divmod(t, 2 ** 30)
    q = q + ((r > 2 ** 29) | ((r == 2 ** 29) & (q % 2 == 1)))
    return np.clip(q + muA, 0, 255)


TA, TB = feats(A, Xte), feats(B, Xte)
res = {'design': 'research/PHASE0I-DESIGN.md', 'n': 10000, 'own_A': int((intref.classify(A, TA) == Yte).sum())}
for name, src in (('rotation', 'fit'), ('random_rotation', 'random'), ('shuffled_fit', 'shuffled')):
    m = convert(f'{out}/{src}.map'); open(f'{out}/map-{name}.bin', 'wb').write(m)
    pred = intref.classify(A, apply_map(m, TB)); np.save(f'{out}/reference-{name}.npy', pred.astype(np.int8))
    res[name] = int((pred == Yte).sum()); res[f'{name}_kappa'] = 'blake3:' + blake3(m).hexdigest()
for f in ('trainA.bits', 'trainB.bits'):
    os.remove(f'{out}/{f}')
json.dump(res, open(f'{out}/reference.json', 'w'), indent=1); print(json.dumps(res, indent=1))
