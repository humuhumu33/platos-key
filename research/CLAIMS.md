# What we validate and deliver: the Plato's Key thread, claim by claim

Source: Vivien Cheng's thread (x.com/viviencheng__/status/2125631050319831474, 25 Nov 2026) and the Hazy Research post it links. Each claim below gets a validation with a gate sealed in LexLean before it runs, artifacts named by BLAKE3 (UOR), and a stated role for the Atlas. The status words are the programme's: **proved** (Lean's kernel), **computed** (exact integer code), **measured** (a model run under sealed rules; verdict computed by the kernel from counts).

| # | Thread claim | Our validation | Phase | Gate (sealed) | Strongest status reachable |
| --- | --- | --- | --- | --- | --- |
| 1 | One rotation and one global scale let an LLM use another's representations: 41% transfer against 55% self-swap, 12 LLMs, 8 families | Same map, same metric, three ungated families at 1–1.7B, all six directions, self-swap and three controls | 1 | per direction: self-swap ≥ 30%, rotation ≥ 60% of self-swap, controls ≤ 3%; 4 of 6 directions | measured at LLM scale; **proved end to end** at MNIST scale (phase 0) |
| 2 | Chains A→B→C keep 99% of direct A→C without running B; "each LLM a rotated view of one latent space" | A hub C with one map per model; every pair served through C, and chains through a third model | 2 | hub and chains keep ≥ 95% of the direct map in every pair | measured; composition of maps **proved** for the integer operator |
| 3 | 256 principal components per model keep a median 74% of full-rotation transfer | The rank curve 16, 64, 256 on the hub | 2 | reported against the published curve; C is sealed at ≤ 256 dimensions | measured |
| 4 | Rotated keys recover 18% of dark memories, facts stored but not recalled | The three dark-memory checks, then rotated donor keys | 3 | recovery ≥ 10%, controls ≤ 2% (only if phase 1 passes) | measured |
| 5 | Next: knowledge transfer without retraining, and latent communication | The swap as a product: `platokey swap` with a receipt anyone can recheck | 3 | `verify` recomputes the integer key bit for bit and rejects three planted defects | computed and proved per receipt |

The Atlas question is ours, not the thread's: does the hub prefer the verified Atlas orientation over its proved decoy? That is phase 2, test P4, and is expected to be refuted.

## How the three are used

- **LexLean** checks every rule and verdict, compiles the integer map operator once to certified Rust, and, at MNIST scale, certifies the whole stitched model.
- **UOR** names every model file, fact set, key, map, rule, receipt and result by BLAKE3, so a claim is a set of addresses anyone can recompute.
- **The Atlas** (atlas-core, 167 theorems) supplies the hub's reproducible gauge and lattice coordinates, which is a convention, and one falsifiable test against its decoy.

## Phase 0: Plato's Key, certified end to end, on UOR MNIST

UOR-Foundation/mnist is the template:

- one LexLean model whose parameters are `int_tensor` artifacts tied by the kernel to their bytes;
- a production root, `classify : bytes → result nat`, compiled by `lexlean production build` into a certified Rust bundle;
- the bundle replays offline with `production verify-artifact`, and returns onnxruntime's class on 10,000 of 10,000 test images.

Phase 0 applies Plato's Key to it, so that, at this scale, nothing is merely tested:

- **Models.** Two MNIST models in that form: A is the zoo model; B is trained on a new seed and quantised into A's graph. Their artifacts are named by κ.
- **Map.** The rotation and scale from B's features into A's, fitted on training images, become integer artifacts with their κ.
- **Root.** `stitchedClassify : bytes → result nat` runs B's front, applies the map with the certified integer operator, and finishes with A's back. It is certified by `production build`, and its bundle replays offline.
- **Gate (sealed).** The certified stitched package equals its exact integer reference on all 10,000 test images. Its accuracy keeps at least 95% of A's. Random and shuffled maps stay near chance.
- **What it shows.** At MNIST scale, the transfer itself, not only the verdict, is a certified computation. A stranger replays it from the bundle with no Lean and no network.
- **Known blocker and its fix.** Before the workspace was lost, the stitched model was certified with its 65,536-value map as model artifacts. Certificates reached 52–72 MB, and the run then ran out of disk. Phase 0 instead passes the map to `applyMap` as runtime bytes admitted by κ, the operator-once design in `ATLAS-AND-LEXLEAN.md`, so the certificate no longer grows with the map.

The lost workspace already measured the uncertified version of this. A to B transferred at L1 9,729 and L2 9,795 of 10,000, against 9,785 for B alone, with controls at most 1,648. A hub of four models kept at least 95% of the direct maps in 12 of 12 pairs. Phase 0 makes those runs certified and reproducible; the gate is sealed again before it runs.
