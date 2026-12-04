"""Phase T: concept commons, deduplication and attribution, as sealed in research/PHASE-T-DESIGN.md. Integer only.

usage: python -I commons.py <a-artifacts> <b-artifacts> <phase0i-dir> <train-images.gz> <train-labels.gz>
                            <test-images.gz> <test-labels.gz> <out-dir>
"""
import json, os, sys
import numpy as np
from blake3 import blake3
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'phase0'))
import intref

a_dir, b_dir, p0i, tri, trl, tei, tel, out = sys.argv[1:9]
os.makedirs(out, exist_ok=True)
A = intref.load(a_dir); B = intref.load(b_dir, intref.FRONT)
feats = lambda P, X: np.concatenate([intref.features(P, X[i:i + 2000]) for i in range(0, len(X), 2000)])
Xtr, Ytr = intref.idx(tri, 16).reshape(-1, 784), intref.idx(trl, 8).astype(np.int64)
Xte, Yte = intref.idx(tei, 16).reshape(-1, 784), intref.idx(tel, 8).astype(np.int64)
k = lambda b: 'blake3:' + blake3(b).hexdigest()


def rhe_div(num, den):
    """round_half_even(num / den), elementwise, den > 0."""
    q, r = np.divmod(num, den)
    return q + ((2 * r > den) | ((2 * r == den) & (q % 2 == 1)))


def concepts(F, Y):
    return np.stack([rhe_div(F[Y == c].sum(0), np.int64((Y == c).sum())) for c in range(10)])


def apply_map(m, z):
    """phase 0i's integer map application (fit_map_int.apply_map)."""
    R = np.frombuffer(m[:131072], '<i2').reshape(256, 256).astype(np.int64)
    muB = np.frombuffer(m[131072:131584], '<i2').astype(np.int64); muA = np.frombuffer(m[131584:132096], '<i2').astype(np.int64)
    s = int(np.frombuffer(m[132096:132100], '<i4')[0])
    t = ((z - muB) @ R.T) * s
    q, r = np.divmod(t, 2 ** 30)
    q = q + ((r > 2 ** 29) | ((r == 2 ** 29) & (q % 2 == 1)))
    return np.clip(q + muA, 0, 255)


def nearest(F, P):
    """Index of the nearest concept by integer squared distance; argmin keeps the lower digit on ties."""
    d = (F * F).sum(1)[:, None] - 2 * (F @ P.T) + (P * P).sum(1)[None, :]
    return d.argmin(1)


maps = {n: open(f'{p0i}/map-{n}.bin', 'rb').read() for n in ('rotation', 'random_rotation', 'shuffled_fit')}
CA, CB = concepts(feats(A, Xtr), Ytr), concepts(feats(B, Xtr), Ytr)
for name, P in (('concepts-A', CA), ('concepts-B', CB)):
    open(f'{out}/{name}.bin', 'wb').write(P.astype('<i2').tobytes())
TA, TB = feats(A, Xte), feats(B, Xte)
n = len(Yte); res = {'design': 'research/PHASE-T-DESIGN.md', 'n': n,
                     'kappa': {'concepts_A': k(CA.astype('<i2').tobytes()), 'concepts_B': k(CB.astype('<i2').tobytes()),
                               **{f'map_{m}': k(b) for m, b in maps.items()}}}

# T1: commons in both directions, self references, controls
res['self_A'] = int((nearest(TA, CA) == Yte).sum()); res['self_B'] = int((nearest(TB, CB) == Yte).sum())
res['head_A'] = int((intref.classify(A, TA) == Yte).sum())
for m, b in maps.items():
    res[f'commons_A_{m}'] = int((nearest(TA, apply_map(b, CB)) == Yte).sum())     # A uses B's concepts
    res[f'commons_B_{m}'] = int((nearest(apply_map(b, TB), CA) == Yte).sum())     # B uses A's concepts
predA = nearest(TA, apply_map(maps['rotation'], CB))

# T2: deduplication
CBm = apply_map(maps['rotation'], CB)
D = ((CBm[:, None, :] - CA[None, :, :]) ** 2).sum(2)                               # D[c_B, c_A]
res['dedup'] = int(sum(int(D[c].argmin() == c and (D[c] == D[c].min()).sum() == 1) for c in range(10)))
res['dedup_ratio_permille'] = [int((1000 * D[c, c]) // max(1, np.delete(D[c], c).min())) for c in range(10)]
cell = lambda P: rhe_div(P, np.int64(16)).reshape(10, 32, 8)
res['cell_agreement_blocks'] = int((cell(CBm) == cell(CA)).all(2).sum()); res['cell_blocks'] = 320

# T3: attribution receipts for commons A, and a planted one-byte change to the map
kA = k(b''.join(open(f'{a_dir}/{f}.bin', 'rb').read() for f in sorted(intref.FILES)))
kCB, kMap = res['kappa']['concepts_B'], res['kappa']['map_rotation']
receipts = [{'model': kA, 'map': kMap, 'concepts': kCB, 'image': k(Xte[i].tobytes()), 'digit': int(predA[i])} for i in range(n)]
json.dump(receipts, open(f'{out}/receipts-commons-A.json', 'w'))


def verify(rcpts, map_bytes):
    """Recompute every receipt from the named bytes alone; a receipt verifies when every address and the digit match."""
    okA = k(b''.join(open(f'{a_dir}/{f}.bin', 'rb').read() for f in sorted(intref.FILES))) == rcpts[0]['model']
    okC = k(open(f'{out}/concepts-B.bin', 'rb').read()) == rcpts[0]['concepts']
    okM = k(map_bytes) == rcpts[0]['map']
    P = apply_map(map_bytes, np.frombuffer(open(f'{out}/concepts-B.bin', 'rb').read(), '<i2').reshape(10, 256).astype(np.int64))
    pred = nearest(TA, P)
    return sum(int(okA and okC and okM and k(Xte[i].tobytes()) == r['image'] and int(pred[i]) == r['digit']) for i, r in enumerate(rcpts))


res['receipts_verified'] = verify(receipts, maps['rotation'])
tampered = bytearray(maps['rotation']); tampered[1000] ^= 1
res['receipts_tamper_caught'] = n - verify(receipts, bytes(tampered))
json.dump(res, open(f'{out}/trask.json', 'w'), indent=1); print(json.dumps(res, indent=1))
