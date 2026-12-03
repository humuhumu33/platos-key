"""Plato's Key, phase 1, as sealed in research/PLATO-P1-DESIGN.md.

python -I phase1.py facts <counterfact.json> <facts.jsonl>
python -I phase1.py keys  <model-dir> <name> <facts.jsonl> <out-dir> [--limit N]
python -I phase1.py swap  <model-dir> <name> <facts.jsonl> <out-dir> <donor-name>... [--test N]
"""
import collections, json, math, os, sys, time
import numpy as np

THREADS = 12
TRAIN_CAP, VAL_SWAPS, SPLIT_SEED = 4000, 200, 0


def load_facts(path):
    return [json.loads(l) for l in open(path, encoding='utf-8')]


def build_facts(src, out):
    d = json.load(open(src, encoding='utf-8'))
    rel = collections.defaultdict(dict)
    for r in d:
        rr = r['requested_rewrite']
        rel[rr['relation_id']].setdefault(rr['subject'], (rr['prompt'], rr['target_true']['str']))
    rows = []
    for rid in sorted(rel):
        v = rel[rid]
        top = collections.Counter(a for _, a in v.values()).most_common(1)[0][1]
        for subj in sorted(v):
            tpl, ans = v[subj]
            rows.append({'relation': rid, 'subject': subj, 'prompt': tpl.format(subj), 'answer': ans,
                         'eval': top <= 0.15 * len(v)})
    with open(out, 'w', encoding='utf-8', newline='\n') as w:
        for r in rows:
            w.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n')
    print(len(rows), 'facts,', len({r['relation'] for r in rows}), 'relations;',
          sum(r['eval'] for r in rows), 'eval facts in', len({r['relation'] for r in rows if r['eval']}), 'relations')


def split(facts):
    subs = sorted({f['subject'] for f in facts})
    order = np.random.default_rng(SPLIT_SEED).permutation(len(subs))
    a, b = int(0.6 * len(subs)), int(0.8 * len(subs))
    part = {subs[s]: ('train' if r < a else 'val' if r < b else 'test') for r, s in enumerate(order)}
    return [part[f['subject']] for f in facts]


class LM:
    def __init__(self, path):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        torch.set_num_threads(THREADS)
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(path)
        self.model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16).eval()
        self.blocks = self.model.model.layers
        self.L = len(self.blocks)
        self.layers = list(range(max(1, math.ceil(0.22 * self.L)), math.floor(0.38 * self.L) + 1))

    def encode(self, prompt, subject):
        enc = self.tok(prompt, return_offsets_mapping=True, return_tensors='pt')
        end = prompt.rfind(subject) + len(subject)
        offs = enc.pop('offset_mapping')[0].tolist()
        pos = max(i for i, (a, b) in enumerate(offs) if a < b <= end)
        return enc, pos

    def answer_ids(self, answer):
        return self.tok(' ' + answer, add_special_tokens=False)['input_ids']

    def run(self, prompt, subject, steps, patch=None, keys=False):
        """Greedy continuation of `steps` tokens. patch = (layer, vector) replaces the subject-token
        output of block `layer` on the prompt pass only. Returns (text, first token id, keys or None)."""
        torch = self.torch
        enc, pos = self.encode(prompt, subject)
        handle = None
        if patch is not None:
            layer, vec = patch
            v = torch.as_tensor(np.asarray(vec, np.float32)).to(torch.bfloat16)

            def hook(_m, _i, out):
                h = out[0] if isinstance(out, tuple) else out
                h[0, pos] = v
                return out
            handle = self.blocks[layer - 1].register_forward_hook(hook)
        with torch.no_grad():
            try:
                out = self.model(**enc, output_hidden_states=keys, use_cache=True)
            finally:
                if handle:
                    handle.remove()
            k = {l: out.hidden_states[l][0, pos].float().numpy() for l in self.layers} if keys else None
            nxt = int(out.logits[0, -1].argmax()); ids = [nxt]; pkv = out.past_key_values
            for _ in range(steps - 1):
                o = self.model(input_ids=torch.tensor([[ids[-1]]]), past_key_values=pkv, use_cache=True)
                pkv = o.past_key_values; ids.append(int(o.logits[0, -1].argmax()))
        return self.tok.decode(ids), ids[0], k


def says(text, answer):
    t = text.lstrip(); a = answer
    return t.lower().startswith(a.lower()) and (len(t) == len(a) or not t[len(a)].isalnum())


def steps_for(lm, answer):
    return min(len(lm.answer_ids(answer)) + 2, 12)


def keys(model_dir, name, facts_path, out, limit=None):
    facts = load_facts(facts_path)[:limit] if limit else load_facts(facts_path)
    lm = LM(model_dir); os.makedirs(out, exist_ok=True)
    K = {l: np.zeros((len(facts), lm.model.config.hidden_size), np.float16) for l in lm.layers}
    rec = np.zeros(len(facts), bool); t0 = time.time()
    for i, f in enumerate(facts):
        text, _, k = lm.run(f['prompt'], f['subject'], steps_for(lm, f['answer']), keys=True)
        rec[i] = says(text, f['answer'])
        for l in lm.layers:
            K[l][i] = k[l]
        if i % 500 == 0:
            print(f'{name} {i}/{len(facts)} recall {rec[:i + 1].mean():.3f} {time.time() - t0:.0f}s', flush=True)
    for l in lm.layers:
        np.save(f'{out}/{name}-L{l}.npy', K[l])
    np.save(f'{out}/{name}-recall.npy', rec)
    info = {'name': name, 'blocks': lm.L, 'layers': lm.layers, 'width': lm.model.config.hidden_size,
            'facts': len(facts), 'recalled': int(rec.sum()), 'seconds': round(time.time() - t0)}
    json.dump(info, open(f'{out}/{name}-info.json', 'w'), indent=1)
    print(info, flush=True)


def procrustes(ZA, ZB):
    muA, muB = ZA.mean(0), ZB.mean(0)
    A, B = ZA - muA, ZB - muB
    U, _, Vt = np.linalg.svd(B.T @ A, full_matrices=False)
    return muA, muB, U @ Vt, float(np.linalg.norm(B) / np.linalg.norm(A))


def semi_orthogonal(dB, dA, rng):
    q, _ = np.linalg.qr(rng.standard_normal((max(dA, dB), min(dA, dB))))
    return q if dB >= dA else q.T


def swap(model_dir, name, facts_path, out, donors, n_test=600):
    facts = load_facts(facts_path); part = split(facts)
    lm = LM(model_dir)
    info = {n: json.load(open(f'{out}/{n}-info.json')) for n in donors + [name]}
    load = lambda n, l: np.load(f'{out}/{n}-L{l}.npy').astype(np.float32)
    rec = {n: np.load(f'{out}/{n}-recall.npy') for n in donors + [name]}
    first = [lm.answer_ids(f['answer'])[0] for f in facts]
    KB = {l: load(name, l) for l in info[name]['layers']}
    results = {}
    for A in donors:
        rng = np.random.default_rng(1)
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

        KA = {l: load(A, l) for l in info[A]['layers']}
        vp = partners(va, VAL_SWAPS); best = None; t0 = time.time()
        for lA in info[A]['layers']:
            for lB in info[name]['layers']:
                muA, muB, R, s = procrustes(KA[lA][tr], KB[lB][tr])
                hits = sum(lm.run(facts[j]['prompt'], facts[j]['subject'], 1, patch=(lB, muB + s * R @ (KA[lA][i] - muA)))[1] == first[i] for i, j in vp)
                if best is None or hits > best[0]:
                    best = (hits, lA, lB)
        _, lA, lB = best
        muA, muB, R, s = procrustes(KA[lA][tr], KB[lB][tr])
        Rr = semi_orthogonal(R.shape[0], R.shape[1], rng)
        perm = rng.permutation(len(tr))
        smA, smB, Rs, ss = procrustes(KA[lA][tr], KB[lB][np.array(tr)[perm]])
        os.makedirs(f'{out}/maps', exist_ok=True)
        np.savez(f'{out}/maps/{A}-to-{name}.npz', muA=muA, muB=muB, R=R, s=s, lA=lA, lB=lB)
        cond = {'rotation': lambda i: muB + s * R @ (KA[lA][i] - muA),
                'self_swap': lambda i: KB[lB][i],
                'random_rotation': lambda i: muB + s * Rr @ (KA[lA][i] - muA),
                'shuffled_fit': lambda i: smB + ss * Rs @ (KA[lA][i] - smA),
                'no_swap': None}
        tp = partners(te, n_test); counts = {}
        for c, f in cond.items():
            counts[c] = sum(says(lm.run(facts[j]['prompt'], facts[j]['subject'], steps_for(lm, facts[i]['answer']),
                                        patch=None if f is None else (lB, f(i)))[0], facts[i]['answer']) for i, j in tp)
        results[f'{A}->{name}'] = {'both': len(both), 'train': len(tr), 'val_swaps': len(vp), 'val_hits': best[0],
                                   'layer_donor': lA, 'layer_recipient': lB, 'scale': s, 'test_swaps': len(tp),
                                   **counts, 'seconds': round(time.time() - t0)}
        print(f'{A}->{name}', results[f'{A}->{name}'], flush=True)
    json.dump(results, open(f'{out}/swap-into-{name}.json', 'w'), indent=1)


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k, d: int(a[a.index(k) + 1]) if k in a else d
    pos = [x for i, x in enumerate(a) if not x.startswith('--') and (i == 0 or not a[i - 1].startswith('--'))]
    if pos[0] == 'facts':
        build_facts(pos[1], pos[2])
    elif pos[0] == 'keys':
        keys(pos[1], pos[2], pos[3], pos[4], opt('--limit', None))
    elif pos[0] == 'swap':
        swap(pos[1], pos[2], pos[3], pos[4], pos[5:], opt('--test', 600))
