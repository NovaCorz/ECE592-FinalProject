#!/usr/bin/env python3
"""POST-HOC diagnostic (not pre-registered; does not change Experiment 2 verdicts): AES-NI isolated,
30M measurements without early stop, 3 runs each for the pt test (flagged at |t|~10) and the key test.
usage: dudect_posthoc.py OUT.jsonl"""
import json, sys
from evaluator import remote
with open(sys.argv[1], "a") as f:
    for test in (sys.argv[2].split(",") if len(sys.argv) > 2 else ("pt", "key")):
        for r in range(3):
            tr = {"id": f"dudect_posthoc_{test}_r{r}", "policy": "smt", "rot_mod": 1, "timeout": 1500,
                  "tasks": [{"name": "C", "domain": "A", "workload": f"dudect:aesni:{test}:30000000:{7000 + 10 * r}:nostop",
                             "slot": [0, r % 4, 0]}]}
            rec = remote([tr])[0]
            txt = (rec.get("instances", {}).get("C") or [{}])[0].get("tail", "")
            line = next((l for l in txt.splitlines() if l.startswith('{"test"')), None)
            rec["dudect"] = json.loads(line) if line else None
            f.write(json.dumps(rec) + "\n"); f.flush()
            print(test, r, rec.get("status"), rec["dudect"], flush=True)
