"""Turn phase 1's counts into a LexLean results module; Lean's kernel then computes the verdict.

usage: python -I verdict1.py <keys-dir> <out.lex.tex>
Reads swap-into-<name>.json for each recipient. Writes one `decide` theorem per direction (passes or not), and
the phase verdict from PlatoRules.phaseVerdict(passes, setupFails), each stated as what the counts give.
"""
import json, os, sys

d, out = sys.argv[1:3]
rows = {}
for f in sorted(os.listdir(d)):
    if f.startswith('swap-into-') and f.endswith('.json'):
        rows.update(json.load(open(os.path.join(d, f))))
if len(rows) != 6:
    sys.exit(f'expected 6 directions, found {len(rows)}')


def passes(r):
    n, s, rot, rnd, shf, no = r['test_swaps'], r['self_swap'], r['rotation'], r['random_rotation'], r['shuffled_fit'], r['no_swap']
    self_ok = n >= 1 and 3 * n <= 10 * s
    keep = s >= 1 and 6 * s <= 10 * rot
    ctl = all(100 * c <= 3 * n for c in (rnd, shf, no))
    return self_ok and keep and ctl, self_ok


thms, npass, nsetup = [], 0, 0
for k in sorted(rows):
    r = rows[k]; ok, self_ok = passes(r)
    npass += ok; nsetup += (not self_ok)
    name = 'direction_' + k.replace('->', '_into_').replace('-', '_') + ('_passes' if ok else '_fails')
    args = f"{r['test_swaps']} {r['self_swap']} {r['rotation']} {r['random_rotation']} {r['shuffled_fit']} {r['no_swap']}"
    thms.append(f'theorem{{\n  name: {name},\n  parameters: [],\n  statement: ((PlatoRules::directionPasses {args}) = {"true" if ok else "false"}),\n'
                f'  proof: decide{{}},\n  axioms: [Quot.sound, propext]\n}}\n')
verdict = 'notInterpreted' if nsetup >= 3 else ('supported' if npass >= 4 else 'refuted')
thms.append(f'theorem{{\n  name: phase1_verdict_is_{verdict},\n  parameters: [],\n  statement: ((PlatoRules::phaseVerdict {npass} {nsetup}) = (Phase2Rules::{verdict})),\n'
            f'  proof: decide{{}},\n  axioms: [Quot.sound, propext]\n}}\n')
src = ('\\begin{lexlean}{PlatoResults}\n\\useglossary{lexlean.std.bool@1.2.0}\n\\useglossary{lexlean.std.nat@1.2.0}\n'
       '\\importmodule{Phase2Rules}\n\\importmodule{PlatoRules}\n\\title{Boolean}\n\\begin{semanticmodule}\n' + '\n'.join(thms) +
       '\\end{semanticmodule}\n\\end{lexlean}\n')
open(out, 'w', encoding='utf-8', newline='\n').write(src)
print(f'{npass} of 6 directions pass; {nsetup} fail self-swap; proposed verdict {verdict} (the kernel must agree)')
