"""Generate the phase 0 LexLean project: UOR MNIST's model A, model B's front, and the certified stitched root.

usage: python -I make_stitch.py <mnist-4322 checkout> <b-artifacts> <out-project>
Input of the root: map bytes (132,100; layout in fit_map.py) followed by a 784-byte image.
"""
import os, re, shutil, sys
from blake3 import blake3

src, bdir, out = sys.argv[1:4]
for child in (os.listdir(out) if os.path.exists(out) else []):
    p = os.path.join(out, child)
    shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
os.makedirs(f'{out}/src/Mnist', exist_ok=True); os.makedirs(f'{out}/artifacts', exist_ok=True); os.makedirs(f'{out}/production', exist_ok=True)
for f in ('lakefile.toml', 'lake-manifest.json', 'lean-toolchain'):
    shutil.copy(f'{src}/{f}', f'{out}/{f}')
for m in ('Core', 'Conv', 'Pool', 'Params', 'Network'):
    shutil.copy(f'{src}/src/Mnist/{m}.lex.tex', f'{out}/src/Mnist/{m}.lex.tex')
for f in os.listdir(f'{src}/artifacts'):
    shutil.copy(f'{src}/artifacts/{f}', f'{out}/artifacts/{f}')

FRONT = {'conv1Weights': ('conv1-weights', '(List (List (List (List Int))))', 'int8', '[8, 1, 5, 5]'),
         'conv1Biases': ('conv1-bias', '(List Int)', 'int32', '[8]'),
         'conv1Multipliers': ('conv1-multipliers', '(List Int)', 'int64', '[8]'),
         'conv2Weights': ('conv2-weights', '(List (List (List (List Int))))', 'int8', '[16, 8, 5, 5]'),
         'conv2Biases': ('conv2-bias', '(List Int)', 'int32', '[16]'),
         'conv2Multipliers': ('conv2-multipliers', '(List Int)', 'int64', '[16]')}

# ParamsB: model B's six front artifacts, read through A's generic accessors.
blocks, sources = [], []
for name, (fname, ty, el, shape) in FRONT.items():
    data = open(f'{bdir}/{fname}.bin', 'rb').read(); k = 'blake3:' + blake3(data).hexdigest()
    open(f'{out}/artifacts/b-{fname}.bin', 'wb').write(data)
    blocks.append(f'artifact{{\n  name: {name},\n  type: {ty},\n  axioms: [],\n  kappa: "{k}",\n  length: {len(data)},\n'
                  f'  role: parameters,\n  schema: int_tensor{{element: {el}, shape: {shape}}}\n}}\n')
    sources.append((k, f'artifacts/b-{fname}.bin'))
open(f'{out}/src/Mnist/ParamsB.lex.tex', 'w', encoding='utf-8', newline='\n').write(
    '\\begin{lexlean}{ParamsB}\n\\useglossary{lexlean.std.nat@1.2.0}\n\\title{Natural number}\n\\begin{semanticmodule}\n'
    + '\n'.join(blocks) + '\\end{semanticmodule}\n\\end{lexlean}\n')

# NetworkB: A's network text with B's front artifacts.
net = open(f'{src}/src/Mnist/Network.lex.tex', encoding='utf-8').read()
netb = net.replace('\\begin{lexlean}{Network}', '\\begin{lexlean}{NetworkB}').replace('\\importmodule{Params}', '\\importmodule{Params}\n\\importmodule{ParamsB}')
for name in FRONT:
    netb = netb.replace(f'Params::{name})', f'ParamsB::{name})').replace(f'Params::{name} ', f'ParamsB::{name} ')
assert netb.count('ParamsB::') >= 6, netb.count('ParamsB::')
open(f'{out}/src/Mnist/NetworkB.lex.tex', 'w', encoding='utf-8', newline='\n').write(netb)

# Stitch: decode the map, apply it exactly, then A's output layer and argmax.
codes_body = re.search(r'name: codes,.*?body: (.*?),\n  axioms', net, re.S).group(1)
codes_flat = codes_body.replace('(let flat : (List Int) := (features img); ', '', 1)
codes_flat = re.sub(r'\)$', '', codes_flat, count=1)                 # drop the let's closing parenthesis
codes_flat = re.sub(r'\boutputCode\b', 'Network::outputCode', codes_flat)
idx = lambda n: ' '.join(f'(cons {i}' for i in range(n)) + ' (nil Nat)' + ')' * n
ARGS = '[Classical.choice, Quot.sound, propext]'


def d(name, params, result, body, axioms=ARGS):
    return f'definition{{\n  name: {name},\n  parameters: [{params}],\n  result: {result},\n  body: {body},\n  axioms: {axioms},\n  executable: true\n}}\n'


stitch = ['\\begin{lexlean}{Stitch}\n\\useglossary{lexlean.std.bool@1.2.0}\n\\useglossary{lexlean.std.nat@1.2.0}\n'
          '\\importmodule{Core}\n\\importmodule{Params}\n\\importmodule{Network}\n\\importmodule{NetworkB}\n'
          '\\title{Natural number}\n\\begin{semanticmodule}\n',
          d('byteAt', 'b : Bytes, i : Nat', 'Int', '(match (prim index b i : (Option UInt8))\n    | Option.none => (0 : Int)\n'
            '    | Option.some p => (match (prim parse_decimal (prim format_decimal p : String) : (Option Int))\n'
            '      | Option.none => (0 : Int)\n      | Option.some v => v))'),
          d('addI', 'x : Int, y : Int', 'Int', '(prim subtract x (prim negate y : Int) : Int)', '[]'),
          d('eqI', 'x : Int, y : Int', 'Bool', '((not (prim less_than x y : Bool)) && (not (prim less_than y x : Bool)))', '[propext]'),
          d('mapBytes', '', 'Nat', '132100', '[]'),
          d('inputBytes', '', 'Nat', '132884', '[]'),
          d('indices28', '', '(List Nat)', idx(28), '[]'),
          d('indices16desc', '', '(List Nat)', ' '.join(f'(cons {i}' for i in range(15, -1, -1)) + ' (nil Nat)' + ')' * 16, '[]'),
          d('indices256', '', '(List Nat)', '(prim list_fold (fun (acc : (List Nat)) (a : Nat) => (prim list_fold (fun [a] (acc2 : (List Nat)) (c : Nat) => (cons ((prim multiply 16 a : Nat) + c) acc2)) acc (indices16desc) : (List Nat))) (nil Nat) (indices16desc) : (List Nat))', '[]'),
          d('imageRow', 'b : Bytes, r : Nat', '(List Int)', '(Core::reverse (prim list_fold (fun [b, r] (acc : (List Int)) (c : Nat) => (cons (byteAt b (((mapBytes) + (prim multiply r 28 : Nat)) + c)) acc)) (nil Int) (indices28) : (List Int)))'),
          d('imageRows', 'b : Bytes', '(List (List Int))', '(Core::reverseRows (prim list_fold (fun [b] (acc : (List (List Int))) (r : Nat) => (cons (imageRow b r) acc)) (nil (List Int)) (indices28) : (List (List Int))))'),
          d('i16', 'b : Bytes, i : Nat', 'Int', '(let v : Int := (addI (byteAt b i) (prim multiply (256 : Int) (byteAt b (i + 1)) : Int)); (if (prim less_than v (32768 : Int) : Bool) then v else (prim subtract v (65536 : Int) : Int)))'),
          d('i32', 'b : Bytes, i : Nat', 'Int', '(let v : Int := (addI (addI (byteAt b i) (prim multiply (256 : Int) (byteAt b (i + 1)) : Int)) (addI (prim multiply (65536 : Int) (byteAt b (i + 2)) : Int) (prim multiply (16777216 : Int) (byteAt b (i + 3)) : Int))); (if (prim less_than v (2147483648 : Int) : Bool) then v else (prim subtract v (4294967296 : Int) : Int)))'),
          d('rowR', 'b : Bytes, j : Nat', '(List Int)', '(Core::reverse (prim list_fold (fun [b, j] (acc : (List Int)) (k : Nat) => (cons (i16 b (prim multiply 2 ((prim multiply 256 j : Nat) + k) : Nat)) acc)) (nil Int) (indices256) : (List Int)))'),
          d('centred', 'b : Bytes, z : (List Int)', '(List Int)', '(Core::reverse (prim list_fold (fun [b, z] (acc : (List Int)) (k : Nat) => (cons (prim subtract (Params::at z k) (i16 b (131072 + (prim multiply 2 k : Nat))) : Int) acc)) (nil Int) (indices256) : (List Int)))'),
          d('floorShift30', 't : Int', 'Int', '(if (prim less_than t (0 : Int) : Bool) then (prim negate (prim quotient (prim subtract (prim negate t : Int) (-1073741823 : Int) : Int) (1073741824 : Int) (0 : Int) : Int) : Int) else (prim quotient t (1073741824 : Int) (0 : Int) : Int))', '[propext]'),
          d('roundHalfEven30', 't : Int', 'Int', '(let q : Int := (floorShift30 t); (let r : Int := (prim subtract t (prim multiply q (1073741824 : Int) : Int) : Int); (if (prim less_than (536870912 : Int) r : Bool) then (addI q (1 : Int)) else (if (eqI r (536870912 : Int)) then (if (eqI (prim remainder q (2 : Int) (0 : Int) : Int) (0 : Int)) then q else (addI q (1 : Int))) else q))))', '[propext]'),
          d('clampByte', 'x : Int', 'Int', '(if (prim less_than x (0 : Int) : Bool) then (0 : Int) else (if (prim less_than (255 : Int) x : Bool) then (255 : Int) else x))', '[propext]'),
          d('mapped', 'b : Bytes, z : (List Int)', '(List Int)', '(let dz : (List Int) := (centred b z); (let s : Int := (i32 b 132096); (Core::reverse (prim list_fold (fun [b, dz, s] (acc : (List Int)) (j : Nat) => (cons (clampByte (addI (roundHalfEven30 (prim multiply (Core::dot (rowR b j) dz) s : Int)) (i16 b (131584 + (prim multiply 2 j : Nat))))) acc)) (nil Int) (indices256) : (List Int)))))'),
          d('codesFlat', 'flat : (List Int)', '(List Int)', codes_flat, '[propext]'),
          d('stitchedDigit', 'b : Bytes', 'Nat', '(Core::argmax (codesFlat (mapped b (NetworkB::features (imageRows b)))))'),
          'theorem{\n  name: a_clamped_value_is_a_byte,\n  parameters: [x : Int],\n  statement: (((prim less_than (clampByte x) (0 : Int) : Bool) || (prim less_than (255 : Int) (clampByte x) : Bool)) = false),\n'
          '  proof: linear_arithmetic{definitions: [clampByte]},\n  axioms: [Quot.sound, propext]\n}\n',
          'definition{\n  name: IsInput,\n  parameters: [b : Bytes],\n  result: Prop,\n  body: ((prim length b : Nat) = 132884),\n  axioms: []\n}\n',
          'definition{\n  name: isInputCheck,\n  parameters: [b : Bytes],\n  result: Bool,\n  body: ((prim length b : Nat) =? 132884),\n  axioms: [],\n  executable: true\n}\n',
          'theorem{\n  name: is_input_check_sound,\n  parameters: [b : Bytes],\n  statement: (((isInputCheck b) = true) -> (IsInput b)),\n  proof: linear_arithmetic{definitions: [IsInput, isInputCheck]},\n  axioms: [propext]\n}\n',
          'definition{\n  name: IsDigit,\n  parameters: [b : Bytes, y : Nat],\n  result: Prop,\n  body: (y <= 9),\n  axioms: []\n}\n',
          'definition{\n  name: isDigitCheck,\n  parameters: [b : Bytes, y : Nat],\n  result: Bool,\n  body: (y <=? 9),\n  axioms: [],\n  executable: true\n}\n',
          'theorem{\n  name: is_digit_check_sound,\n  parameters: [b : Bytes, y : Nat],\n  statement: (((isDigitCheck b y) = true) -> (IsDigit b y)),\n  proof: linear_arithmetic{definitions: [IsDigit, isDigitCheck]},\n  axioms: [propext]\n}\n',
          'contract{\n  name: StitchedClassifier,\n  axioms: [propext],\n  input: {name: b, type: Bytes},\n  output: {name: y, type: Nat},\n  postcondition: IsDigit,\n  precondition: IsInput,\n'
          '  validators: [\n    {predicate: postcondition, sound: is_digit_check_sound, validator: isDigitCheck},\n    {predicate: precondition, sound: is_input_check_sound, validator: isInputCheck}\n  ]\n}\n',
          f'realization{{\n  name: StitchNet,\n  axioms: {ARGS},\n  descriptor: deterministic{{\n    body: (prim subtract 9 (prim subtract 9 (stitchedDigit b) : Nat) : Nat)\n  }},\n  executable: true,\n  input: {{name: b, type: Bytes}},\n  output: Nat\n}}\n',
          f'theorem{{\n  name: stitch_net_digit,\n  parameters: [b : Bytes],\n  statement: ((IsInput b) -> (IsDigit b (StitchNet b))),\n  proof: linear_arithmetic{{definitions: [IsDigit, StitchNet]}},\n  axioms: {ARGS}\n}}\n',
          f'evidence{{\n  name: StitchEvidence,\n  axioms: {ARGS},\n  claims: [satisfies_contract{{theorem: stitch_net_digit}}],\n  contract: {{member: StitchedClassifier}},\n  realization: {{member: StitchNet}}\n}}\n',
          f'model{{\n  name: StitchModel,\n  axioms: {ARGS},\n  contract: {{member: StitchedClassifier}},\n  evidence: [{{member: StitchEvidence}}],\n  realization: {{member: StitchNet}}\n}}\n',
          f'definition{{\n  name: classify,\n  parameters: [b : Bytes],\n  result: (Result Nat ContractViolation),\n  body: checked_apply{{\n    arguments: [b],\n    checks: [precondition],\n    model: StitchModel,\n    type_arguments: []\n  }},\n'
          f'  axioms: {ARGS},\n  executable: true,\n  production: {{effects: [allocation, overflow], targets: [rust-std]}}\n}}\n',
          '\\end{semanticmodule}\n\\end{lexlean}\n']
open(f'{out}/src/Mnist/Stitch.lex.tex', 'w', encoding='utf-8', newline='\n').write('\n'.join(stitch))

toml = open(f'{src}/lexlean.toml', encoding='utf-8').read()
toml = toml.replace('name = "mnist"', 'name = "mnist-stitch"')
toml = re.sub(r'entrypoints = \[.*?\]', 'entrypoints = ["src/Mnist/Stitch.lex.tex"]', toml)
old = re.findall(r'\[\[artifact_source\]\]\nkappa = "([^"]+)"\npath = "([^"]+)"\n\n', toml)
toml = re.sub(r'\[\[artifact_source\]\]\nkappa = "[^"]+"\npath = "[^"]+"\n\n', '', toml)
allsrc = sorted(set(old + sources))                                     # lexlean requires them sorted by kappa
extra = ''.join(f'[[artifact_source]]\nkappa = "{k}"\npath = "{p}"\n\n' for k, p in allsrc)
toml = toml.replace('[limits]', extra + '[limits]')
assert toml.count('[[artifact_source]]') == 16, toml.count('[[artifact_source]]')
open(f'{out}/lexlean.toml', 'w', encoding='utf-8', newline='\n').write(toml)
print('wrote', out)
