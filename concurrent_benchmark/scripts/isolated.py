#!/usr/bin/env python3
"""Isolated profiles of every batch job variant on Ookay (slowdown denominators). usage: isolated.py OUT.jsonl"""
import json, sys
import problem
from evaluator import remote
trials = [t for rot in (0, 1) for t in problem.isolated_trials("iso", rot)]
raw = remote(trials)
with open(sys.argv[1], "a") as f:
    for r in raw:
        f.write(json.dumps(r) + "\n")
print("isolated done", len(raw))
