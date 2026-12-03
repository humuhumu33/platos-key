# Plato's Key, phase 1, integer only

Draft, 2026-12-03. It replaces `research/PLATO-P1-DESIGN.md` (bf16 in torch), which never produced a result: its one run stopped at 3,500 of 21,232 facts when the disk filled, and only its running recall rate was printed. Ilya ruled on 2026-12-03 that every LLM tensor and operation is integer only, as in prism-hologram-ai, with no floating point anywhere. This design is sealed (κ in `research/SEALS.md`) before any key is extracted.

## Engine

prism-hologram-ai at commit `39160fa`, crate `hologram-ai-cpu-decode`, run natively on the CPU:

- The residual stream is held as binary32 bit patterns and touched only by integer code.
- Each stage is computed exactly and rounded once, half to even. The 4-bit products, RMSNorm, rotary positions, softmax and SiLU all use the engine's integer methods.
- Greedy picks use `pick_with` and the exact head screen. It gives the same token as a full head, proved in the engine (EN-123).

**Additions** (`lab/engine/`):

- `Session::patch(layer, row)` writes a residual in place of the computed one, after one layer, for one step. It was checked on Qwen3-0.6B: a self-patch leaves every token unchanged, and a zero patch changes them.
- A probe of several layers at once.
- A line-protocol server that keeps one model loaded.

Measured on Qwen3-0.6B: 0.23 s per prompt id and 0.34 s per screened greedy step.

**Determinism observed before sealing.** Two runs over 60 facts, with 3 and 2 worker processes, gave identical BLAKE3 for every key at all four candidate blocks.

**Code** (sealed by κ):

- `lab/platokey/phase1i.py`: the orchestrator;
- `lab/platokey/engine.py`: the client;
- `lab/engine/plato-probe-main.rs`: the server, fitting, the random control and exact conversions; it contains no `f32` or `f64`;
- `lab/engine/cpu-decode-patch-hook.diff`: the engine additions, against `39160fa`.

## Models

Base models from three families. Each is an ungated onnx-community q4f16 export that the engine reads, and its `model_q4f16.onnx` must match the Hugging Face LFS SHA-256 recorded at download.

| Family | Export | `model_q4f16.onnx` SHA-256 |
| --- | --- | --- |
| Qwen (in the paper) | `onnx-community/Qwen2.5-1.5B` | `2fe0a266d33fa0dab57dc2f442a9ef0b02fff10f95b8fd0253ff4ad2d4d03432` |
| Llama | `onnx-community/Llama-3.2-1B` | `b04d613759f4c4d520d55e36cb357b4a594ee9c45995f666b33857dd966e77e7` |
| Hugging Face | `onnx-community/SmolLM2-360M-ONNX` | `ed196149bd9f24de0aa78f2ce8c6fa1167f71de9857173d1a231a4cbc01fb1c0` |

Each loads and runs in the engine. On "The capital of France is", Llama and Qwen continue with " Paris"; SmolLM2-360M does not.

These are 4-bit models: integer representations of the originals, each with its own κ. Results are about these models, not the bf16 originals.

## Data

- The same sealed fact set, `research/plato/facts.jsonl` (`blake3:ec2e445a…`): 21,232 facts, of which 9,645 are evaluation facts.
- The same subject split: seed 0, 60/20/20.
- Prompts are tokenised by each model's `tokenizer.json` with the `tokenizers` library, which uses no floating point.
- The last subject token is the last token whose span ends at or before the subject's end.

## Keys and recall

- **Key:** the residual after block ℓ at the last subject token, as binary32 bit patterns, stored exactly.
- **Candidate blocks:** every block from 22% to 38% of depth.
- **Recall:** the screened greedy continuation of the answer's length plus 2 tokens (at most 12). It is judged by the sealed rule: stripped of leading spaces, it starts with the answer ignoring case, and the next character is not a letter or digit.
- **Early stop.** Generation stops as soon as the decoded text settles the rule: it already differs from the answer, or it already holds the answer and the character after it. This gives the same judgment as the full continuation, because the decode of a prefix of the ids is a prefix of the full decode. The one exception is a decode that ends inside a character, shown as U+FFFD, and then generation continues.

## The map, integer only

- **Exact conversion.** Each binary32 key is converted to fixed point `round_half_even(x · 2⁸)` in int64, computed from its bits.
- **Means:** μ_A and μ_B, the integer means of the training keys, rounded half to even.
- **Cross-covariance:** C = Z̃_Bᵀ Z̃_A, exact, in int64. Bounds are checked on every run; an overflow stops the run.
- **Rotation:** the polar factor of C by Newton–Schulz iteration, X ← (3X − X Xᵀ X) / 2, in Q2.30 fixed point with i128 accumulation and one rounding per product. It starts from C / ‖C‖_F, with the norm by the exact integer square root, and runs 40 iterations, a fixed count.
- **Scale:** s = ‖Z̃_A‖_F / ‖Z̃_B‖_F by integer square roots, in Q16.16.
- **Application.** ẑ = μ_A + s R (z − μ_B) in fixed point, rounded half to even. It is converted back to binary32 bits exactly, rounding once, before it is patched into the recipient.
- **Implementation:** multithreaded Rust (`plato-probe fit`). No floating-point type appears in the fitting or application code; this is checked by a grep for `f32` and `f64` in those files.
- **Training facts:** up to 4,000 facts recalled by both models, chosen with seed 1.

## Layer pair

- To keep integer fitting affordable, the pair (ℓ_A, ℓ_B) is chosen on 200 validation swaps from a 2×2 grid per direction.
- The grid is the candidate blocks nearest 25% and 33% of depth in each model.
- The pair with the most first-token hits wins; ties go to the earliest.

## Test, controls, rules

Unchanged from the float design, and judged by the same sealed `PlatoRules` (`blake3:2ddbf2c6…`):

- **Test:** up to 600 swaps per direction, the same swaps for every condition:
  - the rotation;
  - self-swap;
  - a random semi-orthogonal R with the same μ and s, generated in integers by Newton–Schulz from a seeded integer matrix;
  - R and s fitted on shuffled training pairs;
  - no swap.
- **Directions:** all six.
- **A direction passes** when:
  - self-swap is at least 30%;
  - the rotation keeps at least 60% of self-swap;
  - every control is at most 3%.
- **Phase 1 verdict:**
  - not interpreted when three or more directions fail on self-swap;
  - otherwise supported when 4 of 6 directions pass.

## Determinism check (reported)

On 50 sampled facts per model, every key's κ is computed twice, by two separate runs of the engine, and must be equal. The κ values are listed in the results.

## Cost

**Order:** keys for SmolLM2 (6 processes), then Llama (3), then Qwen (3), then the swaps into each recipient. Measured rates suggest 12 to 24 hours of CPU in total.
