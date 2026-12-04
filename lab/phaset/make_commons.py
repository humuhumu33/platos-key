"""Add the certified concept-commons root to the phase 0 stitch project: `Mnist.Commons.classify`. Integer only.

usage: python -I make_commons.py <phase0-stitch project>

Input bytes: the map (132,100; layout in phase0/fit_map.py), then 10 concepts as int16[10][256] (5,120), then a
784-byte image, then one mode byte. Mode 0: model A borrows B's concepts. The image goes through A's front, B's
native concepts are carried into A's space by the map, and the digit is the nearest concept. Mode 1: model B
borrows A's concepts. The image goes through B's front and is carried into A's space, and the digit is the
nearest of A's native concepts. Nearest is the smallest integer squared distance, ties to the lower digit, as
lab/phaset/commons.py computes it.
"""
import os, re, sys

proj = sys.argv[1]
AX = '[Classical.choice, Quot.sound, propext]'


def d(name, params, result, body, axioms=AX, tail=''):
    return f'definition{{\n  name: {name},\n  parameters: [{params}],\n  result: {result},\n  body: {body},\n  axioms: {axioms},\n  executable: true{tail}\n}}\n'


lit = lambda n: ' '.join(f'(cons {i}' for i in range(n)) + ' (nil Nat)' + ')' * n
COFF, IOFF, MOFF, LEN = 132100, 137220, 138004, 138005
m = ['\\begin{lexlean}{Commons}\n\\useglossary{lexlean.std.bool@1.2.0}\n\\useglossary{lexlean.std.nat@1.2.0}\n'
     '\\importmodule{Core}\n\\importmodule{Params}\n\\importmodule{Network}\n\\importmodule{NetworkB}\n\\importmodule{Stitch}\n'
     '\\title{Natural number}\n\\begin{semanticmodule}\n',
     d('indices10', '', '(List Nat)', lit(10), '[]'),
     d('imageRow', 'b : Bytes, r : Nat', '(List Int)', f'(Core::reverse (prim list_fold (fun [b, r] (acc : (List Int)) (c : Nat) => (cons (Stitch::byteAt b (({IOFF} + (prim multiply r 28 : Nat)) + c)) acc)) (nil Int) (Stitch::indices28) : (List Int)))'),
     d('imageRows', 'b : Bytes', '(List (List Int))', '(Core::reverseRows (prim list_fold (fun [b] (acc : (List (List Int))) (r : Nat) => (cons (imageRow b r) acc)) (nil (List Int)) (Stitch::indices28) : (List (List Int))))'),
     d('concept', 'b : Bytes, c : Nat', '(List Int)', f'(Core::reverse (prim list_fold (fun [b, c] (acc : (List Int)) (k : Nat) => (cons (Stitch::i16 b ({COFF} + (prim multiply 2 ((prim multiply 256 c : Nat) + k) : Nat))) acc)) (nil Int) (Stitch::indices256) : (List Int)))'),
     d('conceptsNative', 'b : Bytes', '(List (List Int))', '(Core::reverseRows (prim list_fold (fun [b] (acc : (List (List Int))) (c : Nat) => (cons (concept b c) acc)) (nil (List Int)) (indices10) : (List (List Int))))'),
     d('carried', 'b : Bytes, ps : (List (List Int))', '(List (List Int))', '(Core::reverseRows (prim list_fold (fun [b] (acc : (List (List Int))) (p : (List Int)) => (cons (Stitch::mapped b p) acc)) (nil (List Int)) ps : (List (List Int))))'),
     d('diff', 'f : (List Int), p : (List Int)', '(List Int)', '(Core::reverse (prim list_fold (fun [f, p] (acc : (List Int)) (k : Nat) => (cons (prim subtract (Params::at f k) (Params::at p k) : Int) acc)) (nil Int) (Stitch::indices256) : (List Int)))'),
     d('distances', 'f : (List Int), ps : (List (List Int))', '(List Int)', '(Core::reverse (prim list_fold (fun [f] (acc : (List Int)) (p : (List Int)) => (let e : (List Int) := (diff f p); (cons (Core::dot e e) acc))) (nil Int) ps : (List Int)))'),
     # The first smallest: a distance replaces the best only when strictly smaller, from a bound no distance reaches
     # (256 values of at most 255^2 each are below 2^25).
     d('argminFirst', 'xs : (List Int)', 'Nat', '(second (first (prim list_fold (fun (s : ((Int * Nat) * Nat)) (x : Int) => (let best : Int := (first (first s)); (let bi : Nat := (second (first s)); (let i : Nat := (second s); (let better : Bool := (prim less_than x best : Bool); (((if better then x else best), (if better then i else bi)), (i + 1))))))) (((4611686018427387904 : Int), 0), 0) xs : ((Int * Nat) * Nat))))', '[]'),
     d('borrowsB', 'b : Bytes', 'Nat', '(argminFirst (distances (Network::features (imageRows b)) (carried b (conceptsNative b))))'),
     d('borrowsA', 'b : Bytes', 'Nat', '(argminFirst (distances (Stitch::mapped b (NetworkB::features (imageRows b))) (conceptsNative b)))'),
     d('commonsDigit', 'b : Bytes', 'Nat', f'(if (Stitch::eqI (Stitch::byteAt b {MOFF}) (0 : Int)) then (borrowsB b) else (borrowsA b))'),
     'definition{\n  name: IsInput,\n  parameters: [b : Bytes],\n  result: Prop,\n  body: ((prim length b : Nat) = ' + str(LEN) + '),\n  axioms: []\n}\n',
     'definition{\n  name: isInputCheck,\n  parameters: [b : Bytes],\n  result: Bool,\n  body: ((prim length b : Nat) =? ' + str(LEN) + '),\n  axioms: [],\n  executable: true\n}\n',
     'theorem{\n  name: is_input_check_sound,\n  parameters: [b : Bytes],\n  statement: (((isInputCheck b) = true) -> (IsInput b)),\n  proof: linear_arithmetic{definitions: [IsInput, isInputCheck]},\n  axioms: [propext]\n}\n',
     'definition{\n  name: IsDigit,\n  parameters: [b : Bytes, y : Nat],\n  result: Prop,\n  body: (y <= 9),\n  axioms: []\n}\n',
     'definition{\n  name: isDigitCheck,\n  parameters: [b : Bytes, y : Nat],\n  result: Bool,\n  body: (y <=? 9),\n  axioms: [],\n  executable: true\n}\n',
     'theorem{\n  name: is_digit_check_sound,\n  parameters: [b : Bytes, y : Nat],\n  statement: (((isDigitCheck b y) = true) -> (IsDigit b y)),\n  proof: linear_arithmetic{definitions: [IsDigit, isDigitCheck]},\n  axioms: [propext]\n}\n',
     'contract{\n  name: CommonsClassifier,\n  axioms: [propext],\n  input: {name: b, type: Bytes},\n  output: {name: y, type: Nat},\n  postcondition: IsDigit,\n  precondition: IsInput,\n'
     '  validators: [\n    {predicate: postcondition, sound: is_digit_check_sound, validator: isDigitCheck},\n    {predicate: precondition, sound: is_input_check_sound, validator: isInputCheck}\n  ]\n}\n',
     f'realization{{\n  name: CommonsNet,\n  axioms: {AX},\n  descriptor: deterministic{{\n    body: (prim subtract 9 (prim subtract 9 (commonsDigit b) : Nat) : Nat)\n  }},\n  executable: true,\n  input: {{name: b, type: Bytes}},\n  output: Nat\n}}\n',
     f'theorem{{\n  name: commons_net_digit,\n  parameters: [b : Bytes],\n  statement: ((IsInput b) -> (IsDigit b (CommonsNet b))),\n  proof: linear_arithmetic{{definitions: [CommonsNet, IsDigit]}},\n  axioms: {AX}\n}}\n',
     f'evidence{{\n  name: CommonsEvidence,\n  axioms: {AX},\n  claims: [satisfies_contract{{theorem: commons_net_digit}}],\n  contract: {{member: CommonsClassifier}},\n  realization: {{member: CommonsNet}}\n}}\n',
     f'model{{\n  name: CommonsModel,\n  axioms: {AX},\n  contract: {{member: CommonsClassifier}},\n  evidence: [{{member: CommonsEvidence}}],\n  realization: {{member: CommonsNet}}\n}}\n',
     f'definition{{\n  name: classify,\n  parameters: [b : Bytes],\n  result: (Result Nat ContractViolation),\n  body: checked_apply{{\n    arguments: [b],\n    checks: [precondition],\n    model: CommonsModel,\n    type_arguments: []\n  }},\n'
     f'  axioms: {AX},\n  executable: true,\n  production: {{effects: [allocation, overflow], targets: [rust-std]}}\n}}\n',
     '\\end{semanticmodule}\n\\end{lexlean}\n']
open(f'{proj}/src/Mnist/Commons.lex.tex', 'w', encoding='utf-8', newline='\n').write('\n'.join(m))
t = open(f'{proj}/lexlean.toml', encoding='utf-8').read()
if 'Commons.lex.tex' not in t:
    t = re.sub(r'entrypoints = \[(.*?)\]', lambda g: 'entrypoints = [' + ', '.join(sorted(set([x.strip() for x in g.group(1).split(',')] + ['"src/Mnist/Commons.lex.tex"']))) + ']', t, count=1)
    open(f'{proj}/lexlean.toml', 'w', encoding='utf-8', newline='\n').write(t)
print('wrote Commons')
