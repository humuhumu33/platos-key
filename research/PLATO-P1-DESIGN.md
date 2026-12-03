# Plato's Key, phase 1: replication on three models

Sealed before any key is extracted for the run. Rules: `atlas-lens/app/src/PlatoRules.lex.tex`. Code: `lab/platokey/phase1.py`.

## The earlier attempt, diagnosed (atlas-core phase 4)

Rotation transfer reached 21–29% against controls of 3–16%, and no pair passed. The design caused three faults:

1. **Too few training facts.** About 300 facts recalled by both models fitted a rotation in 1,536–2,048 dimensions, so most of the rotation was left undetermined.
2. **Recall judged on the first answer token.** Answers that share a first token ("United States", "United Kingdom") counted as hits, inflating the controls.
3. **Relations dominated by a few answers.** For example, 74% of one relation's answers are "Antarctica", so a random key often lands on the donor's answer by chance.

## Data

- **Source:** CounterFact (ROME, MIT licence), `counterfact.json`, SHA-256 `d017056125178a13728594e66a801357a8db9ed7973a7425554bb4271de9fc6f`.
- **Facts:** one per (relation, subject), the first record's prompt, and the true target as the answer. That gives 21,232 facts over 34 relations (`research/plato/facts.jsonl`).
- **Evaluation facts:** relations whose most common answer covers at most 15% of the relation. That gives 9,645 facts over 15 relations. Validation and test use only these; training uses all facts.
- **Split:** by subject, seed 0, 60% train, 20% validation, 20% test. The same split is used for every model.

## Models

Base models from three families. Each file must match its Hugging Face LFS SHA-256:

| Model | SHA-256 |
| --- | --- |
| Qwen/Qwen2.5-1.5B | `a961db72e75d52b18e6b0c9d379e51a26973b233385e0e127fdda7d648aec796` |
| HuggingFaceTB/SmolLM2-1.7B | `1193528982f4ac0c0b707ce36fd7dc03a0ef6f3e1a432deb886dce2e90c300c0` |
| tiiuae/Falcon3-1B-Base | `9c2c3117923ab2e22e8d07a92cd8fd069ce70a8b1c8557894194bbfd8fcee196` |

All run in bf16 on CPU, one at a time.

## Method

- **Key:** the hidden state at the last subject token, the output of block ℓ. Candidates are every block from 22% to 38% of depth.
- **Recall:** greedy continuation (answer length plus 2 tokens, at most 12). A fact is recalled when the text, stripped of leading spaces, starts with the answer (ignoring case) and the next character is not a letter or digit.
- **Map:** ẑ_B = μ_B + s R (z_A − μ_A). R = UVᵀ from the thin SVD of Z̃_Bᵀ Z̃_A, s = ‖Z̃_B‖_F / ‖Z̃_A‖_F. It is fitted on up to 4,000 training facts recalled by both models, chosen with seed 1.
- **Layer pair:** the pair with the most first-token hits on 200 validation swaps. Ties go to the earliest pair.
- **Swaps:** for a donor fact i, the partner j is a fact of the same relation that both models recall. It has a different subject, a different answer and a different first answer token in the recipient's tokenizer. The swap writes the key into the recipient's state at j's last subject token at block ℓ_B, on the prompt pass only. A hit means the recipient's greedy continuation of j's prompt says i's answer, under the recall rule.
- **Test:** up to 600 swaps per direction, the same swaps for every condition:
  - rotation;
  - self-swap (the recipient's own key for i);
  - random semi-orthogonal R with the same μ and s;
  - R and s fitted on shuffled training pairs;
  - no swap.
- **Directions:** all six.

## Rules (in counts, `PlatoRules`)

A direction passes when all of these hold, with n test swaps:

- self-swap hits ≥ 30% of n;
- rotation hits ≥ 60% of self-swap hits;
- each of the three controls ≤ 3% of n.

**Phase 1 verdict:**

- If three or more directions fail the self-swap condition, the verdict is not interpreted, because the setup itself does not work.
- Otherwise it is supported when at least 4 of 6 directions pass, and refuted if not.

The published medians (41% transfer, 55% self-swap, controls at most 2.2%) pass the direction rule.

## Disk

- One model on disk at a time, deleted after use. Each is re-downloaded for the swap pass and checked again by SHA-256.
- Keys are stored as float16 for the candidate layers only.
