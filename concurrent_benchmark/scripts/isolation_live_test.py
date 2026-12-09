#!/usr/bin/env python3
"""Live test of the runtime isolation monitor on the lab host with our own benign probe processes
(Experiment 3). Only same-domain or free-core escapes are injected; no cross-domain placement is run.
usage: isolation_live_test.py OUT.jsonl"""
import json, pathlib, sys
from evaluator import remote

T = [
    {"id": "iso_threads", "policy": "smt", "tasks": [
        {"name": "PA", "domain": "A", "workload": "probe:threads:3", "slot": [0, 0, 0]}]},
    {"id": "iso_two_domains_valid", "policy": "smt", "tasks": [
        {"name": "PA", "domain": "A", "workload": "probe:threads:3", "slot": [0, 0, 0]},
        {"name": "PA2", "domain": "A", "workload": "probe:threads:3", "slot": [0, 0, 1]},
        {"name": "PB", "domain": "B", "workload": "probe:threads:3", "slot": [0, 1, 0]}]},
    # fault injection: one thread of PA re-pins itself to CPU 3 (core 3, unused by any job in this trial)
    {"id": "iso_escape_free_core", "policy": "smt", "tasks": [
        {"name": "PA", "domain": "A", "workload": "probe:escape:3:3", "slot": [0, 0, 0]},
        {"name": "PB", "domain": "B", "workload": "probe:threads:3", "slot": [0, 1, 0]}]},
    # planned cross-domain sharing: must be REJECTED before anything is launched
    {"id": "iso_planned_cross_domain", "policy": "smt", "tasks": [
        {"name": "PA", "domain": "A", "workload": "probe:threads:3", "slot": [0, 0, 0]},
        {"name": "PB", "domain": "B", "workload": "probe:threads:3", "slot": [0, 0, 1]}]},
]
for t in T:
    t["rot_mod"] = 1
out = pathlib.Path(sys.argv[1]); out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w") as f:
    for r in remote(T):
        f.write(json.dumps(r) + "\n")
        iso = r.get("isolation", {})
        print(r["id"], r.get("status"), r.get("violations"), {k: iso.get(k) for k in
              ("samples", "threads_seen", "processes_seen", "n_affinity_violations", "n_cpu_violations", "n_cross_domain")})
