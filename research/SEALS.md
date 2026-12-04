# Seals

Each seal lists files by BLAKE3 before the run it governs. The commit that adds a seal is its timestamp.

## Phase 1 (sealed 2026-12-03 15:07 UTC; restored byte for byte, see README)

- `research/PLATO-P1-DESIGN.md` blake3:920ac8bbd35c3f2df6911a8d749bb65bc51f0ff4f1f79459a3b661a6cf82c690
- `atlas-lens/app/src/PlatoRules.lex.tex` blake3:2ddbf2c62588f037d06d669b2768d95864ac7e030cd432a7fc825726db62fd6b
- `lab/platokey/phase1.py` blake3:51d1dbec3395bbaf0d7cbebfa2ca77495c08eca6c654da6a88e5d8342f759938
- `research/plato/facts.jsonl` blake3:ec2e445a60f18bc3ba95ad4464ef2dc70c84c69d4fb072a2cad152268856c024

## Phase 0 (sealed 2026-12-03 16:12 UTC, before any map is fitted; kernel 8 of 8, planted 90% bar rejected)

- `research/PHASE0-DESIGN.md` blake3:be4e093052c706d10f3a1ad0b8b5db7a68a9d72d07e3850b217bec27529e3643
- `atlas-lens/app/src/Phase0Rules.lex.tex` blake3:a40ec6239c51bee21f8119569da5f3d64907611ff63107bf642e3f604322ed59
- `lab/phase0/intref.py` blake3:f3916e7712763a59496bf78b64e264720f1e138957e311319c52bd1198828f89
- `lab/phase0/train_b.py` blake3:10570b45a14acc589e34d1feb978e5e7edccab7ffc0dbc463467dccc18d7da0c
- `research/phase0/model-b/artifacts/conv1-weights.bin` blake3:82e733df7c23d790c4d5fd1396ab5d83e4297792e56a8da91a2421a27ada8b7f
- `research/phase0/model-b/artifacts/conv1-bias.bin` blake3:e96d8c64f663f76c45979e198792cfbb8db8d8f2cb399ed79fbe0a42468f1091
- `research/phase0/model-b/artifacts/conv1-multipliers.bin` blake3:c927641038fb24eabe5dac3331f63ad0b4d085bd4812d687b0e25139500fa51f
- `research/phase0/model-b/artifacts/conv2-weights.bin` blake3:f3aefd0b3d9e71e5856b705888cbdec242a078036cc26b6be6d4ccf83346b32d
- `research/phase0/model-b/artifacts/conv2-bias.bin` blake3:dd75a2349108658ee70e2543f03c86fbaad8fdad9e146533d6ab93d280c3adc3
- `research/phase0/model-b/artifacts/conv2-multipliers.bin` blake3:58e77ee10c904deb0e92632dea9b2502318c0ed28203888d2ded1a17a02fd9b9

## Phase 1, integer only (sealed 2026-12-03 16:48 UTC, before any key of the three models is extracted; supersedes the float phase 1, which produced no result)

- `research/PLATO-P1I-DESIGN.md` blake3:e8202dfb224dd45623c5e39bc053e560d784df57651f1bf69c2604d98cc1ee7f
- `atlas-lens/app/src/PlatoRules.lex.tex` blake3:2ddbf2c62588f037d06d669b2768d95864ac7e030cd432a7fc825726db62fd6b
- `lab/platokey/phase1i.py` blake3:c5db2293308198558e9bf8804513c2496f2480ac8c4ee277bbfe86ef45122e7c
- `lab/platokey/engine.py` blake3:2047a00036030328cf1ea82aa6250b8f553b3d67df0c368ae7dfbd6ee280cec1
- `lab/engine/plato-probe-main.rs` blake3:7cbd4f04d77cfb1bd309409d91dada0eadfb285fd89081c29458330b6ee477e1
- `lab/engine/cpu-decode-patch-hook.diff` blake3:2ea6b8cc25eb71cd7ed9a922db66557b26dc555b20a449395a2bdb1861db0f9c
- `research/plato/facts.jsonl` blake3:ec2e445a60f18bc3ba95ad4464ef2dc70c84c69d4fb072a2cad152268856c024
- engine: Hologram-Technologies/prism-hologram-ai `39160fa` plus the diff above
- models: Qwen2.5-1.5B `2fe0a266…`, Llama-3.2-1B `b04d6137…`, SmolLM2-360M `ed196149…` (SHA-256 of model_q4f16.onnx)

## Phase 0i (sealed 2026-12-03 16:55 UTC, before the integer maps are fitted)

- `research/PHASE0I-DESIGN.md` blake3:19967ff73c6ff874861bc85c81433e726f39f4ffd9c40ed5d69d22a7ccabd6bf
- `lab/phase0/fit_map_int.py` blake3:2c15e3929d5f8c423e33792923504a1438ed7270f4d3d54d47f21a2e8f12151b
- `lab/engine/plato-probe-main.rs` blake3:7cbd4f04d77cfb1bd309409d91dada0eadfb285fd89081c29458330b6ee477e1
- `atlas-lens/app/src/Phase0Rules.lex.tex` blake3:a40ec6239c51bee21f8119569da5f3d64907611ff63107bf642e3f604322ed59

## Phase 1, integer only, amendment 1 (sealed 2026-12-03 17:46 UTC, before any key or count was written)

- `research/PLATO-P1I-AMENDMENT-1.md` blake3:3beca1d4fa3d6d27f2bd0c5181eed6f887d6356f3b2a81faca86263d2de87e7a
- `lab/platokey/phase1i.py` blake3:04820466c18d60350cf15576e5546e1bb9bb56197ab4bd24d8960ec720cd18d3

## Phase T (sealed 2026-12-04 11:49 UTC, before any concept is computed; kernel 13 of 13, planted 80% bar rejected)

- `research/PHASE-T-DESIGN.md` blake3:e711723967a14500d594e210ec988a707d75ed5e7f296c489a2a96e3500df6f0
- `atlas-lens/app/src/TraskRules.lex.tex` blake3:728e4bc3b4ad8ef8a66967ceee95576db724631dd31acafd8d0f8be9e39d1fec
- `lab/phaset/commons.py` blake3:c4f3343cc746fccb9fed1e1bc8447ad847b6f6d1467016b2a441e879867b96ef
- `research/phase0i/map-rotation.bin` blake3:c96680ce62e3456de1309e3d9a02503f9f7032f599d0e83669e0d0feaf314177
- `research/phase0i/map-random_rotation.bin` blake3:7e1365a0240495bd280475135f7b3a58c24d2cfbe596ecfe27bd7946cf44776f
- `research/phase0i/map-shuffled_fit.bin` blake3:d570412da225b7bf89d3414e95766035235c953cf13ae3c7b8a590d75eea95b2

## Phase 1, integer only, amendment 2 (sealed 2026-12-04 18:58 UTC, before Qwen's keys are extracted again; no count read)

- `research/PLATO-P1I-AMENDMENT-2.md` blake3:c0e1a43563ec0c586628c69a941e6e0cfd3aa19cea3592d4f8768cd49e32fea0
- `lab/platokey/phase1i.py` blake3:0c9c47ec1cc89f9f3949c2fb0d835c33b3b839514038fce97965752978fcf42c
- `lab/platokey/run-phase1i-resume.sh` blake3:a9854bc99501225ed6f29c9650bbfaf75e24c3b37c5d1c7675a8bac0c0d5cb8a
