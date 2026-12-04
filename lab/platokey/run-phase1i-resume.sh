#!/bin/bash
# Amendment 2: extract one model's keys, rerunning after a crash until every fact is done (at most 40 tries).
# usage: run-phase1i-resume.sh <name> <model-dir-name> <workers>
W="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$W" || exit 1
for try in $(seq 1 40); do
  python -I lab/platokey/phase1i.py keys .scratch/phai/target/release/plato-probe.exe ".scratch/models/$2" "$1" research/plato/facts.jsonl research/plato/keys-int "$3" && exit 0
  echo "try $try stopped; resuming in 60 s"; sleep 60
done
exit 1
