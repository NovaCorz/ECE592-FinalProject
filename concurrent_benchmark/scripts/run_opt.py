#!/usr/bin/env python3
"""Run one optimization method on real hardware.
usage: run_opt.py METHOD RUNDIR [--seed N] [--budget 24] [--llm claude:MODEL|codex[:MODEL]]
METHOD in baselines.METHODS or {generic, crosslayer}."""
import argparse, json, pathlib, time
import agent, baselines
from evaluator import Evaluator, BudgetExhausted

ap = argparse.ArgumentParser()
ap.add_argument("method"); ap.add_argument("rundir")
ap.add_argument("--seed", type=int, default=0); ap.add_argument("--budget", type=int, default=24)
ap.add_argument("--llm", default="claude:claude-opus-5-5")
a = ap.parse_args()
rd = pathlib.Path(a.rundir)
if (rd / "summary.json").exists():
    raise SystemExit(f"{rd} already complete; refusing to overwrite")
ev = Evaluator(rd, a.budget)
meta = {"method": a.method, "seed": a.seed, "budget": a.budget, "start": time.strftime("%Y-%m-%dT%H:%M:%S")}
if a.method in ("generic", "crosslayer", "mkonly", "blind"):
    kind, _, model = a.llm.partition(":")
    llm = agent.ClaudeCLI(model) if kind == "claude" else agent.CodexCLI(model or None)
    meta["llm"] = a.llm
    (rd / "meta.json").write_text(json.dumps(meta))
    agent.run(ev, llm, a.method, a.seed)
else:
    (rd / "meta.json").write_text(json.dumps(meta))
    try:
        baselines.METHODS[a.method](ev, seed=a.seed)
    except BudgetExhausted:
        pass
best = ev.best()
(rd / "summary.json").write_text(json.dumps(dict(meta, end=time.strftime("%Y-%m-%dT%H:%M:%S"), used=ev.used,
     hw_seconds=ev.hw_seconds, best=best, history=ev.history), indent=1))
print(a.method, "used", ev.used, "best", best and best["cfg"], best and best["makespan"])
