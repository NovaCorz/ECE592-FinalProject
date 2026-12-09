#!/bin/bash
# 4-core pilot driver, budget approved 2026-12-06 (PILOT_PROTOCOL.md §13): 4.0 h hardware and $8 LLM counted from
# T0 = 1796592781 (2026-12-06 16:33 EST). Order: host-quiet check -> P2 -> P5 -> P4 (cap lowered so that the three
# required P6 runs keep 0.45 h each) -> P3 -> P6 required (F s1, G s1, F s2) -> optional (H s1, Hp s1, Gc s1) while the
# budget check passes -> P3/criteria. Every agent run ends with the reserved final-validation suite. Stops on first error.
set -euo pipefail
cd "$(dirname "$0")/.."
unset XL_ENV
PY=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
log=logs/run_pilot_4c.log
T0=1796592781 HW_MAX=4.0 LLM_MAX=8.0 RUN_HW=0.45
step() { echo "== $(date +%FT%T) $*" | tee -a $log; }
# hardware hours and LLM dollars since T0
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
# start an agent run only if hardware stays <= 4.0 h after a 0.45 h run and LLM <= $8 after 1.25x the costliest run
room() { read hw llm nxt < <(used)
  ok=$(python3 -c "print(int($hw + $RUN_HW <= $HW_MAX and $llm + $nxt <= $LLM_MAX))")
  step "budget check: hw $hw h, LLM \$$llm (+\$$nxt expected) -> $([ $ok = 1 ] && echo ok || echo STOP)"; [ $ok = 1 ]; }
# P0: the last 6 load samples (30 min): every CPU 0-7 has median busy < 5 % and no single sample > 25 %
# (isolated ~6 % single-sample blips occur on the idle host; a persistent foreign job shows in every sample)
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
step P2; $PY scripts/pilot.py p2 2>&1 | tee -a $log
[ -s results/p5_groundtruth.jsonl ] && step "P5 already done" || { step P5; $PY scripts/pilot.py p5 2>&1 | tee -a $log; }
read hw llm nxt < <(used)
cap=$(python3 -c "print(round(max(0.0, min(1.2, $HW_MAX - $hw - 3 * $RUN_HW - 0.1)), 3))")
step "P4 (hardware cap $cap h; used so far $hw h)"; XL_P4_CAP_H=$cap $PY scripts/pilot.py p4 2>&1 | tee -a $log
step P3; $PY scripts/pilot_analysis.py 2>&1 | tee -a $log
for r in "F 1" "G 1" "F 2" "H 1" "Hp 1" "Gc 1"; do
  set -- $r
  [ -f runs/pilot/$1_opus-5-5_low_s$2/result.json ] && continue
  room || { step "budget exhausted before P6 $1 seed $2; stopping agent runs"; break; }
  step "P6 $1 seed $2"; $PY scripts/xagents.py $1 --seed $2 2>&1 | tee -a $log
done
step "P3/criteria after P6"; $PY scripts/pilot_analysis.py 2>&1 | tee -a $log
read hw llm nxt < <(used); step "done: hardware $hw h, LLM \$$llm since T0"
