#!/usr/bin/env bash
# All workflows: Qwen and Gemma (joint + isolated), conventional greedy/random/isolated; 3 trials; same measurement budget.
cd "$(dirname "$0")/.."; source .venv/bin/activate 2>/dev/null
BUDGET=${BUDGET:-15}; TRIALS=${TRIALS:-3}
: "${QWEN_MODEL:=qwen3:14b}" "${GEMMA_MODEL:=gemma3:12b}"; export QWEN_MODEL GEMMA_MODEL
bash scripts/01_ssh_open.sh >/dev/null || true            # confirm connections are still open
for t in $(seq "$TRIALS"); do
  for model in qwen gemma; do                              # one model at a time so only one is loaded in memory
    for mode in joint isolated; do python agent/agent.py --model $model --mode $mode --trial $t --budget "$BUDGET"; done
    ollama stop "$([ $model = qwen ] && echo "$QWEN_MODEL" || echo "$GEMMA_MODEL")" >/dev/null 2>&1
  done
  for m in greedy random isolated; do python agent/conventional.py --method $m --trial $t --budget "$BUDGET"; done
done
