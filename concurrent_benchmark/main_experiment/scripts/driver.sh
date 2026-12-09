#!/bin/bash
# usage: driver.sh SEED [LLM]  -- runs W1 F,G,H then W2 F,G,H (resumable; stops on the first failure)
S=$1; L=${2:-claude:claude-opus-5-5}
V=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
cd "$(dirname "$0")"
for W in W1 W2; do for A in ${APPROACHES:-F G H}; do
  T=${L#*:}; T=${T#claude-}
  [ -f ../runs/$W/${A}_${T}_s$S/result.json ] && { echo "$(date +%T) skip $W $A (complete)"; continue; }
  echo "$(date +%T) start $W $A seed $S $L"
  XL_WORKLOAD=$W $V agents.py $A --seed $S --llm $L 2>&1 | tail -3
  st=${PIPESTATUS[0]}
  [ $st -ne 0 ] && { echo "$(date +%T) STOP: $W $A exit $st"; exit 1; }
done; done
echo "$(date +%T) done seed $S"
