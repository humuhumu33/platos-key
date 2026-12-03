# Using the verified Atlas and LexLean in Plato's Key

Plan for phases 2 and 3, written 2026-12-03 before any phase 2 run. It is not yet sealed: each test below is sealed with its own design and rules when it is run.

## The rule this plan follows

Use each verified object where its proof does real work:

- **As infrastructure, where any outcome is useful:** it fixes coordinates, computes exactly, and checks receipts.
- **As a hypothesis, where it can fail:** it is tested against the strongest null that exists.

Never use it as evidence by assumption. atlas-core's own final report (1 December 2026) found the Atlas tied or lost against same-size nulls in every sharpened test on language models. The object is sound; the claim that models prefer it is not established.

## The Atlas (UOR-Foundation/atlas-core)

Pinned at commit `2fb8764b39135988c76d3e8ff3c76decb1f7cee3`:

| Item | Value |
| --- | --- |
| 96-cell object | `blake3:b5f1bc9228d25eb73fa62cfc62ff656a31d95f10ac3b542afdb440b863535b47` |
| Canonical address, from its inner-product table | `blake3:d97353491d1c9b7e6a353d192e80e36932365fd6501614ed8f012f078f5897b5` |
| Holo with all proofs | `blake3:729f035f84ad17cc56cb8563ea122b68048afbe323942c8f7ef490f3c7342363` |
| App | 167 of 167 theorems |

**What is proved:**

- One object: 96 cells = 96 byte classes = 96 label-graph vertices = 96 roots of E8.
- Its census of inner products is (1, 20, 54, 20, 1) from every cell, and it is a tight frame (evenly spread over all 8 dimensions).
- It has a forced block structure: blocks of 2, 4, 8, 16, 24 and 48.
- A decoy exists: 96 vectors with the same census and frame that are not the Atlas.

### Uses as infrastructure (phase 2)

1. **Import the object; do not retype it.** The hub's lattice code uses atlas-core's `E8`, `Bridge`, `Classes` and `Equivariant` modules at the pinned commit, as a LexLean source package if prism-code supports one, otherwise vendored with each file's κ checked on import. Every hub definition is then checked by Lean against the same proved object, and every verdict cites its κ.
2. **A canonical gauge for the hub.**
   - The problem: a hub built by generalised Procrustes is defined only up to a rotation, so two people building it get different coordinates for the same space.
   - The fix: cut C (256 dimensions) into 32 blocks of 8, and fix each block's orientation by a deterministic rule tied to the Atlas frame. Each hub vector is then described by its inner products with the 96 roots in each block: 3,072 integers per vector.
   - Proved in atlas-core: this description is lossless and unchanged by the Atlas's symmetries. So C gets one reproducible, checkable coordinate system with a κ.
   - This is a convention, not evidence. atlas-core also proved that any evenly spread anchor set does the same.
3. **Exact lattice coordinates.** A mapped key rounded to scaled E8 in each block has integer coordinates that `E8.isRoot`-style parity checks verify exactly. The κ of those integers names one lattice cell.

### Uses as a hypothesis (phase 2, test P4)

- **Question:** does the Atlas orientation of E8 in C transfer better, at equal point density, than its nulls?
- **Nulls:**
  - the proved decoy, as the primary null;
  - turned copies of the Atlas;
  - 20 random orientations;
  - D8 and Z8.
- **Supported only if** the Atlas beats the decoy and the top 5% of the random orientations in every model pair.
- **Expect a refutation,** as at MNIST scale and in atlas-core. It is still worth running once at LLM scale on a hub that works, because atlas-core's own LLM run never got past its replication gate.

### Not run, and why

- **Maps constrained to commute with the Atlas symmetries.** atlas-core computed that in 8 dimensions only multiples of the identity commute with the generators. Such a map is one scale per block, which is trivial.
- **Shared cell addresses across models.** Refuted at MNIST scale: 33–34% of blocks shared, against 30% for the null. It is reported, not judged, if phase 2 computes it anyway.

## LexLean (UOR-Foundation/lexlean)

LexLean is a verified compiler. A production root compiles to a Rust package together with a per-root certificate, checked by Lean's kernel, that the Rust means what the source means.

### Uses (phases 2 and 3)

1. **Rules and verdicts** (already in use): every threshold is a theorem, and every verdict is computed by the kernel from counts.
2. **Certified execution of the map, certified once.**
   - The root is `applyMap : Bytes → Bytes`. It takes the map (fixed-point rotation, scale and means) and a key (int16) as runtime bytes, and returns the mapped key, using i64 accumulators and rounding half to even.
   - Theorems proved once, for all inputs:
     - the accumulator never overflows for keys and weights within the stated bounds;
     - applying two maps equals applying their product, within a stated rounding bound;
     - the output is within its bound.
   - `lexlean production build` compiles it to certified Rust. Phase 2's integer pipeline calls that Rust, so the numbers behind every integer transfer verdict come from certified compiled code, not from numpy.
   - Cost: one certificate per root, whatever the map size. The maps are data admitted by κ, not model artifacts, which avoids the cost of about 1 KB per parameter measured for whole-model certificates.
3. **Fast iteration, then certify.** `lexlean production project` (PR #674) gives the same Rust without certifying, while the operator is being written. `production build` then certifies it. The test running now checks that the two write identical files on MNIST.
4. **Receipts checked in a verified guest (phase 3).** prism-code packages the operator and the verdict modules as a holo. `platokey verify` runs that holo on the receipt: the guest recomputes the mapped key and its κ and reports a match or the first mismatch, offline, with nothing to trust beyond the holo's own κ.

### Not claimed

- LexLean does not certify an LLM's float forward pass, and this plan does not try.
- LexLean's integer neural kernels can certify a model at MNIST scale, which is how the earlier stitch was certified. At LLM scale the keys and the recipient's answer are tested, not proved, and every result says so.
