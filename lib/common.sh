ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

# ---- one SSH login per machine, reused by every later command (OpenSSH ControlMaster) ----
CM_DIR="$HOME/.ssh/cm"                       # sockets live here (mode 700). %C = short hash, avoids path-length limits
SSH_PERSIST=${SSH_PERSIST:-4h}               # master stays open this long after its LAST use (e.g. SSH_PERSIST=8h, or 'yes' = until closed)
SSH_BASE=(-o "ControlPath=$CM_DIR/%C" -o ServerAliveInterval=30 -o ServerAliveCountMax=6 -o ConnectTimeout=20)

# prints: id target runs sgx   (comments and blank lines removed)
machines() { sed 's/#.*//' "$ROOT/machines.txt" | awk 'NF>=4'; }

# open (or confirm) the shared connection. Asks for your password / 2FA ONCE, interactively.
ssh_open() {
  local t=$1; [[ $t == local ]] && return 0
  mkdir -p "$CM_DIR"; chmod 700 "$CM_DIR"
  if ssh "${SSH_BASE[@]}" -O check "$t" 2>/dev/null; then echo "  $t: shared connection already open"; return 0; fi
  ssh "${SSH_BASE[@]}" -o ControlMaster=yes -o ControlPersist="$SSH_PERSIST" -fN "$t" && echo "  $t: opened (stays up $SSH_PERSIST after last use)"
}
ssh_close() { local t=$1; [[ $t == local ]] && return 0; ssh "${SSH_BASE[@]}" -O exit "$t" 2>&1 | sed 's/^/  /'; }

# run a command on a machine ('local' = this machine). Uses the shared connection only: BatchMode makes it fail fast
# (instead of prompting for a password) if the connection has expired -> rerun scripts/01_ssh_open.sh
rexec() {
  local t=$1; shift
  if [[ $t == local ]]; then bash -c "$*" </dev/null
  else ssh -n "${SSH_BASE[@]}" -o ControlMaster=no -o BatchMode=yes "$t" "$*"; fi
}

# copy target/ to ~/spectre_work on the machine (tar over the shared connection: no rsync/scp needed)
push() {
  local t=$1
  if [[ $t == local ]]; then mkdir -p "$HOME/spectre_work"; tar -C "$ROOT/target" --exclude=build -cf - . | tar -C "$HOME/spectre_work" -xf -
  else tar -C "$ROOT/target" --exclude=build -cf - . | ssh "${SSH_BASE[@]}" -o ControlMaster=no -o BatchMode=yes "$t" 'mkdir -p ~/spectre_work && tar -C ~/spectre_work -xf -'; fi
}

# iterate machines without letting ssh eat stdin:  while_machines callback   (callback gets: id target runs sgx)
each_machine() { local l; mapfile -t _L < <(machines); for l in "${_L[@]}"; do read -r id target runs sgx _ <<<"$l"; "$@" "$id" "$target" "$runs" "$sgx"; done; }
