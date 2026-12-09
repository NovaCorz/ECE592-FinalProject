#!/usr/bin/env python3
"""Makespan confirmation requested by the agents (P4 / X5): 6 repetitions per configuration on rotated cores,
interleaved in a seeded random order, through the policy-checked, monitored worker (W1 workload).
usage: confirm_configs.py OUT.jsonl"""
import json, pathlib, random, statistics, sys

SI = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SI.parent / "scripts"))
import problem  # noqa: E402
from evaluator import remote  # noqa: E402

CFGS = [(7, 11), (11, 11), (15, 11), (15, 6)]
out = pathlib.Path(sys.argv[1])
trials = [problem.trial({"p_cfg": p, "aes": "aesni", "place": pl}, "si_conf", rot=r)
          for p, pl in CFGS for r in range(6)]
for i, t in enumerate(trials):
    t["id"] = f"{t['id']}_{i}"
random.Random("si-confirm").shuffle(trials)
done = {json.loads(l)["id"] for l in open(out)} if out.exists() else set()
with out.open("a") as f:
    for t in trials:
        if t["id"] in done:
            continue
        rec = remote([t])[0]
        rec["cfg"] = t["cfg"]
        for L in rec.get("instances", {}).values():
            for i in L:
                i.pop("tail", None)
        f.write(json.dumps(rec) + "\n")
        f.flush()
        iso = rec.get("isolation") or {}
        print(t["id"], rec.get("status"), rec.get("all_ok"), rec.get("makespan"), iso.get("n_cross_domain"), iso.get("n_affinity_violations"), flush=True)
rows = [json.loads(l) for l in open(out)]
for p, pl in CFGS:
    m = [r["makespan"] for r in rows if r["cfg"] == {"p_cfg": p, "aes": "aesni", "place": pl} and r.get("status") == "ok" and r.get("all_ok")]
    print(f"p{p:02d}/pl{pl:02d}: n={len(m)} median={statistics.median(m):.3f} min={min(m):.3f} max={max(m):.3f}")
