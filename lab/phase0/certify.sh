#!/bin/bash
# Phase 0: certify the stitched root, run the certified package on 10,000 test images for each map, replay offline.
W="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$W/phase0-stitch" || exit 1
LX="$W/.scratch/bin/lexlean.exe"; S="$W/.scratch"
t0=$(date +%s); "$LX" verify --all 2>&1 | tail -1 | cut -c1-200; echo "verify $(( $(date +%s)-t0 )) s"
t0=$(date +%s); "$LX" production build --request production/request.json 2>&1 | tail -1 | cut -c1-250; echo "production build $(( $(date +%s)-t0 )) s"
B=$(ls -d "$W/phase0-stitch/.lexlean/production/"*/ | head -1); echo "bundle $B"
t0=$(date +%s); "$LX" production verify-artifact "$B" 2>&1 | tail -1 | cut -c1-250; echo "verify-artifact exit=$? $(( $(date +%s)-t0 )) s"
mkdir -p "$S/cert-harness/src"; cp "$S/harness/src/main.rs" "$S/cert-harness/src/main.rs"
sed -e "s#path = \"../stitch-proj/packages/rust-std/mnist_stitch\"#path = \"${B}packages/rust-std/mnist_stitch\"#" -e 's#name = "stitch_harness"#name = "cert_harness"#' "$S/harness/Cargo.toml" > "$S/cert-harness/Cargo.toml"
CARGO_TARGET_DIR="$S/cert-harness-target" cargo +1.97.1-x86_64-pc-windows-gnu build --release --quiet -j 4 --manifest-path "$S/cert-harness/Cargo.toml" 2>&1 | tail -3
for m in rotation random_rotation shuffled_fit; do
  "$S/cert-harness-target/release/cert_harness.exe" "$W/research/phase0/maps/map-$m.bin" "$S/t10k-images.raw" "$W/research/phase0/certified-$m.bin" 2>&1 | tail -1
  "$S/cert-harness-target/release/cert_harness.exe" "$W/research/phase0i/map-$m.bin" "$S/t10k-images.raw" "$W/research/phase0i/certified-$m.bin" 2>&1 | tail -1
done
echo DONE
