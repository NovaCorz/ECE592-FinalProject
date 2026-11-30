#!/usr/bin/env bash
source "$(dirname "$0")/../lib/common.sh"
mapfile -t LINES < <(machines)
for l in "${LINES[@]}"; do
  read -r id target runs sgx _ <<<"$l"; printf '%-10s ' "$id"
  if ! rexec "$target" true 2>/dev/null; then echo "SSH NOT OPEN ($target): run scripts/01_ssh_open.sh"; continue; fi
  miss=$(rexec "$target" 'for c in gcc objdump shuf tar; do command -v $c >/dev/null || printf "%s " $c; done')
  bad=""; IFS=, read -ra R <<<"$runs"
  for r in "${R[@]}"; do c=${r##*:}; rexec "$target" "[ -d /sys/devices/system/cpu/cpu$c ]" || bad+="cpu$c-missing "; done
  cpu=$(rexec "$target" "lscpu | sed -n 's/^Model name: *//p'")
  aes=$(rexec "$target" "grep -qw aes /proc/cpuinfo && echo AES-NI || echo no-AES-NI")
  echo "OK  missing-tools:[${miss:-none}] ${bad}${aes}  cpu: $cpu"
done
