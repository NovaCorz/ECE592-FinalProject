#!/usr/bin/env bash
# Opens one shared SSH connection per machine. Run this FIRST in every session (safe to repeat: it skips open ones).
# You type each password / 2FA code once; every later script reuses the connection.   SSH_PERSIST=8h to keep it longer.
source "$(dirname "$0")/../lib/common.sh"
mapfile -t LINES < <(machines)
for l in "${LINES[@]}"; do
  read -r id target _ <<<"$l"; echo "== $id ($target)"
  ssh_open "$target" || echo "  FAILED to open $target"
done
echo; echo "Status:"; for l in "${LINES[@]}"; do read -r id target _ <<<"$l"; [[ $target == local ]] && continue
  if ssh "${SSH_BASE[@]}" -O check "$target" 2>/dev/null; then echo "  $id: OPEN"; else echo "  $id: CLOSED"; fi; done
