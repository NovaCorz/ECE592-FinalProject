#!/usr/bin/env python3
"""Quick per-trial summary of a results.jsonl: elapsed, ok, IPC, cache-miss/kinstr, GHz."""
import json, sys
for line in open(sys.argv[1]):
    r = json.loads(line)
    if "header" in r or "fatal" in r: print({k: r[k] for k in r if k in ("fatal",)} or r.get("topology",{}).get("model")); continue
    for n, L in r.get("instances", {}).items():
        for i in L:
            if i.get("killed"): continue
            c = {k.split(":")[0]: v.get("value") for k, v in i["counters"].items()}
            ins, cyc = c.get("instructions") or 0, c.get("cycles") or 0
            print(f"{r['id']:45s} {n:3s} {i['elapsed']:8.2f}s ok={i['ok']} ipc={ins/cyc if cyc else 0:5.2f} "
                  f"mpki={1000*(c.get('cache-misses') or 0)/ins if ins else 0:6.2f} ghz={cyc/(c.get('task-clock') or 1)/1e6 if cyc else 0:4.2f}")
