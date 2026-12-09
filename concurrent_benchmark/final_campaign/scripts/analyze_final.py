#!/usr/bin/env python3
"""Experiments A (crypto-critical 3-layer) and B (compiler hardening in batches): analysis per PROTOCOL.md.
-> results/XA_summary.json, results/XB_summary.json. usage: analyze_final.py [XA] [XB]"""
import collections, json, sys
import numpy as np

import fc
camp = fc.camp
sys.path.insert(0, str(fc.FC.parent / "expansion_campaign/scripts"))
import factorial as F  # noqa: E402
import analyze_D  # noqa: E402  (conditional_best)

FC, EXP = fc.FC, fc.FC.parent / "expansion_campaign"
A_APP = {0: "gcc13_L1_cfg00", 7: "gcc13_L1_cfg07", 15: "gcc13_L1_cfg15"}
D_APP = {"gcc_lfence": "gcc13_L1_cfg00", "gcc_mixed": "gcc13_L1_cfg07", "icx_mask": "icx_mask"}


def load(path, names, scen_prefix):
    L, J = collections.defaultdict(dict), collections.defaultdict(dict)
    for x in camp.XE.jl_read(path):
        s = x["trial"]["scen"]
        if not s.startswith(scen_prefix) or not camp.valid(x):
            continue
        k = tuple(x["trial"]["cfg"][n] for n in names)
        L[s].setdefault(k, []).append(x["makespan"])
        J[s].setdefault(k, []).append({n: max(i["end"] for i in v if "end" in i) for n, v in x["instances"].items()})
    return L, J


def jobstats(J):
    """per cell: mean job completion times, critical job (modal last finisher)."""
    out = {}
    for k, reps in J.items():
        last = [max(r, key=r.get) for r in reps]
        out[k] = {"jobs": {n: float(np.mean([r[n] for r in reps])) for n in reps[0]}, "critical": max(set(last), key=last.count)}
    return out


def replication(Lnew, Lold, mapping):
    """Pearson r and median ratio over common cells (mapping: new cell -> old cell or None)."""
    pairs = [(np.mean(v), np.mean(Lold[mapping(k)])) for k, v in Lnew.items() if mapping(k) in Lold]
    if len(pairs) < 3:
        return None
    a, b = np.array(pairs).T
    return {"n_common": len(pairs), "pearson_r": float(np.corrcoef(a, b)[0, 1]), "median_ratio_new_old": float(np.median(a / b))}


def common(L, J, layers, base):
    f = F.means(L)
    ev = F.evaluate(L, layers, base)
    js = jobstats(J)
    for r in ev.values():
        r["jobs"], r["critical_job"] = js[tuple(r["cfg"])]["jobs"], js[tuple(r["cfg"])]["critical"]
    an = F.anova(L, layers)
    cv = [np.std(v, ddof=1) / np.mean(v) for v in L.values() if len(v) > 1]
    crit = collections.Counter(js[k]["critical"] for k in L)
    return f, ev, an, js, {"n_cfg": len(L), "n_reps": sum(len(v) for v in L.values()), "methods": ev, "anova": an,
                           "rep_cv_median": float(np.median(cv)), "rep_cv_p90": float(np.percentile(cv, 90)),
                           "critical_job_share": {j: n / len(L) for j, n in crit.items()},
                           "landscape": {"|".join(map(str, k)): [float(np.mean(v)), len(v)] for k, v in L.items()}}


def xa():
    lv = json.load(open(FC / "results/levels.json"))
    layers = [("app", fc.XA_APP), ("crypto", list(fc.XA_CRYPTO)), ("os", fc.XA_OS)]
    base = ("gcc_lfence", "ossl1", "part2")
    L, J = load(FC / "raw/XA.jsonl", ["app", "crypto", "os"], "XA_")
    Ld, _ = load(EXP / "raw/D.jsonl", ["app", "crypto", "os"], "D_MIX")
    dmap = {"ossl1": "ossl@16384", "noavx1": "ossl_noavx@16384"}
    out = {}
    for s in sorted(L):
        cond = s[3:]
        f, ev, an, js, r = common(L[s], J[s], layers, base)
        r["condition"], r["c_work"] = cond, lv["XA"][cond]
        r["complete"] = r["n_cfg"] == 54 and all(len(v) >= 3 for v in L[s].values())
        cb = {layers[i][0]: analyze_D.conditional_best(f, layers, i) for i in range(3)}
        r["conditional_best"], r["n_distinct_conditional_best"] = cb, {k: len(set(v.values())) for k, v in cb.items()}
        r["crypto_terms_share"] = sum(v["share_of_explained"] for t, v in an.items() if "crypto" in t and t != "_resid")
        r["crypto_terms_noise"] = sum(v["noise_expected_share"] for t, v in an.items() if "crypto" in t and t != "_resid")
        # C's own throughput (GiB per s of C completion) per crypto level, mean over cells
        gib = lv["XA"][cond]["mib"] / 1024
        r["c_throughput_gib_s"] = {c: float(np.mean([gib / js[k]["jobs"]["C"] for k in L[s] if k[1] == c])) for c in fc.XA_CRYPTO}
        r["c_time_range_s"] = [float(min(js[k]["jobs"]["C"] for k in L[s])), float(max(js[k]["jobs"]["C"] for k in L[s]))]
        # RQ6: crypto chosen independently vs jointly
        c_ind = min(fc.XA_CRYPTO, key=lambda c: f[(base[0], c, base[2])])
        pa = tuple(ev["pair:app+os"]["cfg"])
        comb = (pa[0], c_ind, pa[2])
        j = f[tuple(ev["joint"]["cfg"])]
        r["rq6"] = {"crypto_only_choice": c_ind, "crypto_only_gain": 1 - f[(base[0], c_ind, base[2])] / f[base],
                    "app_os_pair_plus_independent_crypto": list(comb), "its_gap_to_joint": f[comb] / j - 1,
                    "app_os_pair_gap_to_joint": ev["pair:app+os"]["gap_to_joint"],
                    "app_os_pair_gap_ci95": ev["pair:app+os"]["boot_gap_ci95"]}
        if cond == "NC":
            r["replication_vs_D_MIX"] = replication(L[s], Ld["D_MIX"], lambda k: (k[0], dmap.get(k[1]), k[2]))
        out[cond] = r
    json.dump(out, open(FC / "results/XA_summary.json", "w"), indent=1, default=str)
    for c, r in out.items():
        m, a = r["methods"], r["anova"]
        print(f"== XA {c} n={r['n_cfg']} complete={r['complete']} C work {r['c_work']} cv_med {100 * r['rep_cv_median']:.2f}% "
              f"critical share {dict((k, round(v, 2)) for k, v in r['critical_job_share'].items())}")
        for k, v in m.items():
            print(f"   {k:24s} {'/'.join(v['cfg']):34s} {v['makespan']:.3f}s impr {100 * v['improvement_vs_baseline']:5.1f}% gap {100 * v['gap_to_joint']:4.1f}% "
                  f"[{100 * v['boot_gap_ci95'][0]:.1f},{100 * v['boot_gap_ci95'][1]:.1f}] crit {v['critical_job']}")
        for t, v in a.items():
            if t != "_resid":
                print(f"   anova {t:14s} {100 * v['share_of_explained']:5.1f}% (noise {100 * v['noise_expected_share']:.2f}%) p={v['p']:.2g}")
        print("   crypto terms", f"{100 * r['crypto_terms_share']:.1f}% (noise {100 * r['crypto_terms_noise']:.2f}%)", "distinct cond. best", r["n_distinct_conditional_best"])
        print("   C throughput GiB/s", {k: round(v, 2) for k, v in r["c_throughput_gib_s"].items()}, "rq6", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r["rq6"].items()})
        if r.get("replication_vs_D_MIX"):
            print("   replication vs D-MIX", r["replication_vs_D_MIX"])


def xb():
    L, J = load(FC / "raw/XB.jsonl", ["app", "os"], "XB_")
    La, _ = load(EXP / "raw/A.jsonl", ["app", "os"], "")
    Ld, _ = load(EXP / "raw/D.jsonl", ["app", "crypto", "os"], "D_MEM")
    inv = {v: k for k, v in A_APP.items()}
    dinv = {v: k for k, v in D_APP.items()}
    out = {}
    for s in sorted(L):
        layers = [("app", fc.XB_BUILDS), ("os", fc.XB_OS[s])]
        base = ("gcc13_L1_cfg00", "part2")
        f, ev, an, js, r = common(L[s], J[s], layers, base)
        r["complete"] = r["n_cfg"] == len(fc.XB_BUILDS) * len(fc.XB_OS[s]) and all(len(v) >= 3 for v in L[s].values())
        r["best_os_per_build"] = {b: min(fc.XB_OS[s], key=lambda o: f[(b, o)]) for b in fc.XB_BUILDS}
        r["best_build_per_os"] = {o: min(fc.XB_BUILDS, key=lambda b: f[(b, o)]) for o in fc.XB_OS[s]}
        r["best_per_build"] = {b: f[(b, r["best_os_per_build"][b])] for b in fc.XB_BUILDS}
        j = min(f.values())
        sa = "icx_mask"  # best standalone build (B screen, every condition)
        r["standalone_selection"] = {"build": sa, "os": r["best_os_per_build"][sa], "makespan": r["best_per_build"][sa],
                                     "gap_to_joint": r["best_per_build"][sa] / j - 1}
        r["slh"] = {"best": r["best_per_build"]["icx_slh"], "gap_to_joint": r["best_per_build"]["icx_slh"] / j - 1,
                    "vs_best_mask": r["best_per_build"]["icx_slh"] / min(r["best_per_build"][b] for b in ("icx_mask", "gcc13_L1_cfg15")) - 1,
                    "rank_per_os": {o: sorted(fc.XB_BUILDS, key=lambda b: f[(b, o)]).index("icx_slh") + 1 for o in fc.XB_OS[s]}}
        r["gcc_vs_icx_best_os"] = {"mask": [r["best_os_per_build"]["gcc13_L1_cfg15"], r["best_os_per_build"]["icx_mask"]],
                                   "lfence": [r["best_os_per_build"]["gcc13_L1_cfg00"], r["best_os_per_build"]["icx_lfence"]]}
        # bootstrap CI of the standalone-selection gap (same resampling as factorial.evaluate)
        rng = np.random.default_rng(0)
        g = []
        for _ in range(2000):
            fb = {c: float(np.mean(rng.choice(v, len(v)))) for c, v in L[s].items()}
            g.append(min(fb[(sa, o)] for o in fc.XB_OS[s]) / min(fb.values()) - 1)
        r["standalone_selection"]["gap_ci95"] = [float(np.percentile(g, 2.5)), float(np.percentile(g, 97.5))]
        if s in ("XB_CMP", "XB_DOM"):
            r["replication_vs_A"] = replication(L[s], La[s[3:]], lambda k: (inv.get(k[0]), k[1]))
        if s == "XB_MEM":
            r["replication_vs_D_MEM"] = replication(L[s], Ld["D_MEM"], lambda k: (dinv.get(k[0]), "ossl@16384", k[1]))
        out[s] = r
    json.dump(out, open(FC / "results/XB_summary.json", "w"), indent=1, default=str)
    for s, r in out.items():
        print(f"== {s} n={r['n_cfg']} complete={r['complete']} cv_med {100 * r['rep_cv_median']:.2f}% critical share "
              f"{dict((k, round(v, 2)) for k, v in r['critical_job_share'].items())}")
        for b in fc.XB_BUILDS:
            print(f"   {b:16s} best {r['best_per_build'][b]:.3f}s with {r['best_os_per_build'][b]}")
        print("   joint", r["methods"]["joint"]["cfg"], f"{r['methods']['joint']['makespan']:.3f}", "standalone-selection",
              r["standalone_selection"], "\n   slh", r["slh"], "\n   gcc vs icx best OS", r["gcc_vs_icx_best_os"])
        for t, v in r["anova"].items():
            if t != "_resid":
                print(f"   anova {t:8s} {100 * v['share_of_explained']:5.1f}% (noise {100 * v['noise_expected_share']:.2f}%) p={v['p']:.2g}")
        for k in ("replication_vs_A", "replication_vs_D_MEM"):
            if r.get(k):
                print("  ", k, r[k])


if __name__ == "__main__":
    for x in sys.argv[1:] or ["XA", "XB"]:
        {"XA": xa, "XB": xb}[x]()
