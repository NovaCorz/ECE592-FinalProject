#!/usr/bin/env bash
# Kernel/hardware mitigation state after the workflows must equal the state before (we only tune user-space settings).
source "$(dirname "$0")/../lib/common.sh"
FILT='MHz|^date_utc|^## load|load average|^ *[0-9]+ +[0-9]+ +[0-9]+ +[0-9.]+$'
mapfile -t LINES < <(machines)
for l in "${LINES[@]}"; do
  read -r id target runs sgx _ <<<"$l"; out="$ROOT/data/$id/after"; mkdir -p "$out"
  rexec "$target" "bash ~/spectre_work/collect_info.sh" > "$out/info.txt" 2>&1
  if diff <(grep -vE "$FILT" "$ROOT/data/$id/baseline/info.txt") <(grep -vE "$FILT" "$out/info.txt") >"$out/info.diff"; then
    echo "$id: kernel/hardware mitigation state UNCHANGED"; else echo "$id: CHANGED (see data/$id/after/info.diff)"; fi
done
