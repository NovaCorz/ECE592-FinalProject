#!/usr/bin/env python3
"""Conventional optimizers (A-E) on the permitted space by replay. usage: XL_WORKLOAD=W1 baselines_replay.py [--seeds 100]

Same protocol as the LLM approaches: the reference (p00, pl08) is given for free; 8 DISTINCT further evaluations;
each evaluation returns the recorded oracle measurement (median of 2 reps, makespan + per-job times) of that
configuration only. Existing implementations in ../../scripts/baselines.py are reused unchanged where their budget
logic fits 8 evaluations (random, greedy, coordinate, model_based, critical_path, model_perjob). Independent and
sequential need a budget-8 layer split (pre-registered, EXPERIMENT_PREREGISTRATION.md section 4):
  independent      mitigation layer: one best-improvement round of single-bit flips of p_cfg at the reference placement
                   (4 evals); placement layer: 3 placements at the reference p_cfg (seeded random order); combination (1).
  seq_mit_first    mitigation layer (4 bit flips) then placement layer at the chosen p_cfg (4 placements, seeded order).
  seq_place_first  placement layer (4 placements) then mitigation layer at the chosen placement (4 bit flips).
Model-based optimizers use n_init = 3 (reference + 2 random); the budget-24 studies used 6.
Writes ../results/conventional/<W>_<method>.jsonl (one line per seed)."""
import argparse, json, random, sys

import mx  # noqa: E402  (sets the permitted space; must precede baselines)
import baselines as B  # noqa: E402
from evaluator import BudgetExhausted  # noqa: E402

problem = mx.problem
EVALS = 8
FEEDBACK = {"independent": "makespan", "seq_mit_first": "makespan", "seq_place_first": "makespan", "random": "makespan",
            "greedy": "makespan", "coordinate": "makespan", "model_based": "makespan",
            "critical_path": "per-job", "model_perjob": "per-job"}


class ReplayEvaluator:
    def __init__(self, budget=EVALS):
        self.budget, self.used, self.history, self.rejected = budget, 0, [], 0
        self.seen = set()

    def evaluate(self, cfg, why=""):
        r, err = mx.perf(cfg)
        if err:
            self.rejected += 1
            return {"valid": False, "rejected": err}
        k = (r["p_cfg"], r["place"])
        free = k == mx.REF and not self.history
        if not free:
            assert k not in self.seen, f"duplicate evaluation {k}"  # Search caches; never happens
            if self.used >= self.budget:
                raise BudgetExhausted()
            self.used += 1
        self.seen.add(k)
        self.history.append({"n": 0 if free else self.used, "p_cfg": k[0], "place": k[1], "makespan": r["makespan"], "why": why})
        return {"valid": True, "makespan": r["makespan"], "reps": [{"valid": True, "jobs": r["jobs"]}]}


def _layer(s, base, layer, cap, rng, why):
    """Within-layer search holding the other layer at base; spends <= cap new evaluations."""
    best = dict(base)
    s.f(best, why)
    start = s.ev.used
    if layer == "mit":  # best-improvement single-bit-flip rounds (baselines.Search.opt_layer logic)
        improved = True
        while improved and s.ev.used - start < cap:
            improved, cur = False, best
            for b in range(4):
                if s.ev.used - start >= cap:
                    break
                c = dict(cur, p_cfg=cur["p_cfg"] ^ (1 << b))
                if s.f(c, why) < s.f(best, why):
                    best, improved = c, True
    else:
        order = [k for k in range(12) if k != base["place"]]
        rng.shuffle(order)
        for k in order:
            if s.ev.used - start >= cap:
                break
            c = dict(base, place=k)
            if s.f(c, why) < s.f(best, why):
                best = c
    return best


def independent(ev, seed=0):
    s, rng, ref = B.Search(ev), random.Random(seed), dict(problem.REFERENCE)
    pm = _layer(s, ref, "mit", 4, rng, "independent:mitigation")
    pp = _layer(s, ref, "place", 3, rng, "independent:placement")
    combo = dict(ref, p_cfg=pm["p_cfg"], place=pp["place"])
    s.f(combo, "independent:combined")
    return combo


def sequential(ev, order, seed=0):
    s, rng, cur = B.Search(ev), random.Random(seed), dict(problem.REFERENCE)
    for L in order:
        cur = _layer(s, cur, L, 4, rng, f"sequential:{'>'.join(order)}:{L}")
    return cur


METHODS = {"independent": independent,
           "seq_mit_first": lambda ev, seed=0: sequential(ev, ["mit", "place"], seed),
           "seq_place_first": lambda ev, seed=0: sequential(ev, ["place", "mit"], seed),
           "random": B.random_search, "greedy": B.greedy, "coordinate": B.coordinate,
           "model_based": lambda ev, seed=0: B.model_based(ev, seed, n_init=3),
           "critical_path": B.critical_path,
           "model_perjob": lambda ev, seed=0: B.model_perjob(ev, seed, n_init=3)}


def run(method, seed):
    ev = ReplayEvaluator()
    sel = None
    try:
        sel = METHODS[method](ev, seed=seed)
    except BudgetExhausted:
        pass
    own = [h for h in ev.history if h["n"] > 0]
    allh = ev.history
    best = min(allh, key=lambda h: h["makespan"])
    if isinstance(sel, dict) and method in ("independent", "seq_mit_first", "seq_place_first"):
        final = mx.perf(sel)[0]
        final = {"p_cfg": final["p_cfg"], "place": final["place"], "makespan": final["makespan"]}
    else:  # optimizers without an explicit selection rule return their best measured configuration
        final = {k: best[k] for k in ("p_cfg", "place", "makespan")}
    bsf, cur = [], mx.TABLE[mx.REF]["makespan"]
    for h in own:
        cur = min(cur, h["makespan"]); bsf.append(cur)
    return {"workload": mx.WL, "method": method, "feedback": FEEDBACK[method], "seed": seed, "evaluations": len(own),
            "rejected_invalid": ev.rejected, "evaluated": [(h["p_cfg"], h["place"], h["makespan"]) for h in own],
            "best_so_far": bsf, "best_measured": {k: best[k] for k in ("p_cfg", "place", "makespan")}, "final_selected": final,
            "distinct_p_cfg": len({h["p_cfg"] for h in own}), "distinct_place": len({h["place"] for h in own})}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seeds", type=int, default=100)
    a = ap.parse_args()
    out = mx.ME / "results/conventional"
    out.mkdir(parents=True, exist_ok=True)
    for m in METHODS:
        f = out / f"{mx.WL}_{m}.jsonl"
        if f.exists():
            print("exists, skipped:", f.name); continue
        rows = [run(m, s) for s in range(a.seeds)]
        f.write_text("".join(json.dumps(r) + "\n" for r in rows))
        fin = sorted(r["final_selected"]["makespan"] for r in rows)
        print(f"{mx.WL} {m:16s} evals={rows[0]['evaluations']} final median={fin[len(fin) // 2]:.3f} "
              f"min={fin[0]:.3f} max={fin[-1]:.3f} oracle={mx.TABLE[mx.ORACLE_BEST]['makespan']:.3f}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        for m in METHODS:
            r = run(m, 1)
            assert (r["evaluations"] == EVALS or m == "independent" and r["evaluations"] == EVALS - 1) and len({(p, pl) for p, pl, _ in r["evaluated"]}) == r["evaluations"], (m, r)
            assert mx.REF not in [(p, pl) for p, pl, _ in r["evaluated"]], m
        print("baselines_replay self-check pass")
    else:
        main()
