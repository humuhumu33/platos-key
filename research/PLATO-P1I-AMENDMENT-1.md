# Phase 1, integer only: amendment 1

Sealed (κ in `research/SEALS.md`) after the first run stopped and before any key or count was written. Nothing was observed but the error itself.

**What happened.** On one SmolLM2-360M fact, the integer engine refused a step with `NormRefused` (FL-57): a residual row fell outside the bounds of its exact RMSNorm (EN-47). The engine computes exactly or not at all, so it did not round its way past the bound. The sealed design did not say what a refusal means, and the run stopped with nothing saved.

**The rule from now on:**

1. **Keys.** A fact on which the engine refuses any step counts as not recalled and has no key. Each model's info file reports the number refused and the reasons, and the facts are listed in `<name>-refused.json`.
2. **Swaps.** A swap on which the engine refuses any step counts as a miss for its condition. The refusals are reported per condition and per direction. They are never dropped from the denominator, so a refusal can only lower a count.
3. **Unchanged.** The rules, the thresholds and the verdict function, `PlatoRules` (`blake3:2ddbf2c6…`), do not change. Refusals are reported beside each verdict.

**Also changed.** Workers print progress every 1,000 facts. A second run on the 60-fact smoke set gave the same key κ as before the change.
