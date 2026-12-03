# Prompt: Plato's Key, certified with LexLean, addressed with UOR, organised by ATLAS

Restored on 2026-12-03 from the session transcript after the original workspace was lost. It contains every edit made before the loss. Repository: this one (`platos-key`), which replaces the old workspace's `PHASES.md` and `research/registry.json`.

You are continuing a research programme in this repository. Read this whole prompt, then `README.md`, then `research/PLATO-P1-DESIGN.md`, before doing anything. Work in small sealed steps, and report to Ilya briefly in plain prose.

## 0. End goal and user experience

**End goal, in one sentence:** a person can take what one open LLM knows about a subject, hand it to a different LLM through one shared space, and check with a proof (not trust) that the hand-over did what is claimed.

**Who uses it:** a researcher or developer working with open models (confirmed by Ilya, 2026-12-03). It is not a chat product, and it does not make any model smarter in general.

**What they get:** a command-line tool, `platokey`, built in `lab/platokey/`. Its commands are:

1. **Add a model.** `platokey fit --model Qwen/Qwen2.5-1.5B` downloads the model, checks its SHA-256, extracts keys on the sealed training facts, and fits one map from the model into the hub space C. One map per model, never one per pair: adding the tenth model costs one fit, not nine.
2. **Swap a key.** `platokey swap --donor <model> --recipient <model> --subject France --prompt "The capital of Germany is"` prints the recipient's answer before the swap ("Berlin") and after it ("Paris"). It also writes a receipt naming, by κ, both models, both maps, the integer key before and after mapping, the rule module and the result.
3. **Verify a receipt.** `platokey verify receipt.json`, run offline by anyone holding the files, re-hashes every artifact. It recomputes the integer map exactly, and runs Lean's kernel on the rules and on the pair's verdict. It answers `verified` or names the first thing that does not match.
4. **Show compatibility.** `platokey table` prints, for every pair of registered models: transfer, self-swap, retention, controls, and the kernel's verdict (supported or refuted), each with its κ.

**What the experience promises, and what it does not.**

- It promises that every number and every receipt can be re-checked by a stranger, and that a refuted pair is shown as refuted.
- It does not promise high transfer. The published median is 41% of swaps (73% of self-swap), only for factual keys at one token and one layer. Expect similar or lower at 1B scale.
- A swap that fails is a normal outcome, and the receipt says so.

**Acceptance demo**, the definition of done for the whole programme:

1. On a clean checkout, on this laptop, three models from three families are fitted into C.
2. The France-to-Germany swap flips the answer for at least one pair.
3. Its receipt verifies offline.
4. `platokey table` shows all three pairs with kernel verdicts computed from the sealed test counts, whatever those verdicts are.

## 1. Goal

Reproduce Plato's Key on open LLMs, and deliver it as a certified result:

- **LexLean kernel:** every rule, threshold, verdict and map operator is a LexLean definition with theorems that Lean's kernel checks. Every verdict is computed by the kernel from counts.
- **UOR:** every model file, fact set, split, key matrix, map, result and rule is named by its BLAKE3 address (κ).
- **ATLAS:** each model has one map into a shared hub space C, and pairs are served by composing two maps through C. The Atlas/E8 orientation of C is tested, not assumed.

The thesis: there is one canonical space C, stated as a LexLean model, and a certified map R_M from each tested model into C. Swapping in states mapped through C must keep at least a sealed fraction of the recipient's own self-swap accuracy, while controls stay near zero. "Any LLM" stays empirical, shown model by model.

## 2. What Plato's Key actually did

Source: https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key. It is a blog post with no paper and no code.

**Factual recall as key and value.** Early-to-middle layers build a key at the last subject token, and later layers retrieve the value. The method swaps one hidden state, at one token, at one layer.

**The map.** Fit: Z̃_B Z̃_Aᵀ = U Σ Vᵀ by thin SVD, R = U Vᵀ, s = ‖Z̃_B‖_F / ‖Z̃_A‖_F. Apply: ẑ_B = μ_B + s R (z_A − μ_A). R may be semi-orthogonal. It is fitted in closed form on fewer than 5,000 training facts both models recall.

**Data and layers.** About 8,800 facts over 16 relations, split by subject into train, validation and test. The layer pair is chosen by validation transfer; choosing it by mKNN similarity gives about a tenth as much. Transfer peaks at 22–38% of the recipient's depth.

**Metric.** Transfer accuracy is the share of swaps after which the recipient generates the donor's answer, against a self-swap reference and random and shuffled rotation controls.

| Measure | Result |
| --- | --- |
| Transfer, median | 41% (range 34–46%) |
| Self-swap, median | 55% |
| Retention (transfer ÷ self-swap), median | 73% (range 60–93%) |
| Controls | at most 2.2% |
| Chains A→B→C against direct A→C | median 99%; 40 of 47 at 95% or above, none below 92% |
| Top-k principal components against the full rotation | 16 keep 4%, 256 keep 74%, 512 keep 87% |
| Dark memories | 1,463 of 2,600 misses are dark; rotated keys recover 267 (18%); controls at most 1.1% |

**Related work, all checked on arXiv:** 2405.07987 (Platonic Representation Hypothesis), 2209.15430 (relative representations), 2209.04836 (Git Re-Basin), 2607.10034 (MLPs are Hebbians), 2610.39302 (PRH proved for JEPAs), 2611.33304 (PRH in Jacobian space).

## 3. What this programme has established

- **At MNIST scale** (results survive only in the transcript): the stitch A→B passed; a hub of four models passed (chains keep at least 95% of direct maps in 12 of 12 pairs); fusion was refuted; the Atlas orientation of E8 was refuted (it beat the top 5% of random orientations in 0 of 12 pairs); shared E8 cell addresses were refuted.
- **Certification cost:** certificates grow by about 1 KB per parameter, so certify operators once with universal theorems and admit data by κ.
- **The earlier LLM attempt** (atlas-core phase 4) failed on three setup faults, diagnosed in `research/PLATO-P1-DESIGN.md`.

## 4. How every step must run

1. **Seal before running.** A design file and a LexLean rules module, with each rule proved and one planted defect shown to fail. Record κ and a UTC timestamp, commit, then run. Never move a bar after seeing a result; a near miss is a refutation, reported with its margin.
2. **Verdicts come from the kernel**, from counts, in a `*Results.lex.tex` module.
3. **Every artifact gets a κ.** Model files must match Hugging Face's published SHA-256.
4. **Downloaded data:** its own empty directory, Python with `-I`, never `trust_remote_code`.
5. **Disk:** C: is shared with WSL, and a full C: crashes WSL and other sessions. Check free space before each step, stop below 5 GB, keep one model on disk at a time, and delete downloads after use.
6. **Memory:** close what you can before a run; a 1.5B model needs about 3.5 GB of free RAM in bf16.
7. **Scope:** LexLean certifies rules, verdicts and the integer map operator. It does not certify an LLM's float forward pass, which is tested, not proved.

## 5. The phases

The ultimate goal is to validate and deliver every claim of the Plato's Key thread. `research/CLAIMS.md` maps each claim to its phase, its sealed gate and the strongest status reachable.

**Phase 0. Plato's Key certified end to end on UOR MNIST.** UOR-Foundation/mnist is the template: parameters as `int_tensor` artifacts, a production root, a certified Rust bundle that replays offline.

- Two MNIST models, a fitted integer map, and a stitched root that uses the certified `applyMap` operator with the map as runtime bytes. This avoids the certificate and disk wall that stopped the earlier attempt.
- **Gate:**
  - the package equals its integer reference on all 10,000 test images;
  - it keeps at least 95% of A's accuracy;
  - the controls stay near chance.
- It runs on CPU, and is the one place where the transfer itself is certified, not only the verdict.

**Phase 1. Replicate, judged by the kernel.** Sealed in `research/PLATO-P1-DESIGN.md` with `PlatoRules`: CounterFact facts, Qwen2.5-1.5B, SmolLM2-1.7B and Falcon3-1B-Base, all six directions, self-swap and three controls. A direction passes when self-swap is at least 30%, the rotation keeps at least 60% of self-swap, and every control stays at or below 3%; phase 1 is supported when 4 of 6 directions pass, and not interpreted when 3 or more fail on self-swap.

**Phase 2. ATLAS hub and certified maps.** How the verified Atlas (atlas-core, pinned at `2fb8764b`) and LexLean's certified compiler are used, and where each is a convention versus a test, is in `research/ATLAS-AND-LEXLEAN.md`. In short:

- Import the Atlas's proved modules rather than retyping them, and use it to fix the hub's gauge (a verified convention).
- Test its orientation against the proved decoy (the hypothesis).
- Run the map as one certified production root, `applyMap : Bytes → Bytes`, compiled to Rust.

- Each model gets one map into the hub space C (at most 256 dimensions, either one anchor model's principal components or a generalised Procrustes mean; seal one). The hub must keep at least 95% of the direct maps' transfer in every pair.
- Maps become integer artifacts named by κ (rotation in fixed point, keys in int16). The integer map operator is proved once in LexLean, including that its accumulator cannot overflow and that composing two maps equals one map up to a stated rounding bound. A sealed random sample of applications is checked by the kernel; integer transfer must be at least 98% of float transfer.
- The Atlas/E8 orientation test is repeated at LLM scale; a refutation is the expected and acceptable outcome.

**Phase 2b. Exact integer keys and swaps (added 2026-12-03).**

- **Why.** A receipt that names a key by its κ can only be re-checked if every machine computes exactly the same bits for that key. Float matrix products do not: hologram's own docs record three different results for one f32 product on three targets. Integer arithmetic with exact accumulation does.
  - Integers do not make the model more precise. They make it exact and repeatable, which is what verification needs.
  - This follows uor-matmul (decode, accumulate exactly in a widened accumulator, round once) and prism-hologram-ai's integer engine. The latter holds the residual stream as binary32 bit patterns touched only by integer code, rounds each stage once, half to even, and matches the float reference's greedy tokens with every logit within 2^-7.
- **Same model, not a quantised one.** The bf16 weights are decoded exactly as integers times powers of two, and nothing is requantised. The integer engine therefore computes the same model as phase 1, with its rounding fixed instead of left to the hardware. A q4 export would be a different model, with its own κ, and is not used here.
- **Engine.** Extend prism-hologram-ai's `cpu-decode` crate, which is integer from token ids to logits and already reads Qwen-shaped and Llama-shaped models, so that it reads bf16 safetensors and returns the hidden state at a chosen block and token. It must also accept a replacement state at that point. Its products and accumulators follow uor-matmul's rule that overflow is unreachable by the accumulator's width. Seal the engine's commit and κ before the run.
- **Scope.** Not the whole of phase 1, which needs about 100,000 forward passes and stays in float as the paper did. The integer engine runs a sealed sample: the keys of 200 test swaps per direction, the five conditions on those swaps, and every receipt of phase 3.
- **Gates, sealed with their own LexLean rules:**
  - **Determinism:** each sampled key has the same κ on native x86-64 and on wasm32, and on the GPU if one is available.
  - **Faithfulness:** the integer engine's swap outcome (hit or miss) equals the float pipeline's in at least 98% of sampled swaps per direction, and its greedy tokens equal the float model's on the unswapped prompts in at least 99%.
  - **Same verdicts:** the integer counts on the sample give the same direction verdicts as the float counts on the same sample.
- **Consequence for phase 3:** receipts name integer keys, and `platokey verify` recomputes them bit for bit, so every number in a receipt can be checked by recomputation rather than taken on trust.

**Phase 3. The developer tool and the final verdict.**

- Dark memories (only if phase 1 passes): recovery at least 10%, controls at most 2%.
- `platokey fit / swap / verify / table`, the acceptance demo on a clean checkout, and `verify` rejecting three planted defects: one byte changed in a map, a receipt naming the wrong model, and a verdict edited from refuted to supported.
- `PlatoResults` states the final verdict, computed by the kernel.

## 6. Out of scope unless Ilya asks

Latent communication beyond single-key swaps, knowledge porting by weight edits, models above 3B parameters, and certifying the LLM forward pass itself.

## 7. Reporting and done check

- After each phase, three to five sentences: what was sealed (κ), what ran, the counts, the kernel's verdict, what is next. Lead with the verdict, define any term in five words or fewer, and say plainly what is tested rather than proved.
- Before calling a phase done: sealed before the run, planted defects fail, the kernel passes with the count stated, everything committed, downloads deleted with free disk stated, and controls and margins reported.
