#!/bin/bash
# amendment 2 ablation: G-blind, Opus, seeds 1-3, W1 and W2 (skips complete runs)
V=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python; cd "$(dirname "$0")"
for S in 1 2 3; do for W in W1 W2; do
  [ -f ../runs/$W/G_opus-5-5-blind_s$S/result.json ] && continue
  echo "$(date +%T) start $W G-blind seed $S"
  XL_WORKLOAD=$W $V agents.py G --blind --seed $S 2>&1 | tail -2; [ ${PIPESTATUS[0]} -ne 0 ] && { echo STOP; exit 1; }
done; done; echo "$(date +%T) done"
