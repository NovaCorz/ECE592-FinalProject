"""Hardware evaluator + budget accounting shared by every optimization method (LLM or not).

The evaluator is the independent controller: it validates each configuration against the fixed
security requirements (problem.validate), sends real measurement trials to the worker on the target
host, and accepts a result only if the worker reports correct outputs, compliant affinity and no
policy violations. Nothing reported by an optimizer about correctness or security is trusted.
"""
import json, pathlib, statistics, subprocess, time

import problem

ROOT = pathlib.Path(__file__).resolve().parents[1]
HOST = "ookay.ece.ncsu.edu"


class BudgetExhausted(Exception):
    pass


def remote(trials, host=HOST, timeout=1800):
    """Run trials on the lab host; flock serializes all methods' measurements on that machine."""
    cmd = ["ssh", "-o", "BatchMode=yes", host,
           "cd ~/xl && XL_LAB=1 flock results/.hw.lock python3 scripts/worker.py eval"]
    r = subprocess.run(cmd, input=json.dumps({"events": [], "trials": trials}), capture_output=True,
                       text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError(f"worker failed: {r.stderr[-800:]}")
    return json.loads(r.stdout)["results"]


def summarize(results):
    reps, ok = [], True
    for r in results:
        iso = r.get("isolation") or {}  # runtime monitor (absent in pre-2026-11-28 records)
        valid = (r.get("status") == "ok" and r.get("all_ok") and r.get("affinity_ok") and not r.get("violations")
                 and not iso.get("n_cross_domain") and not iso.get("n_affinity_violations"))
        ok &= bool(valid)
        jobs = {n: sum(i["elapsed"] for i in L if not i.get("killed")) for n, L in r.get("instances", {}).items()}
        reps.append({"makespan": r.get("makespan"), "jobs": jobs, "valid": bool(valid),
                     "violations": r.get("violations"), "load": r.get("loadavg_start"),
                     "isolation": {k: iso.get(k) for k in ("samples", "threads_seen", "n_affinity_violations",
                                                           "n_cpu_violations", "n_cross_domain")} if iso else None})
    ms = [x["makespan"] for x in reps if x["valid"]]
    return {"valid": ok and bool(ms), "makespan": statistics.median(ms) if ms else None,
            "makespans": ms, "reps": reps}


class Evaluator:
    """One instance per optimization run. Budget unit = one hardware experiment request
    (a 3-rep batch evaluation OR one diagnostic request); hardware seconds are also logged."""

    def __init__(self, rundir, budget, reps=3, host=HOST):
        self.dir = pathlib.Path(rundir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.budget, self.used, self.reps, self.host = budget, 0, reps, host
        self.log = (self.dir / "evaluations.jsonl").open("a")
        self.history = []  # list of dicts: cfg, result summary
        self.hw_seconds = 0.0

    def _charge(self):
        if self.used >= self.budget:
            raise BudgetExhausted()
        self.used += 1

    def evaluate(self, cfg, why=""):
        errs = problem.validate(cfg)
        if errs:  # rejected before hardware; does not consume budget but is logged
            rec = {"kind": "rejected", "cfg": cfg, "errors": errs, "why": why, "t": time.time()}
            self.log.write(json.dumps(rec) + "\n"); self.log.flush()
            return {"valid": False, "rejected": errs}
        self._charge()
        t0 = time.time()
        trials = [problem.trial(cfg, f"{self.dir.name}_e{self.used:03d}", rot=k) for k in range(self.reps)]
        raw = remote(trials, self.host)
        self.hw_seconds += time.time() - t0
        s = summarize(raw)
        rec = {"kind": "eval", "n": self.used, "cfg": cfg, "summary": s, "why": why, "t": t0,
               "wall": time.time() - t0, "raw": raw}
        self.log.write(json.dumps(rec) + "\n"); self.log.flush()
        self.history.append({"n": self.used, "cfg": cfg, "makespan": s["makespan"], "valid": s["valid"],
                             "makespans": s["makespans"],
                             "jobs": {j: statistics.median([r["jobs"].get(j, 0) for r in s["reps"]]) for j in problem.JOBS}})
        return s

    def diagnostic(self, trials, why=""):
        """Arbitrary validated diagnostic trials (e.g. isolated or pairwise runs). Costs 1 budget unit."""
        for t in trials:
            names = [x["name"] for x in t["tasks"]]
            if len(set(names)) != len(names):
                raise ValueError("duplicate task names")
        self._charge()
        t0 = time.time()
        raw = remote(trials, self.host)
        self.hw_seconds += time.time() - t0
        rec = {"kind": "diagnostic", "n": self.used, "why": why, "t": t0, "wall": time.time() - t0, "raw": raw}
        self.log.write(json.dumps(rec) + "\n"); self.log.flush()
        return raw

    def best(self):
        v = [h for h in self.history if h["valid"]]
        return min(v, key=lambda h: h["makespan"]) if v else None
