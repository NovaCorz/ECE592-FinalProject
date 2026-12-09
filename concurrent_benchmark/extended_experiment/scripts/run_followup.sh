#!/bin/bash
# Follow-up driver, approved 2026-12-07 (PILOT_PROTOCOL.md §14): 3.0 h hardware and $5 LLM counted from
# T0 = 1796647388 (2026-12-07 07:43 EST).
#   A. 4c, unchanged environment: Gc s1, then H+ s1 (same prompts, budgets and reserved final-validation suite as the
#      4c pilot runs; same admission check; stop at the first refusal); then P3 on 4c -> pilot_analysis_4c_followup.json
#   B. 4x (exclusive-core revision, LLM-free): P2 -> P3 -> P4 (cap = min(1.2, 3.0 - used - 0.15) h) -> P3.
# Stops on the first error. Never overwrites results.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
log=logs/run_followup.log
T0=1796647388 HW_MAX=3.0 LLM_MAX=5.0 RUN_HW=0.45
export XL_LLM_CAP=$LLM_MAX XL_LLM_T0=$T0
step() { echo "== $(date +%FT%T) $*" | tee -a $log; }
used() { $PY - "$T0" <<'PY'
import json, pathlib, sys
t0 = float(sys.argv[1])
L = lambda p: [json.loads(l) for l in open(p)] if pathlib.Path(p).exists() else []
hw = sum(r.get("wall_s", 0) for r in L("logs/hw_ledger.jsonl") if r["t"] >= t0) / 3600
llm = sum(r.get("cost_usd") or 0 for r in L("logs/llm_ledger.jsonl") if r["t"] >= t0)
runs = [json.load(open(p))["cost_usd"] for p in pathlib.Path("runs/pilot").glob("*/result.json")]
print(f"{hw:.3f} {llm:.2f} {1.25 * max(runs) if runs else 2.5:.2f}")
PY
}
room() { read hw llm nxt < <(used)
  ok=$(python3 -c "print(int($hw + $RUN_HW <= $HW_MAX and $llm + $nxt <= $LLM_MAX))")
  step "budget check: hw $hw h, LLM \$$llm (+\$$nxt expected) -> $([ $ok = 1 ] && echo ok || echo STOP)"; [ $ok = 1 ]; }
quiet() { python3 - <<'PY'
import json, statistics, time
s = [json.loads(l) for l in open("logs/hostload_ookay.jsonl")][-6:]
age = time.time() - time.mktime(time.strptime(s[0]["t"], "%Y-%m-%dT%H:%M:%S"))
med = max(statistics.median(x["busy"][c] for x in s) for c in s[0]["busy"])
mx = max(max(x["busy"].values()) for x in s)
print(f"P0 quiet check: last 6 samples from {s[0]['t']} ({age / 60:.0f} min), max per-CPU median {med}, max sample {mx}")
raise SystemExit(0 if len(s) == 6 and age <= 35 * 60 and med < 0.05 and mx <= 0.25 else 1)
PY
}
quiet 2>&1 | tee -a $log; quiet >/dev/null 2>&1 || { step "P0 host requirement not met; not starting"; exit 1; }
# ---- A: 4c follow-up agent runs
unset XL_ENV
for r in "Gc 1" "Hp 1"; do
  set -- $r
  [ -f runs/pilot/$1_opus-5-5_low_s$2/result.json ] && continue
  room || { step "budget refused 4c $1 seed $2; stopping agent runs"; break; }
  step "4c P6 $1 seed $2"; $PY scripts/xagents.py $1 --seed $2 2>&1 | tee -a $log
done
step "P3 4c follow-up"; $PY scripts/pilot_analysis.py --out results/pilot_analysis_4c_followup.json 2>&1 | tee -a $log
# ---- B: 4x LLM-free re-pilot
export XL_ENV=4x
step "4x P2"; $PY scripts/pilot.py p2 2>&1 | tee -a $log
step "4x P3 (interim)"; $PY scripts/pilot_analysis.py --out results/pilot_analysis_4x_interim.json 2>&1 | tee -a $log
read hw llm nxt < <(used)
cap=$(python3 -c "print(round(max(0.0, min(1.2, $HW_MAX - $hw - 0.15)), 3))")
step "4x P4 (hardware cap $cap h; used so far $hw h)"; XL_P4_CAP_H=$cap $PY scripts/pilot.py p4 2>&1 | tee -a $log
step "4x P3"; $PY scripts/pilot_analysis.py 2>&1 | tee -a $log
read hw llm nxt < <(used); step "done: hardware $hw h, LLM \$$llm since T0"
