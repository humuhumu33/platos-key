# Handoff: Plato's Key, certified with LexLean, addressed with UOR (resume here)

Paste this whole file into a new Claude Code session opened at `C:\Users\pavel\Desktop\HOLOGRAM\Projects\platos-key`. It is self-contained. Written 2026-12-04, about 14:30 UTC.

## 1. Who and what

**User:** Ilya (GitHub `humuhumu33`).

**Style.** Brief, direct, plain prose, lead with the answer, no jargon. Push back when a claim can't hold. Bars are always sealed before results.

**Goal.** Validate and deliver **Plato's Key** (Hazy Research, 25 Nov 2026: one rotation and one scale let one LLM use another's hidden-state "keys"; https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key). Anchor it in the **LexLean kernel**: every rule and verdict is a Lean-checked theorem. Address everything with **UOR**: every artifact is named by BLAKE3 (κ). Use the verified **Atlas** (UOR-Foundation/atlas-core): as a coordinate convention, and in one test against its proved decoy. Deliver it through the **hub** (Hologram-Technologies/hub, live at hub.uor.foundation) as "a Wikipedia of neurons": shared concept knowledge plus fast, verifiable, local inference.

**Standing rules from Ilya:**

1. **Integer-only.** No floating point anywhere: no LLM tensors, ops, map fitting or evaluation in float. Follow prism-hologram-ai's integer engine. Saved in memory as `integer-only-llm-ops`.
2. **Seal first.** Seal every design and rule (BLAKE3 recorded in `research/SEALS.md`, committed) before any result. Plant a defect to show each rule can fail. Never move a bar after seeing data; a near miss is a refutation.
3. **Disk and RAM are tight.** C: has about 23 GB free; WSL often holds about 12 GB of RAM. Check before heavy runs.
4. **Don't publish without asking.** Ask before publishing or merging. Ilya merges hub PRs himself.

**Honest framing already agreed:**

- A BLAKE3 hash *names* things and does not place them in space. Hashed lattice cells only work if different models land in the same cell, and that was refuted at MNIST scale (Phase T: 73 of 320 blocks).
- "Every LLM is a projection of C" is a per-model, kernel-judged claim.
- The LLM forward pass is tested on the integer engine, not proved.

## 2. Repositories and paths

- **Main repo:** `C:\Users\pavel\Desktop\HOLOGRAM\Projects\platos-key` = **github.com/humuhumu33/platos-key** (public). Start with:
  - `README.md` (results);
  - `research/PLATOS-KEY-PROMPT.md` (the plan);
  - `research/CLAIMS.md` (each thread claim mapped to a phase);
  - `research/ATLAS-AND-LEXLEAN.md`;
  - `research/SEALS.md` (all seals).

  `.gitattributes` has `* -text`, so bytes stay exact for BLAKE3.
- **LexLean app** with every rule and verdict: `atlas-lens/`. Check it with `cd atlas-lens && npx -y prism-code@0.11.8 check --json` (16 of 16 theorems as of now).
- **Certified MNIST project:** `phase0-stitch/` (LexLean project).
  - Roots: `Mnist.Stitch.classify` and `Mnist.Commons.classify`.
  - Generators: `lab/phase0/make_stitch.py`, then `lab/phaset/make_commons.py`. Running `make_stitch.py` wipes the project, so restore `production/request.json` afterwards.
  - Request pins are repinned by running `production project` in a loop that reads `pins the X <old>; the project's is <new>` from its errors.
- **lexlean binary:** `.scratch/bin/lexlean.exe`, built from lexlean PR #674 head 51a37b70 plus local fix acab3b3c. The fix makes `verify` find `lean.exe` on Windows, and is not in any lexlean PR.
- **Integer engine:** `.scratch/phai/`, a clone of Hologram-Technologies/prism-hologram-ai at 39160fa. That repo was **archived** on 2026-12-03.
  - Binary: `.scratch/phai/target/release/plato-probe.exe` (server, fitter, random control).
  - Sources are copied to `lab/engine/plato-probe-main.rs` (no f32/f64) and `lab/engine/cpu-decode-patch-hook.diff`.
  - An upstream-quality patch (EN-128/FL-128 swap hook) is at `lab/engine/upstream/0001-EN-128-*.patch`.
- **Models** (q4f16 ONNX, SHA-256-checked) in `.scratch/models/`: `qwen3-0.6b`, `qwen2.5-1.5b`, `llama3.2-1b`, `smollm2-360m`.
- **Data:**
  - `research/plato/facts.jsonl`: 21,232 CounterFact facts (9,645 in 15 "eval" relations), κ `ec2e445a…`.
  - CounterFact JSON at `C:\Users\pavel\AppData\Local\Temp\claude\f0e978dcdb567bf3\7ed04e01-002f-4f77-83d7-2aeed28c0b85\scratchpad\dl-counterfact\`.
  - MNIST: same scratchpad, `src/mnist-4322` (migrated UOR MNIST, branch migrate/lexlean-0.4.4 at 6346b9c) and `mnist-train/`.
- **Hub clone:** `.scratch/hub` (Hologram-Technologies/hub; branches `feat/hk-70-unified-space` and `fix/publish-target`).
- **Toolchain.** The Windows SDK was deleted, so MSVC can't link new builds. Build with **`cargo +1.97.1-x86_64-pc-windows-gnu`**. Use `tar --force-local` with `C:` paths.

## 3. Results so far (all integer-only unless stated; verdicts computed by Lean's kernel)

| Phase | What | Result |
| --- | --- | --- |
| 0 | MNIST: B's front stitched into A's back by one rotation and scale, as a certified LexLean package | **Supported.** 9,578 of 10,000 against A's own 9,892; controls 333 and 958; the certified package equals the integer reference on 10,000 of 10,000; Lean verified 8 modules; bundle `785a0407…` replays offline |
| 0i | Same, with an integer-only map fit (Newton–Schulz polar factor) | **Supported.** 9,575; controls 1,279 and 1,577 |
| T | Trask's practical claims (x.com/iamtrask/status/2126324682563416514): concept commons, deduplication, attribution | **Supported.** A using B's concepts 9,392 (self 9,565); B using A's 9,153 (self 8,925); deduplication 10 of 10; 10,000 of 10,000 receipts verify and a planted change is caught; cell agreement 73 of 320 (reported only). The compiled Commons package equals the reference on 60,000 of 60,000 |
| 2 operator | LexLean `applyMap` for LLM keys, binary32 bits to binary32 bits (`phase2-operator/`, `lab/phase2/make_operator.py`) | Bit-identical to an independent Rust twin in 336 of 336 cases; not yet certified or sealed |
| 1 (integer) | Plato's Key on SmolLM2-360M, Llama-3.2-1B and Qwen2.5-1.5B (q4f16 on the integer engine) | **Running.** See section 4 |

**Lost on 2026-12-03:** the old workspace was deleted. Its MNIST hub and E8/Atlas results, and its same-base and lossy delta results, survive only as numbers:

- MNIST hub of four models: chains kept at least 95% of direct maps in 12 of 12 pairs.
- Atlas orientation: refuted (0 of 12).
- Qwen2.5-0.5B lossless delta: 79% of the model's size.
- 1-bit delta: 8.6% of the size, 89.5% agreement against a 90% bar (refuted).

## 4. Phase 1 (integer) state

**Sealed:**

- design: `research/PLATO-P1I-DESIGN.md`;
- amendment 1: `research/PLATO-P1I-AMENDMENT-1.md` (an engine refusal counts as not recalled, or as a miss);
- rules: `atlas-lens/app/src/PlatoRules.lex.tex`.

**The bar.** A direction passes when:

- self-swap is at least 30%;
- the rotation keeps at least 60% of self-swap;
- every control is at most 3%.

The verdict is supported with 4 of 6 directions passing, and not interpreted if 3 or more directions fail self-swap.

**Keys in `research/plato/keys-int/`** (gitignored):

- SmolLM2: 2,201 of 21,232 recalled, 1 refused.
- Llama: 3,443 of 21,232 recalled, 0 refused.
- **Qwen:** the first run died at about 3,000 facts when the engine ran out of memory (`memory allocation … failed`; WSL holds about 12 GB of RAM). **Amendment 2** (`research/PLATO-P1I-AMENDMENT-2.md`) makes key extraction resumable: results are saved after every 200 facts, and a loop reruns after a crash. Restarted 2026-12-04 at about 19:00 UTC with 1 worker. Command: `bash lab/platokey/run-phase1i-resume.sh qwen qwen2.5-1.5b 1`.
  - Progress lines read `qwen: N of 21232 done`. Partial files are `research/plato/keys-int/qwen-*.partial.npy`.
  - If it isn't running, rerun the same command: it resumes from the partial files. Use 3 workers if about 4 GB of RAM is free.
  - Freeing WSL memory (`wsl --shutdown`, if no other session needs it) makes it faster and safer.

**After Qwen:**

1. Run `bash lab/platokey/run-phase1i.sh`. It skips finished keys and runs the six swap directions.
2. Run `python -I lab/platokey/verdict1.py research/plato/keys-int atlas-lens/app/src/PlatoResults.lex.tex`.
3. Kernel-check in `atlas-lens`.
4. Update the README, commit and push.

## 5. Hub (Hologram-Technologies/hub, live at hub.uor.foundation)

- **Unarchived** by me on 2026-12-04 at Ilya's request. Its scheduled workflows run again: Pages every 6 hours, holders weekly.
- **PR #96** (`feat/hk-70-unified-space`): **open, all checks green; Ilya will merge.** It adds capability HK-70:
  - `manifests/plato.txt` and `manifests/plato/*.json` (records `uor/plato-record/1` for MNIST A `d69934b6…` and B `bb146f25…`, built by `lab/hub/records.py` in platos-key);
  - `tools/plato.mjs`: fetches every named file from its holders, checks BLAKE3, recomputes the mapping in BigInt, and requires every concept to land on its own;
  - `tests/plato/check.mjs`: 6 cases, including 4 planted refusals;
  - `tools/index.mjs` names the records in the signed `root.json`;
  - `pages.yml` runs check, then verify, then index, then sign;
  - `index_hk_70` conformance test, and a `TEMPLATE-VERIFICATION.md` section.
- **PR #97** (`fix/publish-target`): open, checks green. The scheduled deploy failed because `gethologram.ai` now resolves to GitHub Pages (185.199.108–110.153), while the publish endpoint lives only behind `hub.uor.foundation` (217.216.66.62, GET 200, unauthenticated POST 403). The PR points `pages.yml` and `apex.rs` at `https://hub.uor.foundation/_hologram/publish`. The alternative is that Ilya fixes the DNS. **Until one of the two lands, nothing on the hub deploys, #96's records included.**
- **After merge:** check the live `root.json` lists the plato records (hashes above) and that the Sigstore signature verifies.
- **Next hub work:** a "Unified space" view with a browser Verify button. The site's routes and labels come from `app/src/Site.lex.tex`, generated by `app/tools/gen_site.py` from `site_spec.py`, with Lean proofs. MNIST models aren't in the HF catalogue, so the view should first attach to the Phase 1 LLMs, which are onnx-community exports. `manifests/onnx.txt` lists only the Instruct variants; add the base exports.

## 6. Open threads and next steps (in order)

1. **Watch Qwen's keys**, then run the swaps and have the kernel compute Phase 1's verdict (section 4).
2. **Hub:** Ilya merges #96 and #97 (or fixes DNS), then confirm the records are live.
3. **Certify the Commons root.** In `phase0-stitch`, run `../.scratch/bin/lexlean.exe verify --all`, then `production build --request production/request.json`, then `production verify-artifact <bundle>`. Run the certified package on the 6 configurations, as in `lab/phase0/certify.sh`, with `research/phaset/certify/ref-*.npy` as the reference. It needs about 2 GB of free RAM; wait until Qwen is done. Expect axiom-list fixes: Lean reports `observed [propext]`, so declare exactly what it reports.
4. **Phase 2,** only after Phase 1's verdict. A hub space C with one map per model, at most 256 dimensions, with the Atlas gauge from atlas-core's pinned modules (commit 2fb8764b). Seal the `applyMap` operator and certify it with `production build`. Phase 2b covers exact integer keys and receipts. Add the hub records for the LLMs.
5. **Phase 3:** the `platokey fit / swap / verify / table` CLI, the acceptance demo, and dark memories.
6. **Upstream engine patch:** prism-hologram-ai is archived; ask Ilya where `lab/engine/upstream/*.patch` should go.

## 7. Other sessions and pitfalls

- **The LexLean session** (`local_c7fec4d5…`) coordinates lexlean work. PR #674's test is done and reported: the projection equals the build. The MNIST package for the Hologram session is in its notes folder. Don't run anything that polls WSL.
- **Pitfalls:**
  - Git Bash's `link` shadows the linker; use the GNU toolchain.
  - In Lean 1.2, `+` and `=?` are Nat-only. Use `addI` and `eqI`, and there is no Nat-to-Int conversion.
  - Lambda captures and `linear_arithmetic` definition lists must be sorted.
  - Program nesting is limited to depth 512.
  - MNIST's `Core.argmax` starts from −1, so use `argminFirst` for distances.
  - Run Python on downloaded data with `-I`.
  - The bash cwd resets; use absolute paths.
