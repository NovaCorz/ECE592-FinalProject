#!/bin/bash
# Stage 2 expansion (all cells): Sonnet and Haiku seeds 2-3, after the amendment-2 ablation has finished
cd "$(dirname "$0")/.."
until [ -f logs/driver_blind.log ] && grep -qE "done|STOP" logs/driver_blind.log; do sleep 30; done
for s in 2 3; do for m in sonnet haiku; do
  scripts/driver.sh $s claude:claude-$m-5-5 > logs/driver_stage2_${m}_s$s.log 2>&1 || exit 1
done; done
