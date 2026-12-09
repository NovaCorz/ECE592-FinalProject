#!/usr/bin/env python3
"""Independent confirmation block: re-measure selected configs with fresh, interleaved repetitions.
Candidates: reference, oracle top-3, oracle-derived independent & sequential combos, and every
method run's selected config. usage: confirm.py OUT.jsonl [--reps 6]"""
import argparse, glob, json, pathlib, random
import problem
from evaluator import remote, summarize

ROOT = pathlib.Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--reps", type=int, default=6)
ap.add_argument("--runs", default="results/raw/opt_ookay/runs"); ap.add_argument("--oracle", default="results/raw/opt_ookay/oracle/oracle.jsonl")
ap.add_argument("--osum", default="results/processed/opt_oracle_summary.json")
ap.add_argument("--skip", default="", help="earlier confirm.jsonl: configs already confirmed there are not re-run")
ap.add_argument("--no-corners", action="store_true")
a = ap.parse_args()
osum = json.load(open(ROOT / a.osum))
oracle = [json.loads(l) for l in open(ROOT / a.oracle)]
oracle = sorted((o for o in oracle if o["summary"]["valid"]), key=lambda o: o["summary"]["makespan"])
cands = {problem.key(problem.REFERENCE): (problem.REFERENCE, ["reference"])}
for i, o in enumerate(oracle[:3]):
    cands.setdefault(o["key"], (o["cfg"], []))[1].append(f"oracle_top{i + 1}")
for p, k in (() if a.no_corners else ((0, 11), (11, 8), (11, 11))):  # corners of the 2x2 p_cfg {0,11} x place {8,11} interaction
    c = {"p_cfg": p, "aes": "aesni", "place": k}
    cands.setdefault(problem.key(c), (c, []))[1].append("interaction_corner")
for name in ("oracle_independent", "oracle_seq_app_first", "oracle_seq_sched_first"):
    c = osum[name].get("cfg") or {k: osum[name][k] for k in ("p_cfg", "aes", "place")}
    c = {"p_cfg": int(c["p_cfg"]), "aes": c["aes"], "place": int(c["place"])}
    cands.setdefault(problem.key(c), (c, []))[1].append(name)
for s in sorted(glob.glob(str(ROOT / a.runs / "*/summary.json"))):
    b = json.load(open(s)).get("best")
    if b:
        cands.setdefault(problem.key(b["cfg"]), (b["cfg"], []))[1].append(pathlib.Path(s).parent.name)
if a.skip:
    done = {json.loads(l)["key"] for l in open(ROOT / a.skip)}
    cands = {k: v for k, v in cands.items() if k not in done}
assert not pathlib.Path(a.out).exists(), "refusing to overwrite"
print("candidates:", {k: v[1] for k, v in cands.items()}, flush=True)
trials = [(k, problem.trial(c, "confirm", rot=r)) for k, (c, _) in cands.items() for r in range(a.reps)]
random.Random(7).shuffle(trials)  # interleave candidates in time
results = {}
for i in range(0, len(trials), 6):
    chunk = trials[i:i + 6]
    for (k, _), r in zip(chunk, remote([t for _, t in chunk])):
        results.setdefault(k, []).append(r)
with open(a.out, "w") as f:
    for k, (c, who) in cands.items():
        f.write(json.dumps({"key": k, "cfg": c, "selected_by": who, "summary": summarize(results[k])}) + "\n")
print("confirmed", len(cands), "configs")
