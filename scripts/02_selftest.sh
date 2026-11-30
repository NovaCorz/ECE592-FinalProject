#!/usr/bin/env bash
# Harness self-tests on every machine/core BEFORE any data is collected. Any line containing PROBLEM must be fixed first.
source "$(dirname "$0")/../lib/common.sh"
mapfile -t LINES < <(machines)
for l in "${LINES[@]}"; do
  read -r id target runs sgx _ <<<"$l"; out="$ROOT/data/$id/baseline"; mkdir -p "$out"; echo "== $id"
  push "$target" || { echo "  PROBLEM: push failed"; continue; }
  IFS=, read -ra R <<<"$runs"
  for r in "${R[@]}"; do label=${r%%:*}; core=${r##*:}; f="$out/selftest_$label.txt"
    rexec "$target" "bash ~/spectre_work/selftest.sh $label $core" > "$f" 2>&1
    grep -q 'kat=FAIL' "$f" && echo "  PROBLEM($label): AES known-answer test failed"
    grep -qE 'mitigation=0 sec_spectre=PASS|mitigation=1 sec_spectre=FAIL|mitigation=2 sec_spectre=FAIL' "$f" && echo "  PROBLEM($label): Spectre checker gave a wrong verdict"
    awk '/REPEATABILITY/{split($4,a,"="); if (a[2]+0>3) print "  WARNING('"$label"'): baseline repeatability cv_pct="a[2]" (>3): machine busy or noisy"}' "$f"
    echo "  $label: $(grep SPACE "$f")"; grep REPEATABILITY "$f" | sed 's/^/  /'
  done
done
