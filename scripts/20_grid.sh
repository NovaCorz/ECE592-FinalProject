#!/usr/bin/env bash
# Exhaustive measurement of the secure configuration space (+ insecure reference points) on every machine/core.
# ~290 configs x PASSES per machine/core; QUICK=1 for a ~70-config dry run. Run inside tmux/screen.
source "$(dirname "$0")/../lib/common.sh"
PASSES=${PASSES:-3}; QUICK=${QUICK:-0}
mapfile -t LINES < <(machines)
for l in "${LINES[@]}"; do
  read -r id target runs sgx _ <<<"$l"; out="$ROOT/data/$id/baseline"; mkdir -p "$out"; echo "== $id"
  push "$target" || { echo "  push failed"; continue; }
  IFS=, read -ra R <<<"$runs"
  for r in "${R[@]}"; do label=${r%%:*}; core=${r##*:}
    rexec "$target" "bash ~/spectre_work/grid.sh $label $core $PASSES $QUICK" > "$out/grid_$label.txt"
    echo "  $label: $(grep -c '^RESULT' "$out/grid_$label.txt") results, $(grep -c 'placement=MISMATCH' "$out/grid_$label.txt") placement mismatches"
  done
done
