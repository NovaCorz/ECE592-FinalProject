#!/bin/bash
# Relaunch the hardware chain when it stops on the host-gate timeout (Ookay occupied by another user); max 4 relaunches.
cd "$(dirname "$0")/.."
for i in 1 2 3 4; do
  while kill -0 "$(cat logs/hw.pid)" 2>/dev/null; do sleep 60; done
  grep -q "^== .* done" logs/hw.log && exit 0
  grep -q "host gate: foreign load" logs/hw.log || { echo "$(date +%T) chain stopped for another reason; not relaunching" >> logs/hw_retry.log; exit 1; }
  cp logs/hw.log logs/hw.$(date +%H%M).log
  nohup scripts/run_hw.sh > logs/hw.log 2>&1 &
  echo $! > logs/hw.pid
  echo "$(date +%T) relaunch $i pid $!" >> logs/hw_retry.log
done
