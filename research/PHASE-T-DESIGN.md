# Phase T: the practical claims of Trask's post, tested

Sealed (κ in `research/SEALS.md`) before any concept is computed.

**Source:** Andrew Trask, x.com/iamtrask/status/2126324682563416514 (27 Nov 2026), on Plato's Key. He reads it as a sign that models gather the same concepts. If so, knowledge can be reused instead of retrained, kept in a public commons ("a Wikipedia for neurons"), deduplicated, and attributed.

**Not tested:** "peak concept" and the cost, capability and safety forecasts. They are predictions, not claims that can fail here.

**Tested:** three practical claims, at MNIST scale, where every step is integer and the classifier can be certified. Models A (UOR MNIST, the zoo model) and B (sealed in phase 0) are reused, so nothing is trained, and nothing uses floating point from the models' integer codes to the verdicts. The map from B's space to A's is phase 0i's integer-fitted rotation (`research/phase0i/map-rotation.bin`). Its controls are phase 0i's random and shuffled maps.

## Concepts

- **Concept key.** A model's concept for digit c is the integer mean of its 256 L2 codes over its own training images labelled c, rounded half to even: 10 vectors per model.
- **Addresses.** Each table of 10 concepts is stored as int16 and named by its BLAKE3 address.
- **Into the shared space.** C is A's space. B's concepts are moved into C by the integer map (`apply_map`, as phase 0i applies it, clamped to 0..255).

## T1. A concept commons used without retraining

Each model classifies its own test images by the nearest concept in C: integer squared distance, ties to the lower digit.

- **Commons A:** A's test images, against B's concepts mapped into C. A borrows B's concepts.
- **Commons B:** B's test images mapped into C, against A's concepts. B borrows A's concepts.
- **Self reference:** each model against its own concepts, the same method with nothing borrowed.
- **Controls:** commons A and commons B again, with phase 0i's random-rotation and shuffled-fit maps in place of the fitted map.

**Passes when, in both directions:**

- commons accuracy is at least 90% of that model's self-reference accuracy;
- each control scores at most 2,000 of 10,000 (chance is 1,000).

## T2. Deduplication

For each digit, B's mapped concept is nearer to A's concept for the same digit than to any other of A's concepts.

**Passes when** that holds for 10 of 10 digits.

**Reported, not judged:**

- each pair's distance as a share of the nearest wrong pair;
- the share of 8-value blocks whose coordinates, divided by 16 and rounded half to even, are equal across the two models. That share is a cell address agreement, and at MNIST scale a similar test was refuted.

## T3. Attribution

Every commons-A classification gets a receipt. The receipt names by BLAKE3:

- A's artifact set;
- the map;
- B's concept table;
- the test image;

and states the predicted digit. A verifier recomputes each receipt from the named bytes alone.

**Passes when:**

- 10,000 of 10,000 receipts verify;
- a planted change of one byte in the map is detected on every receipt.

## Verdict (`TraskRules`)

**Supported** when T1 passes in both directions, T2 passes and T3 passes. Otherwise **refuted**, naming the part that failed.

## Certification

Once the verdict is in, the nearest-concept classifier joins the certified MNIST stitch project as a production root. The phase 0 standard applies: the certified package must equal the integer reference on every image. Until then the counts are computed by the integer reference (`lab/phaset/commons.py`).
