#!/usr/bin/env python3
"""Winner's-curse check. 'make' writes results/confirm_set.json: per A scenario / D environment the configurations
chosen by the methods (+ the landscape runner-up). 'analyze' compares the fresh interleaved re-measurement
(raw/confirm.jsonl, 6 reps) with the landscape and recomputes each method's gap to the joint choice on fresh data.
usage: confirm.py make | analyze"""
import json, sys
import numpy as np
import camp

R = camp.CAMP / "results"


def make():
    out = []
    A = json.load(open(R / "A_summary.json"))
    for s in ("W1", "MEM", "CMP", "CRY", "DOM"):
        m = A[s]["methods"]
        sel = {tuple(v["cfg"]): k for k, v in m.items()}
        land = sorted(A[s]["landscape"].items(), key=lambda kv: kv[1][0])
        ru = land[1][0].split("|")
        sel.setdefault((int(ru[0]), ru[1]), "runner_up")
        out += [{"scen": s, "cfg": {"app": c[0], "os": c[1]}, "role": r} for c, r in sel.items()]
    if (R / "D_summary.json").exists():
        D = json.load(open(R / "D_summary.json"))
        for e, r in D.items():
            m = r["methods"]
            seqs = sorted((k for k in m if k.startswith("seq:")), key=lambda k: m[k]["makespan"])
            pairs = sorted((k for k in m if k.startswith("pair:")), key=lambda k: m[k]["makespan"])
            keep = ["joint", "baseline", "independent"] + seqs + pairs  # every distinct method-chosen configuration
            sel = {}
            for k in keep:
                sel.setdefault(tuple(m[k]["cfg"]), k)
            land = sorted(r["landscape"].items(), key=lambda kv: kv[1][0])
            sel.setdefault(tuple(land[1][0].split("|")), "runner_up")
            out += [{"scen": "D_" + e, "cfg": {"app": c[0], "crypto": c[1], "os": c[2]}, "role": k} for c, k in sel.items()]
    p = R / "confirm_set.json"
    assert not p.exists(), "refusing to overwrite"
    json.dump(out, open(p, "w"), indent=1)
    print(len(out), "configurations")


def analyze():
    fresh = {}
    for x in camp.XE.jl_read(camp.CAMP / "raw/confirm.jsonl"):
        if camp.valid(x):
            fresh.setdefault(x["trial"]["ckey"], []).append(x["makespan"])
    A = json.load(open(R / "A_summary.json"))
    D = json.load(open(R / "D_summary.json")) if (R / "D_summary.json").exists() else {}
    out, rng = {}, np.random.default_rng(0)
    for s, summ, names in [(s, A[s], ("app", "os")) for s in ("W1", "MEM", "CMP", "CRY", "DOM")] + \
                          [("D_" + e, r, ("app", "crypto", "os")) for e, r in D.items()]:
        rows = {}
        for meth, v in summ["methods"].items():
            cfg = dict(zip(names, v["cfg"]))
            f = fresh.get(f"{s}|{camp.ckey(cfg)}", [])
            if f:
                rows[meth] = {"cfg": v["cfg"], "landscape": v["makespan"], "fresh_mean": float(np.mean(f)),
                              "fresh_sd": float(np.std(f, ddof=1)) if len(f) > 1 else None, "n": len(f), "_f": f}
        cand = {k: v for k, v in fresh.items() if k.startswith(s + "|")}
        best = min(float(np.mean(v)) for v in cand.values()) if cand else None
        for r in rows.values():
            r["fresh_gap_to_joint"] = r["fresh_mean"] / rows["joint"]["fresh_mean"] - 1
            r["fresh_gap_to_best_confirmed"] = r["fresh_mean"] / best - 1
            r["drift_vs_landscape"] = r["fresh_mean"] / r["landscape"] - 1
            r["fresh_improvement_vs_baseline"] = 1 - r["fresh_mean"] / rows["baseline"]["fresh_mean"]
            g = [rng.choice(r["_f"], len(r["_f"])).mean() / rng.choice(rows["joint"]["_f"], len(rows["joint"]["_f"])).mean() - 1
                 for _ in range(2000)]
            r["fresh_gap_ci95"] = [float(np.percentile(g, 2.5)), float(np.percentile(g, 97.5))]
        for r in rows.values():
            del r["_f"]
        out[s] = {"methods": rows, "best_confirmed": min(cand, key=lambda k: np.mean(cand[k])) if cand else None}
    json.dump(out, open(R / "confirm_summary.json", "w"), indent=1)
    for s, r in out.items():
        print(s, "best confirmed:", r["best_confirmed"])
        for k, v in r["methods"].items():
            print(f"   {k:26s} fresh {v['fresh_mean']:.3f}s (n={v['n']})  gap-to-joint {100 * v['fresh_gap_to_joint']:5.1f}%  "
                  f"[{100 * v['fresh_gap_ci95'][0]:.1f},{100 * v['fresh_gap_ci95'][1]:.1f}]  gap-to-best {100 * v['fresh_gap_to_best_confirmed']:5.1f}%  drift {100 * v['drift_vs_landscape']:+.1f}%")


if __name__ == "__main__":
    {"make": make, "analyze": analyze}[sys.argv[1]]()
