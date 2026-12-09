#!/bin/bash
# waits for the P0 quiet window (same rule as the driver), then starts the follow-up driver; gives up after 3 h
cd "$(dirname "$0")/.."
for i in $(seq 180); do
  python3 - <<'PY' && break
import json, statistics, time
s = [json.loads(l) for l in open("logs/hostload_ookay.jsonl")][-6:]
age = time.time() - time.mktime(time.strptime(s[0]["t"], "%Y-%m-%dT%H:%M:%S"))
med = max(statistics.median(x["busy"][c] for x in s) for c in s[0]["busy"])
mx = max(max(x["busy"].values()) for x in s)
raise SystemExit(0 if age <= 35 * 60 and med < 0.05 and mx <= 0.25 else 1)
PY
  [ $i = 180 ] && { echo "$(date +%FT%T) P0 window not met in 3 h; not started" >> logs/run_followup.console; exit 1; }
  sleep 60
done
exec scripts/run_followup.sh >> logs/run_followup.console 2>&1
