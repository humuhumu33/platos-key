#!/bin/bash
# Phase 1 runner: keys for each model, then swaps into each model. One model on disk at a time.
S="C:/Users/pavel/AppData/Local/Temp/claude/0878f1c8727b9649/109b582c-9bb5-4c66-98cf-e63fa2c6144e/scratchpad"
W="C:/Users/pavel/Desktop/HOLOGRAM/Projects/platos-key"
cd "$W" || exit 1
OUT=research/plato/keys; mkdir -p "$OUT"
declare -A REPO=([qwen]=Qwen/Qwen2.5-1.5B [smol]=HuggingFaceTB/SmolLM2-1.7B [falcon]=tiiuae/Falcon3-1B-Base)
declare -A SHA=([qwen]=a961db72e75d52b18e6b0c9d379e51a26973b233385e0e127fdda7d648aec796 [smol]=1193528982f4ac0c0b707ce36fd7dc03a0ef6f3e1a432deb886dce2e90c300c0 [falcon]=9c2c3117923ab2e22e8d07a92cd8fd069ce70a8b1c8557894194bbfd8fcee196)
fetch() {  # $1 name -> model in $S/dl-$1, SHA checked
  local n=$1 M="$S/dl-$1"
  if [ -f "$M/model.safetensors" ] && [ "$(sha256sum "$M/model.safetensors" | cut -d' ' -f1)" = "${SHA[$n]}" ]; then return 0; fi
  rm -rf "$M"; mkdir -p "$M"
  free=$(df --output=avail -k /c | tail -1); if [ "$free" -lt 5500000 ]; then echo "STOP: only $((free/1024)) MB free before $n"; exit 2; fi
  for f in $(curl -sS "https://huggingface.co/api/models/${REPO[$n]}/tree/main" | python -I -c "import json,sys; print(' '.join(f['path'] for f in json.load(sys.stdin) if f['type']=='file' and f['path'].endswith(('.json','.safetensors','.txt','.model')) and f['path']!='README.md'))"); do
    curl -sSL --fail -o "$M/$f" "https://huggingface.co/${REPO[$n]}/resolve/main/$f" || { echo "STOP: download $n $f"; exit 3; }
  done
  [ "$(sha256sum "$M/model.safetensors" | cut -d' ' -f1)" = "${SHA[$n]}" ] || { echo "STOP: SHA mismatch $n"; exit 4; }
  echo "fetched $n, $(df -h /c | tail -1)"
}
for n in qwen smol falcon; do
  [ -f "$OUT/$n-info.json" ] && continue
  fetch $n; python -I lab/platokey/phase1.py keys "$S/dl-$n" $n research/plato/facts.jsonl "$OUT" 2>&1 | grep -v -i -E 'warn|Loading weights'
  [ -f "$OUT/$n-info.json" ] || { echo "STOP: keys $n"; exit 5; }
  [ $n != qwen ] || true; rm -rf "$S/dl-$n"
done
for n in qwen smol falcon; do
  [ -f "$OUT/swap-into-$n.json" ] && continue
  donors=$(for d in qwen smol falcon; do [ $d != $n ] && echo -n "$d "; done)
  fetch $n; python -I lab/platokey/phase1.py swap "$S/dl-$n" $n research/plato/facts.jsonl "$OUT" $donors 2>&1 | grep -v -i -E 'warn|Loading weights'
  [ -f "$OUT/swap-into-$n.json" ] || { echo "STOP: swap $n"; exit 6; }
  rm -rf "$S/dl-$n"
done
echo "PHASE 1 RUN COMPLETE $(date -u +%FT%TZ)"; df -h /c | tail -1
