"""Plato's Key, phase 1, integer only, as sealed in research/PLATO-P1I-DESIGN.md. No floating-point value is created.

python -I phase1i.py keys <exe> <model-dir> <name> <facts.jsonl> <out-dir> <workers>
python -I phase1i.py swap <exe> <model-dir> <name> <facts.jsonl> <out-dir> <workers> <donor-name>...
"""
import collections, json, multiprocessing as mp, os, subprocess, sys, time
import numpy as np
from blake3 import blake3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Engine

TRAIN_CAP, VAL_SWAPS, TEST_SWAPS, SPLIT_SEED = 4000, 200, 600, 0


def load_facts(path):
    return [json.loads(l) for l in open(path, encoding='utf-8')]


def split(facts):
    subs = sorted({f['subject'] for f in facts})
    order = np.random.default_rng(SPLIT_SEED).permutation(len(subs))
    a, b = (6 * len(subs)) // 10, (8 * len(subs)) // 10
    part = {subs[s]: ('train' if r < a else 'val' if r < b else 'test') for r, s in enumerate(order)}
    return [part[f['subject']] for f in facts]


def says(text, answer):
    t = text.lstrip(); a = answer
    return t.lower().startswith(a.lower()) and (len(t) == len(a) or not t[len(a)].isalnum())


def decided(text, answer):
    """The sealed judgment if the text so far already settles it, else None. Exact: a byte-level decode of a prefix
    of the ids is a prefix of the full decode unless it ends inside a character, which shows as U+FFFD."""
    if '�' in text:
        return None
    t = text.lstrip().lower(); a = answer.lower()
    if not t:
        return None
    if not (a.startswith(t) or t.startswith(a)):
        return False
    if t.startswith(a) and len(t) > len(a):
        return not t[len(a)].isalnum()
    return None


class Refused(Exception):
    """The integer engine refused a step (for example NormRefused, FL-57): it computes exactly or not at all."""


def recall(e, prompt, subject, answer, probe=(), **patch):
    """Greedy continuation of min(answer length + 2, 12) tokens, judged by `says`, stopping as soon as it is settled.
    Raises Refused when the engine refuses a step; the amendment of 2026-12-03 counts that as not recalled."""
    steps = min(e.answer_len(answer) + 2, 12)
    try:
        _, gen, keys = e.run(prompt, subject, 1, probe=probe, **patch)
        while True:
            text = e.tok.decode(gen)
            d = decided(text, answer)
            if d is not None:
                return d, keys
            if len(gen) >= steps:
                return says(text, answer), keys
            gen.append(e.ask({'op': 'more'})['gen'][0])
    except RuntimeError as err:
        raise Refused(str(err)) from err


def blocks(L):
    """Candidate blocks: every block from 22% to 38% of depth (1-based block numbers)."""
    return list(range(max(1, (22 * L + 99) // 100), (38 * L) // 100 + 1))


def nearest(L, pct, cands):
    t = pct * L  # target block * 100
    return min(cands, key=lambda b: (abs(100 * b - t), b))


# ---------------- keys ----------------

def keys_worker(args):
    exe, md, facts, idx, cands = args
    e = Engine(exe, md); out = []
    for n, i in enumerate(idx):
        f = facts[i]
        try:
            r, k = recall(e, f['prompt'], f['subject'], f['answer'], probe=[b - 1 for b in cands])
            out.append((i, r, {b: k[b - 1] for b in cands}, None))
        except Refused as why:
            out.append((i, False, None, str(why)))
        if n % 1000 == 999:
            print(f'worker {idx[0]}: {n + 1} of {len(idx)}', flush=True)
    e.close()
    return out


def keys(exe, md, name, facts_path, out, workers):
    """Resumable (amendment 2): results go to on-disk arrays as each batch of 200 facts finishes, so a crashed engine
    loses at most its batch; a rerun does only the facts not yet done. The computation per fact is unchanged."""
    from numpy.lib.format import open_memmap
    facts = load_facts(facts_path); os.makedirs(out, exist_ok=True); n = len(facts)
    e = Engine(exe, md); L, H = e.info['layers'], e.info['hidden']; e.close()
    cands = blocks(L); t0 = time.monotonic_ns()
    mm = lambda path, dt, shape: open_memmap(path, mode='r+' if os.path.exists(path) else 'w+', dtype=dt, shape=shape)
    K = {b: mm(f'{out}/{name}-B{b}.partial.npy', '<u4', (n, H)) for b in cands}
    done = mm(f'{out}/{name}-done.partial.npy', 'u1', (n,))           # 0 to do, 1 not recalled, 2 recalled, 3 refused
    why_path = f'{out}/{name}-refused.partial.json'
    refused = {int(k): v for k, v in json.load(open(why_path)).items()} if os.path.exists(why_path) else {}
    todo = [i for i in range(n) if done[i] == 0]
    batches = [todo[i:i + 200] for i in range(0, len(todo), 200)]
    print(f'{name}: {n - len(todo)} of {n} facts already done; {len(todo)} to do', flush=True)
    jobs = [(exe, md, facts, bt, cands) for bt in batches]
    with mp.Pool(workers) as pool:
        for k, res in enumerate(pool.imap_unordered(keys_worker, jobs)):
            for i, r, kk, why in res:
                if why is not None:
                    refused[i] = why; done[i] = 3
                    continue
                for b in cands:
                    K[b][i] = kk[b]
                done[i] = 2 if r else 1
            for b in cands:
                K[b].flush()
            done.flush(); json.dump({str(i): v for i, v in refused.items()}, open(why_path, 'w'))
            print(f'{name}: {int((done != 0).sum())} of {n} done', flush=True)
    rec = done == 2
    for b in cands:
        np.save(f'{out}/{name}-B{b}.npy', np.asarray(K[b]))
    np.save(f'{out}/{name}-recall.npy', rec)
    json.dump(sorted(refused), open(f'{out}/{name}-refused.json', 'w'))
    final = {b: np.load(f'{out}/{name}-B{b}.npy') for b in cands}
    info = {'name': name, 'layers': L, 'hidden': H, 'blocks': cands, 'facts': n, 'recalled': int(rec.sum()),
            'refused': len(refused), 'refused_reasons': dict(collections.Counter(refused.values())),
            'seconds_last_run': (time.monotonic_ns() - t0) // 10 ** 9,
            'kappa': {str(b): 'blake3:' + blake3(final[b].tobytes()).hexdigest() for b in cands}}
    json.dump(info, open(f'{out}/{name}-info.json', 'w'), indent=1); print(info, flush=True)
    del K, done
    for f in [f'{out}/{name}-B{b}.partial.npy' for b in cands] + [f'{out}/{name}-done.partial.npy', why_path]:
        os.remove(f)


# ---------------- swaps ----------------

def swap_worker(args):
    exe, md, facts, jobs, maps = args
    e = Engine(exe, md)
    for nm, path in maps.items():
        e.load_map(nm, path)
    out = []
    for tag, i, j, lB, kind, payload in jobs:
        f, g = facts[i], facts[j]
        if kind == 'first':        # validation: first-token hit
            ids_ans = e.tok.encode(' ' + f['answer'], add_special_tokens=False).ids
            try:
                _, gen, _ = e.run(g['prompt'], g['subject'], 1, patch_layer=lB - 1, map_name=payload[0], key=payload[1])
                out.append((tag, int(gen[0] == ids_ans[0])))
            except RuntimeError:
                out.append((tag, 0)); out.append((tag + '_refused', 1))
        else:
            patch = {} if kind == 'none' else ({'patch_layer': lB - 1, 'row': payload} if kind == 'row'
                                               else {'patch_layer': lB - 1, 'map_name': payload[0], 'key': payload[1]})
            try:
                r, _ = recall(e, g['prompt'], g['subject'], f['answer'], **patch)
                out.append((tag, int(r)))
            except Refused:
                out.append((tag, 0)); out.append((tag + '_refused', 1))
    e.close()
    return out


def parallel(exe, md, facts, jobs, maps, workers):
    chunks = [(exe, md, facts, jobs[w::workers], maps) for w in range(workers)]
    res = collections.Counter()
    with mp.Pool(workers) as pool:
        for part in pool.imap_unordered(swap_worker, chunks):
            for tag, hit in part:
                res[tag] += hit
    return res


def swap(exe, md, name, facts_path, out, workers, donors):
    facts = load_facts(facts_path); part = split(facts)
    e = Engine(exe, md); first = [e.tok.encode(' ' + f['answer'], add_special_tokens=False).ids[0] for f in facts]; e.close()
    info = {n: json.load(open(f'{out}/{n}-info.json')) for n in donors + [name]}
    rec = {n: np.load(f'{out}/{n}-recall.npy') for n in donors + [name]}
    LB = info[name]['layers']; gB = sorted({nearest(LB, 25, info[name]['blocks']), nearest(LB, 33, info[name]['blocks'])})
    os.makedirs(f'{out}/maps', exist_ok=True); results = {}
    for A in donors:
        rng = np.random.default_rng(1); t0 = time.monotonic_ns()
        both = [i for i in range(len(facts)) if rec[A][i] and rec[name][i]]
        tr = [i for i in both if part[i] == 'train']; tr = [tr[k] for k in sorted(rng.permutation(len(tr))[:TRAIN_CAP])]
        va = [i for i in both if part[i] == 'val' and facts[i]['eval']]
        te = [i for i in both if part[i] == 'test' and facts[i]['eval']]

        def partners(idx, cap):
            pool = collections.defaultdict(list)
            for j in idx:
                pool[facts[j]['relation']].append(j)
            prs = []
            for i in [idx[k] for k in rng.permutation(len(idx))]:
                c = [j for j in pool[facts[i]['relation']] if facts[j]['subject'] != facts[i]['subject']
                     and facts[j]['answer'] != facts[i]['answer'] and first[j] != first[i]]
                if c:
                    prs.append((i, c[rng.integers(len(c))]))
                if len(prs) == cap:
                    break
            return prs

        LA = info[A]['layers']; gA = sorted({nearest(LA, 25, info[A]['blocks']), nearest(LA, 33, info[A]['blocks'])})
        KA = {b: np.load(f'{out}/{A}-B{b}.npy') for b in gA}; KB = {b: np.load(f'{out}/{name}-B{b}.npy') for b in gB}
        dA, dB = info[A]['hidden'], info[name]['hidden']

        def fit(bA, bB, path, shuffle=None):
            pa, pb = f'{out}/maps/.trB.bin', f'{out}/maps/.trA.bin'
            KB[bB][tr].tofile(pa); KA[bA][tr].tofile(pb)
            cmd = [os.path.abspath(exe), 'fit', pa, pb, str(len(tr)), str(dB), str(dA), path] + ([str(shuffle)] if shuffle is not None else [])
            subprocess.run(cmd, check=True)
            return 'blake3:' + blake3(open(path, 'rb').read()).hexdigest()

        vp = partners(va, VAL_SWAPS); best = None; kappas = {}
        for bA in gA:
            for bB in gB:
                p = f'{out}/maps/{A}-to-{name}-B{bA}-B{bB}.map'; kappas[f'{bA},{bB}'] = fit(bA, bB, p)
                jobs = [('v', i, j, bB, 'first', ('m', KA[bA][i].tolist())) for i, j in vp]
                hits = parallel(exe, md, facts, jobs, {'m': p}, workers)['v']
                if best is None or hits > best[0]:
                    best = (hits, bA, bB)
        _, bA, bB = best
        real = f'{out}/maps/{A}-to-{name}-B{bA}-B{bB}.map'
        rnd, shf = f'{out}/maps/{A}-to-{name}-random.map', f'{out}/maps/{A}-to-{name}-shuffled.map'
        subprocess.run([os.path.abspath(exe), 'random', real, '11', rnd], check=True)
        k_shf = fit(bA, bB, shf, shuffle=12)
        tp = partners(te, TEST_SWAPS); jobs = []
        for i, j in tp:
            jobs += [('rotation', i, j, bB, 'map', ('real', KA[bA][i].tolist())),
                     ('self_swap', i, j, bB, 'row', KB[bB][i].tolist()),
                     ('random_rotation', i, j, bB, 'map', ('rnd', KA[bA][i].tolist())),
                     ('shuffled_fit', i, j, bB, 'map', ('shf', KA[bA][i].tolist())),
                     ('no_swap', i, j, bB, 'none', None)]
        counts = parallel(exe, md, facts, jobs, {'real': real, 'rnd': rnd, 'shf': shf}, workers)
        results[f'{A}->{name}'] = {'both': len(both), 'train': len(tr), 'val_swaps': len(vp), 'val_hits': best[0],
                                   'block_donor': bA, 'block_recipient': bB, 'test_swaps': len(tp),
                                   **{c: counts[c] for c in ('rotation', 'self_swap', 'random_rotation', 'shuffled_fit', 'no_swap')},
                                   'refused': {c: counts[c + '_refused'] for c in ('v', 'rotation', 'self_swap', 'random_rotation', 'shuffled_fit', 'no_swap')},
                                   'maps': {'fitted': kappas, 'random': 'blake3:' + blake3(open(rnd, 'rb').read()).hexdigest(), 'shuffled': k_shf},
                                   'seconds': (time.monotonic_ns() - t0) // 10 ** 9}
        print(f'{A}->{name}', results[f'{A}->{name}'], flush=True)
    json.dump(results, open(f'{out}/swap-into-{name}.json', 'w'), indent=1)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'keys':
        keys(a[1], a[2], a[3], a[4], a[5], int(a[6]))
    elif a[0] == 'swap':
        swap(a[1], a[2], a[3], a[4], a[5], int(a[6]), a[7:])
