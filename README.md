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

## Layout

- `research/`: designs, the fact set and (ignored by git) model keys and maps.
- `lab/platokey/`: pipeline code. `run-phase1.sh` runs all three models, one on disk at a time.
- `atlas-lens/`: the LexLean app. Run `npx -y prism-code@0.11.8 check` in it.
