#!/bin/bash
# After Experiment D: analyze, select the method-chosen configurations, re-measure them (6 reps, interleaved).
set -euo pipefail
cd "$(dirname "$0")/.."
V=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
while pgrep -f run_after_A.sh >/dev/null; do sleep 30; done
grep -q "== .* done" logs/after_A.log || { echo "D did not finish cleanly"; exit 1; }
cd scripts; $V analyze_A.py > /dev/null; $V analyze_D.py > /dev/null; $V confirm.py make; cd ..
echo "== $(date +%T) confirmation block"
$V -u scripts/camp.py run confirm --host ookay --reps 6 --seed 7
echo "== $(date +%T) done"
