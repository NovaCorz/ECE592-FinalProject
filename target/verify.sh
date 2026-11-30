#!/usr/bin/env bash
# usage: verify.sh BINARY POLICY  -> prints PASS or FAIL(A,C)   (Spectre layer, static check)
BIN=$1; POL=$2; bad=()
DIS=$(objdump -d --no-show-raw-insn "$BIN")
while read -r layer site req _; do
  [[ "${layer:-}" == spectre && "$req" == required ]] || continue
  body=$(awk -v f="<site_${site}>:" 'index($0,f){p=1;next} p&&/^$/{exit} p' <<<"$DIS")
  grep -qE '\blfence\b|\bsbb\b' <<<"$body" || bad+=("$site")
done < "$POL"
if ((${#bad[@]})); then b="${bad[*]}"; echo "FAIL(${b// /,})"; else echo PASS; fi
