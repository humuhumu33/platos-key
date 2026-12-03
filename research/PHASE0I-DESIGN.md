# Phase 0i: Phase 0 with an integer-only map fit

Sealed (κ in `research/SEALS.md`) before the integer maps are fitted. It follows Ilya's 2026-12-03 ruling: integer-only representations and operations, with no floating point.

## What changes from Phase 0

Only the map fit. Phase 0 fitted R and s with floating-point SVD (numpy). Phase 0i fits them with the integer fitter of integer Phase 1 (`plato-probe fit`, sealed at `blake3:7cbd4f04…`):

- **Inputs.** B's and A's L2 codes on the 60,000 training images, each code n in 0..255 written as the binary32 bits of n. The bits are computed with integers; the value is exact because n < 2²⁴.
- **Fit:**
  - integer means in units of 2⁻⁸;
  - the exact cross-covariance, accumulated in i128;
  - the polar factor by 40 Newton–Schulz iterations in Q2.30;
  - s from integer square roots, in Q16.16.
- **Conversion to Phase 0's map format,** rounding half to even with integers:
  - R from Q2.30 to Q1.14 (int16);
  - μ from units of 2⁻⁸ to whole codes (int16);
  - s unchanged.
- **Controls:**
  - `plato-probe random` with seed 11, keeping the fitted map's μ and s;
  - `plato-probe fit` with shuffle seed 12.

## Unchanged

- Model A.
- Model B (its training used floating point, done before the ruling, and stated wherever Phase 0i is reported).
- The integer reference.
- The certified root `Mnist.Stitch.classify`. The map is runtime input to it, so no rebuild is needed.
- The gate, `Phase0Rules`, unchanged:
  - the certified package agrees with the integer reference on 10,000 of 10,000;
  - the stitched model keeps at least 95% of A's accuracy;
  - each control scores at most 20%;
  - the offline replay passes.

## Status words

- **No floating point** from the B and A codes to the verdict.
- **Measured:** accuracy, computed by the certified package.
- **Proved:** the package computes the LexLean root (Lean's kernel); the verdict is computed by the kernel from the counts.
