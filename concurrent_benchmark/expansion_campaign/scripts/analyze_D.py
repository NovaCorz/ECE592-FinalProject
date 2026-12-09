#!/usr/bin/env python3
"""Experiment D analysis (3-layer full factorial) -> results/D_summary.json. Definitions: docs/PROTOCOL.md, PROTOCOL_D.md."""
import itertools, json
import numpy as np
import camp, factorial as F

CAMP = camp.CAMP


def load():
    L, J = {}, {}
    for x in camp.XE.jl_read(CAMP / "raw/D.jsonl"):
        if not camp.valid(x):
            continue
        c = x["trial"]["cfg"]
        k = (c["app"], c["crypto"], c["os"])
        e = x["trial"]["scen"][2:]
        L.setdefault(e, {}).setdefault(k, []).append(x["makespan"])
        J.setdefault(e, {}).setdefault(k, []).append({n: max(i["end"] for i in v if "end" in i) for n, v in x["instances"].items()})
    return L, J


def conditional_best(f, layers, i):
    """Best level of layer i for every combination of the other layers -> {combo: best}; plus how many distinct."""
    others = [j for j in range(len(layers)) if j != i]
    out = {}
    for combo in itertools.product(*[layers[j][1] for j in others]):
        cands = {}
        for li in layers[i][1]:
            c = [None] * len(layers)
            c[i] = li
            for j, v in zip(others, combo):
                c[j] = v
            if tuple(c) in f:
                cands[li] = f[tuple(c)]
        if cands:
            out["|".join(combo)] = min(cands, key=cands.get)
    return out


def main():
    lv = json.load(open(CAMP / "results/D_levels.json"))
    layers = [("app", lv["app"]), ("crypto", lv["crypto"]), ("os", lv["os"])]
    base = (lv["baseline"]["app"], lv["baseline"]["crypto"], lv["baseline"]["os"])
    L, J = load()
    out = {}
    for e, Le in L.items():
        f = F.means(Le)
        ev = F.evaluate(Le, layers, base)
        for m, r in ev.items():
            reps = J[e][tuple(r["cfg"])]
            last = [max(x, key=x.get) for x in reps]
            r["critical_job"] = max(set(last), key=last.count)
            r["jobs"] = {n: float(np.mean([x[n] for x in reps])) for n in reps[0]}
        cb = {layers[i][0]: conditional_best(f, layers, i) for i in range(3)}
        cv = [np.std(v, ddof=1) / np.mean(v) for v in Le.values() if len(v) > 1]
        out[e] = {"n_cfg": len(Le), "complete": len(Le) == len(lv["app"]) * len(lv["crypto"]) * len(lv["os"]) and all(len(v) >= 3 for v in Le.values()),
                  "methods": ev, "anova": F.anova(Le, layers),
                  "conditional_best": cb, "n_distinct_conditional_best": {k: len(set(v.values())) for k, v in cb.items()},
                  "rep_cv_median": float(np.median(cv)), "rep_cv_p90": float(np.percentile(cv, 90)),
                  "landscape": {"|".join(k): [float(np.mean(v)), len(v)] for k, v in Le.items()}}
    json.dump(out, open(CAMP / "results/D_summary.json", "w"), indent=1, default=str)
    for e, r in out.items():
        m, a = r["methods"], r["anova"]
        print(f"== {e} n={r['n_cfg']} complete={r['complete']} cv_med={100 * r['rep_cv_median']:.2f}% baseline {m['baseline']['makespan']:.3f}s")
        for k, v in m.items():
            print(f"   {k:28s} {'/'.join(v['cfg']):40s} {v['makespan']:.3f}s  impr {100 * v['improvement_vs_baseline']:5.1f}%  gap {100 * v['gap_to_joint']:4.1f}% "
                  f"CI [{100 * v['boot_gap_ci95'][0]:.1f},{100 * v['boot_gap_ci95'][1]:.1f}] P>1% {v['boot_P_gap_gt1pct']:.2f} crit {v['critical_job']}")
        for t, s in a.items():
            if t != "_resid":
                print(f"   anova {t:16s} share {100 * s['share_of_explained']:5.1f}% noise {100 * s['noise_expected_share']:.2f}% p={s['p']:.2g} peta2={s['partial_eta2']:.2f}")
        print("   distinct conditional best:", r["n_distinct_conditional_best"])


if __name__ == "__main__":
    main()
