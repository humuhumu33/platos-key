# Plato's Key, certified

Reproduces Plato's Key (Hazy Research, 25 Nov 2026). Every rule and verdict is a LexLean theorem checked by Lean's kernel, and every artifact is named by its BLAKE3 address (κ). The plan is in `research/PLATOS-KEY-PROMPT.md`; phase 1's sealed design is in `research/PLATO-P1-DESIGN.md`.

## Restored on 2026-12-03

The original research workspace was deleted from disk before it was committed anywhere. Phase 1 was rebuilt from the session transcript, and these four files match the BLAKE3 addresses recorded when phase 1 was sealed (2026-12-03 15:07 UTC), so they are byte for byte the sealed originals:

| File | κ |
| --- | --- |
| `research/PLATO-P1-DESIGN.md` | `blake3:920ac8bbd35c3f2df6911a8d749bb65bc51f0ff4f1f79459a3b661a6cf82c690` |
| `atlas-lens/app/src/PlatoRules.lex.tex` | `blake3:2ddbf2c62588f037d06d669b2768d95864ac7e030cd432a7fc825726db62fd6b` |
| `lab/platokey/phase1.py` | `blake3:51d1dbec3395bbaf0d7cbebfa2ca77495c08eca6c654da6a88e5d8342f759938` |
| `research/plato/facts.jsonl` | `blake3:ec2e445a60f18bc3ba95ad4464ef2dc70c84c69d4fb072a2cad152268856c024` |

- **The LexLean app was recreated** with `prism-code init`.
- **`Phase2Rules` is a restored subset:** only the four verdict codes that `PlatoRules` uses. The original module also held the MNIST interface rule.

Lost and not recreated:

- the MNIST phase 1 and 2 artifacts;
- the E8 and unification results;
- the same-base and lossy delta results;
- the earlier registry.

Their numbers survive only as text in the session transcript. None of them is needed for Plato's Key phase 1.

Phase 1 had not produced any result before the loss: the one run died at 3,500 of 21,232 facts when the disk filled.

## Phase 0 result: Plato's Key certified end to end on UOR MNIST (2026-12-03)

Verdicts are computed by Lean's kernel in `atlas-lens/app/src/Phase0Results.lex.tex` (11 of 11 theorems).

| | Float-fitted map (phase 0) | Integer-fitted map (phase 0i) | Sealed bar |
| --- | --- | --- | --- |
| Certified package equals the integer reference | 10,000 of 10,000 | 10,000 of 10,000 | all |
| B's front stitched into A's back by one rotation and scale | 9,578 | 9,575 | at least 95% of A's 9,892 (9,398) |
| Random-rotation control | 333 | 1,279 | at most 2,000 |
| Shuffled-fit control | 958 | 1,577 | at most 2,000 |
| Offline replay of the bundle | passes | passes | passes |
| Verdict | supported | supported | |

**What is proved and what is measured.**

- The stitched classifier `Mnist.Stitch.classify` (B's front, the map as runtime bytes, A's back) is verified by Lean: 8 modules, attestation `blake3:8a582383…`. It is compiled by `lexlean production build` into a certified bundle, `blake3:785a0407…`.
- The replay with `production verify-artifact` checks the bundle's bindings offline. It does not re-run Lean's elaboration or kernel check.
- The accuracy counts are measured by running that certified package on the 10,000 test images: about 45 ms per image.

**Floating point:**

- Phase 0i uses none from the models' integer codes to the verdict.
- Model B's training used floating point, before the 2026-12-03 integer-only ruling.
- Phase 0's map fit used floating-point SVD. Phase 0i refits it in integers and loses 3 images of 10,000.

At this scale, the transfer itself, not only the verdict, is a certified computation.

## Phase T result: Trask's practical claims, tested at MNIST scale (2026-12-04)

The post tested is Andrew Trask's (x.com/iamtrask/status/2126324682563416514), on Plato's Key. Lean's kernel computed the verdict in `atlas-lens/app/src/TraskResults.lex.tex`, 16 of 16 theorems. The run is integer only, with no floating point from the models' codes to the verdict. Design: `research/PHASE-T-DESIGN.md`.

| Claim | Result | Sealed bar |
| --- | --- | --- |
| A concept commons: model A classifies by B's concepts, moved into A's space, without retraining | 9,392 of 10,000; with its own concepts A gets 9,565 (98.2% of that) | at least 90% of self |
| The other way: B classifies by A's concepts | 9,153; B's own concepts give 8,925, so 102.6% | at least 90% of self |
| Controls (random rotation, shuffled fit), both directions | 948 to 1,430 | at most 2,000 |
| Deduplication: each of B's 10 concepts lands nearest A's concept for the same digit | 10 of 10; the matched pair is 2.3% to 6.1% of the distance to the nearest wrong one | 10 of 10 |
| Attribution: receipts that name model, map, concepts and image by BLAKE3 recompute from the bytes alone | 10,000 of 10,000; a one-byte change to the map is caught on all 10,000 | all |
| Same lattice cell, judged as 8-value blocks rounded to sixteenths (reported, not judged) | 73 of 320 blocks | |
| Verdict | supported | |

Concepts are each model's integer mean code per digit (10 vectors). They are stored as int16 and named by BLAKE3:

- A: `278365a7…`
- B: `488910c8…`

Model B classifies better with A's concepts than with its own. Borrowing knowledge from a stronger model is the practical point of the post.

**Not tested:** "peak concept", and the cost and safety forecasts. These are counts from the integer reference; the certified nearest-concept root is not yet built.

## Layout

- `research/`: designs, the fact set and (ignored by git) model keys and maps.
- `lab/platokey/`: pipeline code. `run-phase1.sh` runs all three models, one on disk at a time.
- `atlas-lens/`: the LexLean app. Run `npx -y prism-code@0.11.8 check` in it.
