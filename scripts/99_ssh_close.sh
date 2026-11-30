#!/usr/bin/env bash
# Close all shared connections when you are finished (the socket files grant access to your account until closed/expired).
source "$(dirname "$0")/../lib/common.sh"
mapfile -t LINES < <(machines)
for l in "${LINES[@]}"; do read -r id target _ <<<"$l"; echo "== $id"; ssh_close "$target"; done
