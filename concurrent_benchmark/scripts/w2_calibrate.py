#!/usr/bin/env python3
"""Experiment 6 sizing (pre-registered rule, docs/PREREG_EXPERIMENTS_2026-11-28.md):
roles E,M,I,G <- sp,bt,lu,ft (seeded draw); each kernel uses the largest class in (S, W, A) whose single
isolated run on Ookay is <= 3.5 s; count = max(1, round(3.5 / t_isolated)).
Isolated = the kernel alone on one core (other cores idle w.r.t. our jobs), 3 repetitions, median.
usage: w2_calibrate.py OUTDIR"""
import json, pathlib, statistics, sys
from evaluator import remote

TARGET = 3.5
ROLES = {"E": ("A", "sp"), "M": ("A", "bt"), "I": ("B", "lu"), "G": ("B", "ft")}
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
raw = (out / "raw.jsonl").open("a")


def t_iso(kernel, cls, reps):
    trials = [{"id": f"w2cal_{kernel}.{cls}_r{r}", "policy": "smt", "rot_mod": 1, "timeout": 900,
               "tasks": [{"name": "X", "domain": "A", "workload": f"npb:{kernel}.{cls}", "slot": [0, r % 4, 0]}]}
              for r in range(reps)]
    res = remote(trials)
    for r in res:
        raw.write(json.dumps(r) + "\n"); raw.flush()
    ok = [r["makespan"] for r in res if r.get("status") == "ok" and r.get("all_ok")]
    return statistics.median(ok) if len(ok) == reps else None, [r.get("makespan") for r in res]


sizing = {"rule": "largest class in (S,W,A) with isolated t <= 3.5 s; count = max(1, round(3.5/t))",
          "target_s": TARGET, "roles": {}, "measured": {}}
for role, (dom, k) in ROLES.items():
    chosen = None
    for cls in ("A", "W", "S"):
        t, all_t = t_iso(k, cls, 1 if cls == "A" else 3)
        sizing["measured"][f"{k}.{cls}"] = all_t
        if t is not None and t <= TARGET:
            if cls == "A":  # confirm with the full 3 repetitions
                t, all_t = t_iso(k, cls, 3)
                sizing["measured"][f"{k}.{cls}"] = all_t
            if t <= TARGET:
                chosen = {"kernel": k, "class": cls, "t_isolated": t, "count": max(1, round(TARGET / t))}
                break
    if chosen is None:
        raise SystemExit(f"no class of {k} satisfies the rule")
    sizing["roles"][role] = chosen
    print(role, chosen, flush=True)
dst = pathlib.Path(__file__).resolve().parents[1] / "results/processed/w2_sizing.json"
assert not dst.exists(), "refusing to overwrite the sizing decision"
dst.write_text(json.dumps(sizing, indent=1))
print(json.dumps(sizing, indent=1))
