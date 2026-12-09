#!/bin/bash
# Stage-2 pilot driver (PILOT_PROTOCOL.md): P2 -> P4 -> P5 -> P3/criteria -> P6 required runs. Stops on first error.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
log=logs/run_pilot.log
step() { echo "== $(date +%FT%T) $*" | tee -a $log; }
step P2; $PY scripts/pilot.py p2 2>&1 | tee -a $log;
step P4; $PY scripts/pilot.py p4 2>&1 | tee -a $log
[ -s results/p5_groundtruth.jsonl ] && step "P5 already done" || { step P5; $PY scripts/pilot.py p5 2>&1 | tee -a $log; }
step P3; $PY scripts/pilot_analysis.py 2>&1 | tee -a $log
for r in "F 1" "G 1" "F 2"; do
  set -- $r
  [ -f runs/pilot/$1_opus-5-5_low_s$2/result.json ] && continue
  step "P6 $1 seed $2"; $PY scripts/xagents.py $1 --seed $2 2>&1 | tee -a $log
done
step "P3/criteria after P6"; $PY scripts/pilot_analysis.py 2>&1 | tee -a $log
step done
