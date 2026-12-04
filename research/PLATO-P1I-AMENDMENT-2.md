# Phase 1, integer only: amendment 2

Sealed (κ in `research/SEALS.md`) before Qwen's keys are extracted again. No count of the run has been read.

**What happened.** Qwen2.5-1.5B's key extraction, with one engine process, stopped at about 3,000 of 21,232 facts. The engine printed `memory allocation of 1215488 bytes failed` when the machine ran out of memory: WSL held about 12 GB of the 27.6 GB. The run kept nothing.

**The change** (process only):

- Key extraction writes its results to on-disk arrays as each batch of 200 facts finishes.
- A rerun does only the facts not yet done.
- `lab/platokey/run-phase1i-resume.sh` reruns the extraction after a crash, until every fact is done.

**Unchanged:** what each fact computes (the engine, the prompt, the probe blocks, the recall rule, refusals as amendment 1 counts them), the swaps, the rules and the verdict.

**Checked.** On 30 facts of Qwen3-0.6B, the resumable run's keys are bit-identical to the earlier run's keys for the same facts.
