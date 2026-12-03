# Phase 0: Plato's Key, certified end to end on UOR MNIST

Draft, 2026-12-03. Sealed (κ recorded in the commit message and `research/SEALS.md`) before any map is fitted or any stitched result is computed. Training model B and checking B's own accuracy are setup, not results, and may precede the seal.

## Template

UOR-Foundation/mnist, migrated to LexLean 0.4.4 (`migrate/lexlean-0.4.4`, commit 6346b9c), is model A:

- ten `int_tensor` artifacts;
- `Network.features : List (List Int) → List Int`, the 256 uint8 codes after conv1, pool, conv2 and pool;
- `codes` and `classifyRows` for the fully connected layer and the argmax;
- the production root `Mnist.Model.classify : bytes → result nat`.

## Model B

The same float architecture, trained on the 60,000 MNIST training images with seed 7, then quantised into A's integer scheme:

- int8 per-channel weights, with scale max|w| / 127;
- int32 biases, equal to round(b / (s_in · s_w));
- uint8 activations with zero point 0, and scales calibrated as the maximum over the training set divided by 255;
- int64 multipliers M = round(s_in · s_w / s_out · 2³²), with A's requantisation `clamp(((acc + bias) · M + 2³¹) quot 2³², 0, 255)`.

Only B's front is needed: conv1 and conv2 weights, biases and multipliers, six artifacts.

**Setup observed before sealing.** B trained for 4 epochs with Adam at learning rate 1e-3, batch 128 (`lab/phase0/train_b.py`). On the test set it scores:

- 9,759 of 10,000 in float;
- 9,760 with its integer front and a float fully connected layer.

**Integer reference.** A numpy int64 implementation of `features` and `codes` that reproduces, on all 10,000 test images:

- A's certified package classes, exactly;
- onnxruntime's classes for A.

It is checked before it is used for anything else.

## The map

B's 256 L2 codes are mapped to A's: ẑ_A = μ_A + s R (z_B − μ_B). R and s come from Procrustes on the 60,000 training images' integer codes.

**Fixed point:**

- R in Q1.14 (int16);
- μ_A and μ_B as int16 codes;
- s in Q16.16 (int32);
- products accumulated in int64;
- one rounding, half to even, then clamped to 0..255.

The map's bytes form one runtime input, admitted by its κ. It is not a model artifact.

## The certified root

`Stitch.classify : bytes → result nat contract_violation`. The input is the map bytes (fixed length) followed by a 784-byte image. It runs B's `features`, then `applyMap`, then A's `codes` and argmax.

**Theorems, proved once for all inputs:**

- `applyMap` returns 256 values in 0..255 for every map and every input of the right length;
- for map bytes within the declared bounds, its int64 accumulator stays within ±2⁶² (no overflow);
- the contract: a well-formed input gives a digit ≤ 9.

`lexlean production build` certifies the root. `production verify-artifact` replays the bundle offline.

## Gate (counts; rules in `Phase0Rules`)

On the 10,000 test images:

1. **Exact.** The certified package's class equals the integer reference's on 10,000 of 10,000.
2. **Transfer.** Stitched accuracy is at least 95% of A's own (A: 9,892).
3. **Controls.** A random orthogonal R (same μ and s) and an R fitted on shuffled training pairs each score at most 20% (chance is 10%).
4. **Replay.** `production verify-artifact` passes on the bundle.

The verdict is supported when all four hold.

## Status words

- The stitched transfer is **proved** to be what the certified package computes; the package is certified by Lean's kernel.
- Its accuracy is **measured** with that certified package.
- Whether R is the best map is not claimed.
