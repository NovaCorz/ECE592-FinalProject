#!/usr/bin/env python3
"""Experiment A analysis -> results/A_summary.json (+ reused W1-old / W2 oracle landscapes, pinned placements only).
usage: analyze_A.py"""
import json, pathlib, sys
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import camp, factorial as F  # noqa: E402

CAMP = camp.CAMP


def load(raw_p, scen_filter=None):
    L, J = {}, {}
    for x in camp.XE.jl_read(raw_p):
        if not camp.valid(x):
            continue
        s, c = x["trial"]["scen"], x["trial"]["cfg"]
        if scen_filter and s not in scen_filter:
            continue
        k = (c["app"], c["os"])
        L.setdefault(s, {}).setdefault(k, []).append(x["makespan"])
        ends = {n: max(i["end"] for i in v if "end" in i) for n, v in x["instances"].items()}
        J.setdefault(s, {}).setdefault(k, []).append(ends)
    return L, J


def critical(J):
    """cfg -> most frequent last-finishing job; plus mean per-job completion."""
    out = {}
    for k, reps in J.items():
        last = [max(e, key=e.get) for e in reps]
        out[k] = {"critical": max(set(last), key=last.count), "jobs": {n: float(np.mean([e[n] for e in reps])) for n in reps[0]}}
    return out


def oracle_landscape(path):
    """Reuse an existing exhaustive oracle (problem.py space): AES-NI only, every p_cfg, 12 pinned placements."""
    import problem
    names = {i: "pl%02d" % next(j for j, c in enumerate(camp.pinned_placements(camp.SCEN["W1"]))
                                 if sorted(map(sorted, c)) == sorted(map(sorted, p))) for i, p in enumerate(problem.PLACEMENTS)}
    L, J = {}, {}
    for l in open(path):
        r = json.loads(l)
        c = r["cfg"]
        if c["aes"] != "aesni":
            continue
        reps = [x for x in r["summary"]["reps"] if x["valid"]]
        if reps:
            L[(c["p_cfg"], names[c["place"]])] = [x["makespan"] for x in reps]
            J[(c["p_cfg"], names[c["place"]])] = [x["jobs"] for x in reps]
    ref = names[next(i for i, c in enumerate(problem.PLACEMENTS) if ("I", "G") in c and ("P",) in c and ("C",) in c)]
    return L, J, ref


def analyze(L, J, base, apps=None):
    apps = apps or sorted({k[0] for k in L})
    oss = sorted({k[1] for k in L}, key=lambda o: (not o.startswith("pl"), o))
    L = {k: v for k, v in L.items() if k[0] in apps}
    layers = [("app", apps), ("os", oss)]
    f = F.means(L)
    crit = critical({k: v for k, v in J.items() if k in L})
    ev = F.evaluate(L, layers, base)
    for m, r in ev.items():
        r["critical_job"] = crit[tuple(r["cfg"])]["critical"]
        r["jobs"] = crit[tuple(r["cfg"])]["jobs"]
        r["os_desc"] = r["cfg"][1]
    cv = [np.std(v, ddof=1) / np.mean(v) for v in L.values() if len(v) > 1]
    return {"n_cfg": len(L), "n_reps": sum(map(len, L.values())), "baseline": list(base), "methods": ev,
            "anova": F.anova(L, layers),
            "best_app_per_os": F.preferred(f, layers, 0, 1), "best_os_per_app": F.preferred(f, layers, 1, 0),
            "max_2x2_interaction": F.interaction_contrast(L, layers, 0, 1),
            "critical_jobs": {j: sum(1 for c in crit.values() if c["critical"] == j) for j in {c["critical"] for c in crit.values()}},
            "rep_cv_median": float(np.median(cv)) if cv else None, "rep_cv_p90": float(np.percentile(cv, 90)) if cv else None,
            "landscape": {f"{k[0]}|{k[1]}": [float(np.mean(v)), len(v)] for k, v in L.items()}}


def main():
    out = {}
    L, J = load(CAMP / "raw/A.jsonl")
    for s in camp.SCEN:
        if s in L and len(L[s]) < len(camp.os_levels(s)) * len(camp.P_LEVELS):
            print(f"{s}: incomplete ({len(L[s])} cells measured), skipped")
        elif s in L:
            out[s] = analyze(L[s], J[s], (0, "part2"))
            out[s]["os_levels"] = {k: camp.describe_os(o) for k, o in camp.os_levels(s).items()}
            out[s]["complete"] = all(len(v) >= 3 for v in L[s].values()) and len(L[s]) == len(camp.os_levels(s)) * len(camp.P_LEVELS)
    root = CAMP.parent / "results/raw"
    for name, p in (("W1_old_oracle", root / "opt_ookay/oracle/oracle.jsonl"), ("W2_old_oracle", root / "opt_ookay_w2/oracle/oracle.jsonl")):
        Lo, Jo, ref = oracle_landscape(p)
        out[name] = analyze(Lo, Jo, (0, ref), apps=camp.P_LEVELS)
        out[name + "_all16"] = analyze(Lo, Jo, (0, ref))
        out[name]["note"] = "existing exhaustive oracle (2 reps, pinned placements only); baseline = original REFERENCE placement"
    if "W1" in L:  # replication: same pinned cells, old vs new session
        Lo, _, ref = oracle_landscape(root / "opt_ookay/oracle/oracle.jsonl")
        fo, fn = F.means(Lo), F.means(L["W1"])
        common = [k for k in fn if k in fo]
        a, b = np.array([fo[k] for k in common]), np.array([fn[k] for k in common])
        out["W1_replication"] = {"n_common": len(common), "pearson_r": float(np.corrcoef(a, b)[0, 1]) if len(common) > 2 else None,
                                 "median_ratio_new_old": float(np.median(b / a)) if len(common) else None}
        out["W1_ref"] = analyze(L["W1"], J["W1"], (0, ref))["methods"]
    (CAMP / "results").mkdir(exist_ok=True)
    json.dump(out, open(CAMP / "results/A_summary.json", "w"), indent=1, default=str)
    for s, r in out.items():
        if "methods" not in r:
            continue
        m = r["methods"]
        a = r["anova"]
        print(f"{s:14s} n={r['n_cfg']:3d} base {m['baseline']['makespan']:.3f}s | " +
              " ".join(f"{k.replace('seq:', '')}={100 * v['improvement_vs_baseline']:.1f}%/{100 * v['gap_to_joint']:.1f}%" for k, v in m.items() if k != "baseline") +
              f" | AxO share {100 * a['appxos']['share_of_explained']:.1f}% (noise {100 * a['appxos']['noise_expected_share']:.1f}%, p={a['appxos']['p']:.2g}, peta2={a['appxos']['partial_eta2']:.2f})"
              f" | best app per os {set(r['best_app_per_os'].values())} | crit {r['critical_jobs']}")


if __name__ == "__main__":
    main()
