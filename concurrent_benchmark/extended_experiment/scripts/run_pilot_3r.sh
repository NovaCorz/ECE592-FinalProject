#!/bin/bash
# Reduced 3-core pilot driver (PILOT_PROTOCOL.md §12): P2 (exhaustive) -> P4 -> P5 -> P3/criteria -> P6 required runs
# (F s1, G s1, F s2) -> optional runs (H s1, Hp s1, Gc s1) while budgets allow -> P3/criteria. Stops on first error.
set -euo pipefail
cd "$(dirname "$0")/.."
export XL_ENV=3r
PY=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
log=logs/run_pilot_3r.log
step() { echo "== $(date +%FT%T) $*" | tee -a $log; }
# budget gate for starting one agent run: hardware <= 4.0 h after a pessimistic 0.35 h run; LLM <= $12 after a run
# costing 1.25x the most expensive run so far (or $2.50 before any run)
room() { $PY - <<'PY'
import json, pathlib, sys
L = lambda p: [json.loads(l) for l in open(p)] if pathlib.Path(p).exists() else []
hw = sum(r.get("wall_s", 0) for r in L("logs/hw_ledger.jsonl")) / 3600
spent = sum(r.get("cost_usd") or 0 for r in L("logs/llm_ledger.jsonl"))
runs = [json.load(open(p))["cost_usd"] for p in pathlib.Path("runs").glob("pilot*/*/result.json")]
nxt = 1.25 * max(runs) if runs else 2.5
ok = hw + 0.35 <= 4.0 and spent + nxt <= 12.0
print(f"budget check: hw {hw:.2f} h, LLM ${spent:.2f} (+${nxt:.2f} expected) -> {'ok' if ok else 'STOP'}", file=sys.stderr)
sys.exit(0 if ok else 1)
PY
}
step "P2 (exhaustive)"; $PY scripts/pilot.py p2 2>&1 | tee -a $log
step P4; $PY scripts/pilot.py p4 2>&1 | tee -a $log
[ -s results/p5_groundtruth_3r.jsonl ] && step "P5 already done" || { step P5; $PY scripts/pilot.py p5 2>&1 | tee -a $log; }
step P3; $PY scripts/pilot_analysis.py 2>&1 | tee -a $log
for r in "F 1" "G 1" "F 2" "H 1" "Hp 1" "Gc 1"; do
  set -- $r
  [ -f runs/pilot_3r/$1_opus-5-5_low_s$2/result.json ] && continue
  room 2>&1 | tee -a $log; room 2>/dev/null || { step "budget exhausted before P6 $1 seed $2; stopping agent runs"; break; }
  step "P6 $1 seed $2"; $PY scripts/xagents.py $1 --seed $2 2>&1 | tee -a $log
done
step "P3/criteria after P6"; $PY scripts/pilot_analysis.py 2>&1 | tee -a $log
step done
