#!/usr/bin/env python3
"""Experiment 4: re-measure the five configurations of interest with the strengthened isolation monitor
active; keeps every raw trial record. usage: confirm_security.py OUTDIR [--reps 6]"""
import argparse, json, pathlib, random
import problem
from evaluator import remote, summarize

CONFIGS = {"reference": (0, "aesni", 8), "independent": (15, "aesni", 8), "seq_app_first": (15, "aesni", 6),
           "joint_p07": (7, "aesni", 11), "joint_alt_p11": (11, "aesni", 11)}
ap = argparse.ArgumentParser(); ap.add_argument("outdir"); ap.add_argument("--reps", type=int, default=6)
a = ap.parse_args()
out = pathlib.Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
assert not (out / "summary.jsonl").exists(), "refusing to overwrite"
trials = [(n, problem.trial({"p_cfg": p, "aes": s, "place": k}, "secconf", rot=r))
          for n, (p, s, k) in CONFIGS.items() for r in range(a.reps)]
random.Random(11).shuffle(trials)
res = {}
with (out / "raw.jsonl").open("w") as f:
    for i in range(0, len(trials), 5):
        chunk = trials[i:i + 5]
        for (n, _), r in zip(chunk, remote([t for _, t in chunk])):
            f.write(json.dumps(dict(r, config_name=n)) + "\n"); f.flush()
            res.setdefault(n, []).append(r)
with (out / "summary.jsonl").open("w") as f:
    for n, (p, s, k) in CONFIGS.items():
        rs = res[n]
        iso = [r.get("isolation", {}) for r in rs]
        f.write(json.dumps({"name": n, "cfg": {"p_cfg": p, "aes": s, "place": k}, "summary": summarize(rs),
                            "trials": len(rs), "rejected": sum(r.get("status") == "rejected" for r in rs),
                            "planned_violations": sum(len(r.get("violations", [])) for r in rs),
                            "affinity_readback_ok": sum(bool(r.get("affinity_ok")) for r in rs),
                            "monitor_samples": sum(i.get("samples", 0) for i in iso),
                            "threads_seen": sum(i.get("threads_seen", 0) for i in iso),
                            "n_affinity_violations": sum(i.get("n_affinity_violations", 0) for i in iso),
                            "n_cpu_violations": sum(i.get("n_cpu_violations", 0) for i in iso),
                            "n_cross_domain": sum(i.get("n_cross_domain", 0) for i in iso)}) + "\n")
print("done")
