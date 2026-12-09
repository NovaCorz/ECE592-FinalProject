#!/usr/bin/env python3
"""Experiment C analysis: agents vs conventional baselines on replayed landscapes (PROTOCOL.md).
Best-so-far after 4/8/12/16 evaluations from the same trajectory (selection by the observed median, scored by the
landscape mean, as for the baselines); final choice; costs; security records; architecture-knowledge ablation.
-> results/agents_summary.json"""
import glob, json, re

import numpy as np

import baselines_grid as B
import replay as R

CK = (4, 8, 12, 16)


def traj(run, env):
    """best-so-far landscape mean after k evaluations (row #0 = free reference)."""
    seen, out = {0: run["rows"][0]["makespan"]}, []
    for r in run["rows"][1:]:
        seen[r["n"]] = r["makespan"]
        b = min(seen, key=seen.get)
        out.append(run["rows"][b]["mean"])
    return out


def at(t, k, base):
    return t[min(k, len(t)) - 1] if t else base


def first_within(t, o, tol):
    """first evaluation whose best-so-far landscape mean is within tol of the oracle (None = never within the budget)."""
    return next((i + 1 for i, v in enumerate(t) if v / o - 1 <= tol), None)


def crit_named(run, env_obj, S):
    """Does the first performance/single call name the reference's critical job (P) as the bottleneck?"""
    calls = [json.loads(l) for l in open(R.FC / "runs" / run["env"] / f"{run['arm']}_s{run['seed']}" / "calls.jsonl")]
    if not calls:
        return None
    first = calls[0]["response"]
    name = S.jalias["P"] if run["arm"] == "Gcb" else "P"
    return bool(re.search(rf"\b{name}\b[^.]{{0,80}}(critical|bottleneck|sets the makespan|longest|limit|slowest|last)", first, re.I)
                or re.search(rf"(critical|bottleneck|longest|slowest)[^.]{{0,60}}\b{name}\b", first, re.I))


def tests(out):
    """Exploratory: evaluations to reach within 2 % of the oracle (never = 17), agent arm (n = 3 seeds) vs the
    application-first sequential baseline (20 seeds), one-sided Mann-Whitney, Holm-adjusted over all (env, arm) pairs.
    The 3 agent seeds are treated as independent draws; this is a screening test, not a population claim."""
    from scipy.stats import mannwhitneyu
    rows = []
    for e, row in out.items():
        bl = json.load(open(R.FC / f"results/baselines_{e}.json"))
        seq = next(k for k in ("seq:app>os", "seq:app>crypto>os") if k in bl["methods"])
        b = [first_within(x["traj_mean"], row["oracle"], 0.02) or 17 for x in bl["methods"][seq]["matched"]]
        for a, v in row["arms"].items():
            g = [p["first_within_2pct"] or 17 for p in v["runs"]]
            rows.append({"env": e, "arm": a, "vs": seq, "agent": g, "baseline_median": float(np.median(b)),
                         "p_one_sided": float(mannwhitneyu(g, b, alternative="less").pvalue)})
    order = sorted(range(len(rows)), key=lambda i: rows[i]["p_one_sided"])
    run_max = 0.0
    for rank, i in enumerate(order):
        run_max = max(run_max, min(1.0, rows[i]["p_one_sided"] * (len(rows) - rank)))
        rows[i]["p_holm"] = run_max
    return rows


def main():
    runs = [json.load(open(f)) for f in sorted(glob.glob(str(R.FC / "runs/*/*/result.json")))]
    envs = sorted({r["env"] for r in runs})
    out = {}
    for e in envs:
        env = B.Env(e)
        S = R.Space(e, blind=True)
        bl = json.load(open(R.FC / f"results/baselines_{e}.json"))
        o, base = env.oracle, bl["base_mean"]
        row = {"oracle": o, "baseline": base, "arms": {}, "baselines": {}}
        for arm in ("Gc", "Gcb", "F", "H"):
            rs = [r for r in runs if r["env"] == e and r["arm"] == arm]
            if not rs:
                continue
            per = []
            for r in sorted(rs, key=lambda r: r["seed"]):
                t = traj(r, env)
                rf = R.FC / "runs" / e / f"{arm}_s{r['seed']}" / "rfv.json"
                per.append({"seed": r["seed"], **{f"gap@{k}": at(t, k, base) / o - 1 for k in CK},
                            "final_gap": r["final_mean"] / o - 1, "first_within_2pct": first_within(t, o, 0.02), "final_is_best_seen": abs(r["final_mean"] - min(t or [base])) < 1e-9,
                            "final": r["final_cfg"], "evals": r["evaluations"], "calls": r["llm_calls"], "cost_usd": r["cost_usd"],
                            "sec_experiments": r["security_experiments"], "hw_seconds": r["hw_seconds"], "blocked": r["blocked"],
                            "names_critical_job_first_call": crit_named(r, env, S),
                            "rfv": json.load(open(rf)) if rf.exists() else None})
            row["arms"][arm] = {"runs": per, **{f"mean_gap@{k}": float(np.mean([p[f"gap@{k}"] for p in per])) for k in CK},
                                "mean_final_gap": float(np.mean([p["final_gap"] for p in per])),
                                "cost_usd": float(sum(p["cost_usd"] for p in per))}
        for k, v in bl["methods"].items():
            m = v["matched"]
            row["baselines"][k] = {**{f"mean_gap@{c}": float(np.mean([at(x["traj_mean"], c, base) / o - 1 for x in m])) for c in CK},
                                   "mean_final_gap": float(np.mean([x["final_gap"] for x in m])),
                                   "p90_final_gap": float(np.percentile([x["final_gap"] for x in m], 90)),
                                   "median_first_within_2pct": float(np.median([first_within(x["traj_mean"], o, 0.02) or 17 for x in m]))}
            if "natural" in v:
                row["baselines"][k]["natural"] = {"evals": v["natural"]["n_evals"], "gap": v["natural"]["final_gap"]}
        out[e] = row
    out_tests = tests(out)
    json.dump(out, open(R.FC / "results/agents_summary.json", "w"), indent=1, default=str)
    json.dump(out_tests, open(R.FC / "results/agents_tests.json", "w"), indent=1)
    for t in out_tests:
        print("TEST", t)
    for e, row in out.items():
        print(f"== {e}: oracle {row['oracle']:.3f} baseline {row['baseline']:.3f} (gap {100 * (row['baseline'] / row['oracle'] - 1):.0f} %)")
        for a, v in row["arms"].items():
            print(f"   {a:5s} " + " ".join(f"@{k} {100 * v[f'mean_gap@{k}']:5.1f}%" for k in CK) + f"  final {100 * v['mean_final_gap']:5.1f}%  "
                  f"seeds final " + ", ".join(f"{100 * p['final_gap']:.1f}" for p in v["runs"]) + f"  ${v['cost_usd']:.2f}")
        for k, v in row["baselines"].items():
            nat = f"  natural {v['natural']['evals']} evals {100 * v['natural']['gap']:.1f}%" if "natural" in v else ""
            print(f"   {k:22s} " + " ".join(f"@{c} {100 * v[f'mean_gap@{c}']:5.1f}%" for c in CK) + f"  final {100 * v['mean_final_gap']:5.1f}%{nat}")


if __name__ == "__main__":
    main()
