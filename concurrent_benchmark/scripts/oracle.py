#!/usr/bin/env python3
"""Exhaustive enumeration of the joint space (never shown to online methods).
Resumable: skips configs already in OUT. usage: oracle.py RUNDIR [--reps 2] [--seed 0]"""
import argparse, json, pathlib, random
import problem
from evaluator import remote, summarize

ap = argparse.ArgumentParser(); ap.add_argument("rundir"); ap.add_argument("--reps", type=int, default=2)
ap.add_argument("--seed", type=int, default=0); ap.add_argument("--batch", type=int, default=4)
a = ap.parse_args()
rd = pathlib.Path(a.rundir); rd.mkdir(parents=True, exist_ok=True)
out = rd / "oracle.jsonl"
done = {json.loads(l)["key"] for l in out.open()} if out.exists() else set()
todo = [c for c in problem.space() if problem.key(c) not in done]
random.Random(a.seed).shuffle(todo)
for i in range(0, len(todo), a.batch):  # small batches amortize ssh; order randomized
    chunk = todo[i:i + a.batch]
    trials = [problem.trial(c, f"oracle", rot=(2 * k + j) % 4) for j, c in enumerate(chunk) for k in range(a.reps)]
    raw = remote(trials)
    with out.open("a") as f:
        for j, c in enumerate(chunk):
            r = raw[j * a.reps:(j + 1) * a.reps]
            f.write(json.dumps({"key": problem.key(c), "cfg": c, "summary": summarize(r), "raw": r}) + "\n")
    print(f"{len(done) + i + len(chunk)}/{len(problem.space())}", flush=True)
