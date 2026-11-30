#!/usr/bin/env bash
# Records hardware + kernel mitigation state, the knob space available on each machine, and the conservative baseline (with perf counters).
source "$(dirname "$0")/../lib/common.sh"
REPEATS=${REPEATS:-3}
mapfile -t LINES < <(machines)
for l in "${LINES[@]}"; do
  read -r id target runs sgx _ <<<"$l"; out="$ROOT/data/$id/baseline"; mkdir -p "$out"; echo "== $id ($target)"
  echo "$id $target $runs $sgx" > "$out/meta.txt"
  push "$target" || { echo "  push failed, skipping"; continue; }
  rexec "$target" "bash ~/spectre_work/collect_info.sh" > "$out/info.txt" 2>&1
  IFS=, read -ra R <<<"$runs"
  for r in "${R[@]}"; do label=${r%%:*}; core=${r##*:}
    sp=$(rexec "$target" "bash ~/spectre_work/space.sh $core"); echo "$sp" > "$out/space_$label.txt"; echo "  $sp"
    aes=3; [[ $sp == *aesni=0* ]] && aes=1
    : > "$out/conservative_$label.txt"
    for n in $(seq "$REPEATS"); do
      rexec "$target" "bash ~/spectre_work/measure.sh $label $core A=1,B=1,C=1,D=1,aes=$aes,sched=0 1" >> "$out/conservative_$label.txt" 2>&1
    done
    grep -h RESULT "$out/conservative_$label.txt" | sed 's/^/  /' | cut -c1-230
  done
done
