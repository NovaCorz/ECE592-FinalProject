#!/bin/bash
# Hardware chain (PROTOCOL.md): calibration -> Exp A sizes -> Exp A -> Exp B. Each block waits on the host gate.
set -e
cd "$(dirname "$0")"
V=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
echo "== $(date +%T) calibration"; $V -u fc.py calib
[ -f ../results/levels.json ] || $V -u fc.py levels
echo "== $(date +%T) XA"; $V -u fc.py run XA
echo "== $(date +%T) XB"; $V -u fc.py run XB
echo "== $(date +%T) done"
