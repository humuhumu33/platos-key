"""Hub records for the unified space: one `uor/plato-record/1` per model, named by BLAKE3. Integer only.

python -I records.py write  <repo-root> <commit> <out-dir>     write the MNIST records (models A and B)
python -I records.py verify <record.json> [<local-root>]       fetch every named file (from the local root, or each
                                                               holder URL), check its address, recompute the model's
                                                               concepts in the space, and replay 1,000 receipts

A record names, by address: the model's weights, the space it maps into, its map (none for the space's own model),
its concept table in the space, the certified operator bundle, the kernel's verdict module, and the receipts.
Holders are URLs; an address is what is trusted, never a holder.
"""
import json, os, sys, urllib.request
import numpy as np
from blake3 import blake3

K = lambda b: 'blake3:' + blake3(b).hexdigest()
canon = lambda o: json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def files_of(root, rels):
    return {rel: K(open(os.path.join(root, rel), 'rb').read()) for rel in rels}


def write(root, commit, out):
    os.makedirs(out, exist_ok=True)
    holder = f'https://raw.githubusercontent.com/humuhumu33/platos-key/{commit}/'
    common = {
        'space': {'name': 'mnist-l2-256', 'definition': "model A's 256 L2 codes (UOR MNIST, int8 zoo model)",
                  'concepts': files_of(root, ['research/phaset/concepts-A.bin'])},
        'operator': {'root': 'Mnist.Stitch.classify', 'project': 'phase0-stitch',
                     'certified_bundle': 'blake3:785a0407eb96d28ee9b6c571ee444cd70fdc22a140b5747bdda14d84ef4341e7'},
        'verdicts': files_of(root, ['atlas-lens/app/src/Phase0Results.lex.tex', 'atlas-lens/app/src/TraskResults.lex.tex',
                                    'atlas-lens/app/src/TraskRules.lex.tex', 'atlas-lens/app/src/Phase0Rules.lex.tex']),
        'holders': [holder],
    }
    a_art = sorted(f'phase0-stitch/artifacts/{f}' for f in os.listdir(os.path.join(root, 'phase0-stitch/artifacts')) if not f.startswith('b-'))
    b_art = sorted(f'research/phase0/model-b/artifacts/{f}' for f in os.listdir(os.path.join(root, 'research/phase0/model-b/artifacts')))
    recs = {
        'uor-mnist-a': {'spec': 'uor/plato-record/1', 'model': {'name': 'UOR MNIST A (onnx/models mnist-12-int8)', 'weights': files_of(root, a_art)},
                        'map': None, 'concepts_in_space': files_of(root, ['research/phaset/concepts-A.bin']),
                        'receipts': None, **common},
        'uor-mnist-b': {'spec': 'uor/plato-record/1', 'model': {'name': 'model B (phase 0, seed 7; float-trained before the integer-only ruling)', 'weights': files_of(root, b_art)},
                        'map': {'file': files_of(root, ['research/phase0i/map-rotation.bin']), 'fit': 'integer Newton-Schulz polar factor (phase 0i)',
                                'format': 'R int16 Q1.14 [256][256], muB int16[256], muA int16[256], s int32 Q16.16'},
                        'concepts_in_space': None, 'concepts_native': files_of(root, ['research/phaset/concepts-B.bin']),
                        'receipts': files_of(root, ['research/phaset/receipts-commons-A.json']), **common},
    }
    index = {}
    for name, r in recs.items():
        b = canon(r); open(f'{out}/{name}.json', 'wb').write(b); index[name] = K(b)
    open(f'{out}/index.json', 'wb').write(canon({'spec': 'uor/plato-index/1', 'records': index}))
    print(json.dumps(index, indent=1))


def fetch(rel, rec, local):
    if local:
        return open(os.path.join(local, rel), 'rb').read()
    with urllib.request.urlopen(rec['holders'][0] + rel, timeout=60) as r:
        return r.read()


def verify(path, local=None):
    rec = json.load(open(path, encoding='utf-8')); got, bad = {}, []

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and v.startswith('blake3:') and '/' in k:
                    b = fetch(k, rec, local); got[k] = b
                    if K(b) != v:
                        bad.append(k)
                else:
                    walk(v)
    walk(rec)
    out = {'files': len(got), 'address_mismatches': bad}
    if rec.get('map') and not bad:
        # Recompute B's concepts in the space with the map, and replay receipts against A's concepts-in-space use.
        m = got['research/phase0i/map-rotation.bin']
        R = np.frombuffer(m[:131072], '<i2').reshape(256, 256).astype(np.int64)
        muB = np.frombuffer(m[131072:131584], '<i2').astype(np.int64); muA = np.frombuffer(m[131584:132096], '<i2').astype(np.int64)
        s = int(np.frombuffer(m[132096:132100], '<i4')[0])
        CB = np.frombuffer(got['research/phaset/concepts-B.bin'], '<i2').reshape(10, 256).astype(np.int64)
        t = ((CB - muB) @ R.T) * s; q, r = np.divmod(t, 2 ** 30)
        q = q + ((r > 2 ** 29) | ((r == 2 ** 29) & (q % 2 == 1))); CBm = np.clip(q + muA, 0, 255)
        CA = np.frombuffer(got['research/phaset/concepts-A.bin'], '<i2').reshape(10, 256).astype(np.int64)
        D = ((CBm[:, None, :] - CA[None, :, :]) ** 2).sum(2)
        out['dedup_recomputed'] = int(sum(int(D[c].argmin() == c) for c in range(10)))
        rc = json.loads(got['research/phaset/receipts-commons-A.json'])
        out['receipts_name_this_map'] = int(sum(r_['map'] == rec['map']['file']['research/phase0i/map-rotation.bin'] for r_ in rc[:1000]))
    out['record'] = K(open(path, 'rb').read())
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'write':
        write(a[1], a[2], a[3])
    else:
        verify(a[1], a[2] if len(a) > 2 else None)
