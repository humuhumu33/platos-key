"""Generate the certified LLM map operator: LexLean project `phase2-operator`, root `Op.MapOp.apply`.

usage: python -I make_operator.py <template project with lakefile.toml, lake-manifest.json, lean-toolchain, lexlean.toml> <out>

Input bytes (little-endian): din u32, dout u32, s i32 (Q16.16), muIn[din] i32 (units 2^-8), muOut[dout] i32,
R[dout][din] i16 (Q1.14), key[din] u32 (binary32 bits). Output: dout binary32 bit patterns, as Int.
  d_i   = toFixed(key_i) - muIn_i            toFixed: exact to units of 2^-8, half to even, clamped to +-2^30
  acc_j = sum_i R[j][i] * d_i                 |R| <= 2^15, |d| <= 2^31, din <= 4096: |acc| < 2^58
  y_j   = clamp30(rhe(clamp30(rhe(acc_j, 14)) * s, 16) + muOut_j)     |s| <= 2^31: products < 2^62
  out_j = toBits(y_j)                         binary32 nearest y_j * 2^-8, half to even
Integer only: every value is an Int or a Nat; there is no floating-point type in LexLean's core.
"""
import os, re, shutil, sys

src, out = sys.argv[1:3]
for child in (os.listdir(out) if os.path.exists(out) else []):
    p = os.path.join(out, child); shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
os.makedirs(f'{out}/src/Op', exist_ok=True); os.makedirs(f'{out}/production', exist_ok=True)
for f in ('lakefile.toml', 'lake-manifest.json', 'lean-toolchain'):
    shutil.copy(f'{src}/{f}', f'{out}/{f}')
t = open(f'{src}/lexlean.toml', encoding='utf-8').read()
t = re.sub(r'name = "[^"]+"', 'name = "map-operator"', t, count=1)
t = re.sub(r'module_prefix = "[^"]+"', 'module_prefix = "Op"', t)
t = re.sub(r'source_roots = \[.*?\]', 'source_roots = ["src/Op"]', t)
t = re.sub(r'entrypoints = \[.*?\]', 'entrypoints = ["src/Op/MapOp.lex.tex"]', t)
t = re.sub(r'\[\[artifact_source\]\]\nkappa = "[^"]+"\npath = "[^"]+"\n\n', '', t)
open(f'{out}/lexlean.toml', 'w', encoding='utf-8', newline='\n').write(t)

AX = '[Classical.choice, Quot.sound, propext]'
lit = lambda n: ' '.join(f'(cons {i}' for i in range(n)) + ' (nil Nat)' + ')' * n


def d(name, params, result, body, axioms=AX, extra='', tail=''):
    return f'definition{{\n  name: {name},\n  parameters: [{params}],\n  result: {result},\n  body: {body},\n{extra}  axioms: {axioms},\n  executable: true{tail}\n}}\n'


I = lambda v: f'({v} : Int)'
P30, P31, P23, P24 = 1073741824, 2147483648, 8388608, 16777216
m = ['\\begin{lexlean}{MapOp}\n\\useglossary{lexlean.std.bool@1.2.0}\n\\useglossary{lexlean.std.nat@1.2.0}\n\\title{Natural number}\n\\begin{semanticmodule}\n',
     d('addI', 'x : Int, y : Int', 'Int', '(prim subtract x (prim negate y : Int) : Int)', '[]'),
     d('eqI', 'x : Int, y : Int', 'Bool', '((not (prim less_than x y : Bool)) && (not (prim less_than y x : Bool)))', '[propext]'),
     d('leI', 'x : Int, y : Int', 'Bool', '(not (prim less_than y x : Bool))', '[]'),
     d('u8i', 'b : Bytes, i : Nat', 'Int', f'(match (prim index b i : (Option UInt8))\n    | Option.none => {I(0)}\n    | Option.some p => (prim to_int p : Int))'),
     d('u8n', 'b : Bytes, i : Nat', 'Nat', '(match (prim index b i : (Option UInt8))\n    | Option.none => 0\n    | Option.some p => (prim to_nat p : Nat))'),
     d('u32n', 'b : Bytes, i : Nat', 'Nat', '((((u8n b i) + (prim multiply 256 (u8n b (i + 1)) : Nat)) + (prim multiply 65536 (u8n b (i + 2)) : Nat)) + (prim multiply 16777216 (u8n b (i + 3)) : Nat))'),
     d('u32i', 'b : Bytes, i : Nat', 'Int', f'(addI (addI (u8i b i) (prim multiply {I(256)} (u8i b (i + 1)) : Int)) (addI (prim multiply {I(65536)} (u8i b (i + 2)) : Int) (prim multiply {I(16777216)} (u8i b (i + 3)) : Int)))'),
     d('s32', 'b : Bytes, i : Nat', 'Int', f'(let v : Int := (u32i b i); (if (prim less_than v {I(P31)} : Bool) then v else (prim subtract v {I(2 * P31)} : Int)))'),
     d('s16', 'b : Bytes, i : Nat', 'Int', f'(let v : Int := (addI (u8i b i) (prim multiply {I(256)} (u8i b (i + 1)) : Int)); (if (prim less_than v {I(32768)} : Bool) then v else (prim subtract v {I(65536)} : Int)))'),
     d('indices64', '', '(List Nat)', lit(64), '[]'),
     d('indices32', '', '(List Nat)', lit(32), '[]'),
     d('pow2', 'k : Int', 'Int', f'(first (prim list_fold (fun [k] (s : (Int * Int)) (i : Nat) => (if (prim less_than (second s) k : Bool) then ((prim multiply {I(2)} (first s) : Int), (addI (second s) {I(1)})) else s)) ({I(1)}, {I(0)}) (indices64) : (Int * Int)))', '[]'),
     d('floorDiv', 'x : Int, dv : Int', 'Int', f'(if (prim less_than x {I(0)} : Bool) then (prim negate (prim quotient (addI (prim negate x : Int) (prim subtract dv {I(1)} : Int)) dv {I(0)} : Int) : Int) else (prim quotient x dv {I(0)} : Int))', '[]'),
     d('rhe', 'x : Int, k : Int', 'Int', f'(if (leI k {I(0)}) then x else (let dv : Int := (pow2 k); (let q : Int := (floorDiv x dv); (let r : Int := (prim subtract x (prim multiply q dv : Int) : Int); (let h : Int := (pow2 (prim subtract k {I(1)} : Int)); (if (prim less_than h r : Bool) then (addI q {I(1)}) else (if (eqI r h) then (if (eqI (prim remainder q {I(2)} {I(0)} : Int) {I(0)}) then q else (addI q {I(1)})) else q)))))))', '[propext]'),
     d('clamp30', 'x : Int', 'Int', f'(if (prim less_than x {I(-P30)} : Bool) then {I(-P30)} else (if (prim less_than {I(P30)} x : Bool) then {I(P30)} else x))', '[]'),
     d('toFixed', 'b : Bytes, o : Nat', 'Int', (
         f'(let b0 : Int := (u8i b o); (let b1 : Int := (u8i b (o + 1)); (let b2 : Int := (u8i b (o + 2)); (let b3 : Int := (u8i b (o + 3)); '
         f'(let e : Int := (addI (prim multiply {I(2)} (prim remainder b3 {I(128)} {I(0)} : Int) : Int) (prim quotient b2 {I(128)} {I(0)} : Int)); '
         f'(let m0 : Int := (addI (addI (prim multiply {I(65536)} (prim remainder b2 {I(128)} {I(0)} : Int) : Int) (prim multiply {I(256)} b1 : Int)) b0); '
         f'(if (eqI e {I(255)}) then {I(0)} else (let mm : Int := (if (eqI e {I(0)}) then m0 else (addI m0 {I(P23)})); (let k : Int := (prim subtract (if (eqI e {I(0)}) then {I(1)} else e) {I(142)} : Int); '
         f'(let mag : Int := (if (prim less_than {I(7)} k : Bool) then {I(P30)} else (if (leI {I(0)} k) then (clamp30 (prim multiply mm (pow2 k) : Int)) else (if (prim less_than {I(25)} (prim negate k : Int) : Bool) then {I(0)} else (rhe mm (prim negate k : Int))))); '
         f'(if (prim less_than {I(127)} b3 : Bool) then (prim negate mag : Int) else mag)))))))))))'), '[propext]'),
     d('bitLen', 'a : Int', 'Int', f'(first (prim list_fold (fun [a] (s : (Int * Int)) (i : Nat) => (let nx : Int := (if (leI (pow2 (second s)) a) then (addI (second s) {I(1)}) else (first s)); (nx, (addI (second s) {I(1)})))) ({I(0)}, {I(0)}) (indices32) : (Int * Int)))', '[propext]'),
     d('toBits', 'y : Int', 'Int', (
         f'(if (eqI y {I(0)}) then {I(0)} else (let a : Int := (if (prim less_than y {I(0)} : Bool) then (prim negate y : Int) else y); (let n : Int := (bitLen a); '
         f'(let big : Bool := (prim less_than {I(24)} n : Bool); (let m1 : Int := (if big then (rhe a (prim subtract n {I(24)} : Int)) else (prim multiply a (pow2 (prim subtract {I(24)} n : Int)) : Int)); '
         f'(let carry : Bool := (eqI m1 {I(P24)}); (let m : Int := (if carry then {I(P23)} else m1); (let ex : Int := (addI (addI n {I(118)}) (if carry then {I(1)} else {I(0)})); '
         f'(addI (addI (if (prim less_than y {I(0)} : Bool) then {I(P31)} else {I(0)}) (prim multiply ex {I(P23)} : Int)) (prim subtract m {I(P23)} : Int))))))))))'), '[propext]'),
     d('down', 'n : Nat', '(List Nat)', '(match n\n    | Nat.zero => (nil Nat)\n    | Nat.succ r => (cons r (down r)))', '[]', '  recursive_argument: n,\n'),
     d('dot', 'b : Bytes, rOff : Nat, kOff : Nat, muOff : Nat, din : Nat', 'Int',
       '(prim list_fold (fun [b, kOff, muOff, rOff] (acc : Int) (i : Nat) => (addI acc (prim multiply (s16 b (rOff + (prim multiply 2 i : Nat))) (prim subtract (toFixed b (kOff + (prim multiply 4 i : Nat))) (s32 b (muOff + (prim multiply 4 i : Nat))) : Int) : Int))) (0 : Int) (down din) : Int)'),
     d('apply', 'b : Bytes', '(List Int)', (
         '(let din : Nat := (u32n b 0); (let dout : Nat := (u32n b 4); (let s : Int := (s32 b 8); '
         '(let muIn : Nat := 12; (let muOut : Nat := (12 + (prim multiply 4 din : Nat)); (let rOff : Nat := (muOut + (prim multiply 4 dout : Nat)); '
         '(let kOff : Nat := (rOff + (prim multiply 2 (prim multiply din dout : Nat) : Nat)); '
         f'(prim list_fold (fun [b, din, kOff, muIn, muOut, rOff, s] (acc : (List Int)) (j : Nat) => (cons (toBits (clamp30 (addI (rhe (prim multiply (clamp30 (rhe (dot b (rOff + (prim multiply 2 (prim multiply j din : Nat) : Nat)) kOff muIn din) {I(14)})) s : Int) {I(16)}) (s32 b (muOut + (prim multiply 4 j : Nat)))))) acc)) (nil Int) (down dout) : (List Int)))))))))'),
       AX, '', ',\n  production: {effects: [allocation, overflow, recursion], targets: [rust-std]}'),
     'theorem{\n  name: clamp30_stays_within_two_to_the_thirty,\n  parameters: [x : Int],\n'
     f'  statement: (((prim less_than (clamp30 x) {I(-P30)} : Bool) || (prim less_than {I(P30)} (clamp30 x) : Bool)) = false),\n'
     '  proof: linear_arithmetic{definitions: [clamp30]},\n  axioms: [Quot.sound, propext]\n}\n',
     '\\end{semanticmodule}\n\\end{lexlean}\n']
open(f'{out}/src/Op/MapOp.lex.tex', 'w', encoding='utf-8', newline='\n').write('\n'.join(m))
print('wrote', out)
