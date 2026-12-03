#!/bin/bash
# Phase 1, integer only: keys for each model, then swaps into each. Stops below 5 GB free.
W="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$W" || exit 1
EXE=.scratch/phai/target/release/plato-probe.exe; M=.scratch/models; OUT=research/plato/keys-int; F=research/plato/facts.jsonl
guard() { f=$(df --output=avail -k /c | tail -1); [ "$f" -ge 5000000 ] || { echo "STOP: $((f/1024)) MB free"; exit 2; }; }
declare -A DIR=([smol]=smollm2-360m [llama]=llama3.2-1b [qwen]=qwen2.5-1.5b) WK=([smol]=6 [llama]=3 [qwen]=3)
for n in smol llama qwen; do
  [ -f "$OUT/$n-info.json" ] && continue; guard
  python -I lab/platokey/phase1i.py keys $EXE $M/${DIR[$n]} $n $F $OUT ${WK[$n]} || { echo "STOP: keys $n"; exit 3; }
done
for n in smol llama qwen; do
  [ -f "$OUT/swap-into-$n.json" ] && continue; guard
  donors=$(for d in smol llama qwen; do [ $d != $n ] && echo -n "$d "; done)
  python -I lab/platokey/phase1i.py swap $EXE $M/${DIR[$n]} $n $F $OUT ${WK[$n]} $donors || { echo "STOP: swap $n"; exit 4; }
done
echo "PHASE 1 (INTEGER) COMPLETE $(date -u +%FT%TZ)"
