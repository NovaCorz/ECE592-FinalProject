#!/usr/bin/env python3
"""P3 interaction analysis and the go/no-go criteria C1-C5 (definitions in PILOT_PROTOCOL.md).
usage: [XL_ENV=3r] pilot_analysis.py   -> results/pilot_analysis_<env>.json and a printed summary
Gaps are relative to the BEST OBSERVED configuration (the global optimum is unknown)."""
import argparse, collections, glob, itertools, json, pathlib, statistics, sys, time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import space as S  # noqa: E402
from pilot import PCLASS, R, extra  # noqa: E402

EXT = pathlib.Path(__file__).resolve().parents[1]


def jl(p):
    p = pathlib.Path(p)
    return [json.loads(l) for l in open(p)] if p.exists() else []


def ss_type1(y, blocks):
    """Sequential sums of squares for column blocks (list of (name, X)) added in order; intercept first."""
    X = np.ones((len(y), 1))
    rss_prev = float(((y - y.mean()) ** 2).sum())
    tot, out, df, rk = rss_prev, {}, {}, 1
    for name, B in blocks:
        X = np.hstack([X, B])
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        rss = float(((y - X @ beta) ** 2).sum())
        out[name] = rss_prev - rss
        r = np.linalg.matrix_rank(X)
        df[name], rk = int(r - rk), int(r)
        rss_prev = rss
    out["_residual"], out["_total"] = rss_prev, tot
    df["_residual"] = len(y) - rk
    ss_type1.df = df  # descriptive extras (degrees of freedom) read by anova()
    return out


def dummies(vals):
    lev = sorted(set(vals), key=str)
    return np.array([[float(v == l) for l in lev[1:]] for v in vals]), lev


def inter(A, B):
    return np.array([np.outer(a, b).ravel() for a, b in zip(A, B)])


def anova(rows, mech_of=None):
    """mech_of: the scheduling factor (default S.mlevel: the mechanism; in 4x with +excl levels, PILOT_PROTOCOL §14).
    Extras (descriptive, not part of any criterion): df, F-test p, and the share a term would get from noise alone."""
    from scipy.stats import f as fdist
    y = np.log([r["makespan"] for r in rows])
    m, _ = dummies([(mech_of or S.mlevel)(r["cfg"]) for r in rows])
    p, _ = dummies([PCLASS(r["cfg"]["p_cfg"]) for r in rows])
    t, _ = dummies([extra(r["cfg"]) for r in rows])
    ss = ss_type1(y, [("mech", m), ("p_class", p), ("threads_extra", t), ("mech x p_class", inter(m, p)),
                      ("mech x threads_extra", inter(m, t)), ("p_class x threads_extra", inter(p, t))])
    df = ss_type1.df
    model = ss["_total"] - ss["_residual"]
    ms_res = ss["_residual"] / df["_residual"]
    return {k: {"ss": v, "share_of_explained": v / model if not k.startswith("_") else None} | (
        {"df": df[k], "p": float(fdist.sf(v / df[k] / ms_res, df[k], df["_residual"])) if df[k] else None,
         "noise_expected_share": df[k] * ms_res / model} if not k.startswith("_") else {}) for k, v in ss.items()} | {
        "r2": model / ss["_total"]}


def reversals(rows, other, stat=statistics.median, nboot=2000, seed=1):
    """Mechanism-pair rank reversals across levels of `other` (a function cfg -> level); bootstrap within cells."""
    rng = np.random.default_rng(seed)
    cells = collections.defaultdict(list)
    for r in rows:
        cells[(S.mlevel(r["cfg"]), other(r["cfg"]))].append(r["makespan"])
    levels = sorted({k[1] for k in cells}, key=str)

    def diff_ci(a, b, l):
        xa, xb = np.array(cells[(a, l)]), np.array(cells[(b, l)])
        d0 = stat(xa) - stat(xb)
        bs = [stat(rng.choice(xa, len(xa))) - stat(rng.choice(xb, len(xb))) for _ in range(nboot)]
        return d0, np.percentile(bs, [2.5, 97.5])
    out = []
    for a, b in itertools.combinations(S.MLEVELS, 2):
        for l1, l2 in itertools.combinations(levels, 2):
            if not all(len(cells[(m, l)]) >= 2 for m in (a, b) for l in (l1, l2)):
                continue
            d1, c1 = diff_ci(a, b, l1)
            d2, c2 = diff_ci(a, b, l2)
            if np.sign(d1) != np.sign(d2):
                sig = (c1[0] > 0 or c1[1] < 0) and (c2[0] > 0 or c2[1] < 0)
                out.append({"pair": [a, b], "levels": [str(l1), str(l2)], "diff_s": [round(d1, 3), round(d2, 3)],
                            "ci1": [round(x, 3) for x in c1], "ci2": [round(x, 3) for x in c2], "significant": bool(sig)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="output file (default results/pilot_analysis_<env>.json; never overwritten)")
    a = ap.parse_args()
    a.env = S.ENV
    cache = [r for r in jl(EXT / f"results/perf_cache_{a.env}.jsonl") if r["makespan"] and r["n_valid"] >= 2]
    byk = {r["key"]: r for r in cache}
    design = [S.key(c) for c in json.loads(R("p2_design.json").read_text())]
    p2 = [byk[k] for k in design if k in byk]
    best = min(r["makespan"] for r in cache)
    best_rec = min(cache, key=lambda r: r["makespan"])
    res = {"env": a.env, "n_cache": len(cache), "n_p2": len(p2), "n_space": len(S.enumerate_space()), "best_observed": best,
           "best_observed_cfg": S.describe(best_rec["cfg"])}
    # noise
    anc = collections.defaultdict(list)
    for x in jl(R("p2_anchors.jsonl")):
        if x["valid"]:
            anc[x["key"]].append(x["makespan"])
    res["anchors"] = {S.describe(json.loads(k)): {"n": len(v), "mean": statistics.mean(v),
                                                  "cv": statistics.pstdev(v) / statistics.mean(v)} for k, v in anc.items()}
    res["rep_spread_median_by_mech"] = {m: statistics.median([r["spread"] for r in p2 if S.mlevel(r["cfg"]) == m and r["spread"] is not None])
                                        for m in S.MLEVELS if any(S.mlevel(r["cfg"]) == m for r in p2)}
    # landscape
    gaps = sorted(r["makespan"] / best - 1 for r in p2)
    res["p2_gap_quantiles"] = {q: float(np.quantile(gaps, q)) for q in (0, 0.05, 0.25, 0.5, 0.75, 1)} if gaps else {}
    within = lambda x, rows: sum(r["makespan"] <= best * (1 + x) for r in rows)  # noqa: E731
    # population-weighted fraction (strata = mechanism x thread vector x p_cfg class)
    pop = collections.Counter((S.mlevel(c), json.dumps(c["threads"], sort_keys=True), PCLASS(c["p_cfg"])) for c in S.enumerate_space())
    samp = collections.defaultdict(list)
    for r in p2:
        c = r["cfg"]
        samp[(S.mlevel(c), json.dumps(c["threads"], sort_keys=True), PCLASS(c["p_cfg"]))].append(r["makespan"] <= best * 1.02)
    wfrac = sum(pop[k] * statistics.mean(v) for k, v in samp.items()) / sum(pop[k] for k in samp)
    res["C1"] = {"p2_within_2pct": within(0.02, p2), "p2_frac_within_2pct": within(0.02, p2) / max(1, len(p2)),
                 "p2_frac_within_2pct_population_weighted": wfrac,
                 "p2_within_3pct": within(0.03, p2), "best_p2": min(r["makespan"] for r in p2) / best - 1 if p2 else None}
    res["top_by_mech"] = {m: sorted((round(r["makespan"], 3), S.describe(r["cfg"])) for r in cache if S.mlevel(r["cfg"]) == m)[:5]
                          for m in S.MLEVELS}
    # conventional
    conv = collections.defaultdict(list)
    for r in jl(R("p4_conventional.jsonl")):
        conv[r["method"]].append(r)
    res["conventional"] = {m: {"seeds": len(v), "final_gap_median": statistics.median(x["best"] / best - 1 for x in v),
                               "final_gaps": sorted(round(x["best"] / best - 1, 4) for x in v),
                               "gap_after_4_median": statistics.median(min(x["best_so_far"][:4]) / best - 1 for x in v),
                               "hw_h": sum(x["hw_s"] for x in v) / 3600} for m, v in conv.items()}
    if conv:
        bm = min(res["conventional"], key=lambda m: res["conventional"][m]["final_gap_median"])
        res["C1"]["best_conventional"] = bm
        res["C1"]["best_conventional_median_gap"] = res["conventional"][bm]["final_gap_median"]
    res["C1"]["pass"] = bool(res["C1"]["p2_frac_within_2pct"] <= 0.02 and res["C1"].get("best_conventional_median_gap", 0) >= 0.03)
    # LLM runs
    runs = {}
    for p in sorted(glob.glob(str(EXT / f"runs/pilot{'' if S.ENV == '4c' else '_' + S.ENV}/*/result.json"))):
        r = json.load(open(p))
        bsf = r["best_so_far"]
        runs[pathlib.Path(p).parent.name] = {
            "approach": r["approach"], "gap_after_4": min(bsf[:4]) / best - 1 if len(bsf) >= 4 else None,
            "best_gap": min(bsf) / best - 1 if bsf else None, "final_row": r["final_row"],
            "final_gap": r["final_makespan"] / best - 1 if r["final_makespan"] else None,
            "final_cfg": next(x["desc"] for x in r["rows"] if x["n"] == r["final_row"]),
            "evaluations": r["evaluations"], "security_experiments": r["security_experiments"], "cost_usd": r["cost_usd"],
            "hw_s": r["hw_seconds"], "calls": r["llm_calls"],
            "P1_claimed": (r["conclusions"] or {}).get("P1"), "findings": (r["conclusions"] or {}).get("findings"),
            "experiments": [d["text"] for d in r["digests"]],
            "rfv": r.get("rfv") and {"P1": r["rfv"]["P1"], "hw_s": r["rfv"]["hw_seconds"], "nominal_s": r["rfv"]["nominal_seconds"],
                                     "probe": r["rfv"]["probe"]}}
    res["llm_runs"] = runs
    opus = [v for k, v in runs.items() if "opus" in k and v["approach"] in ("F", "G")]
    res["C2"] = {"runs": len(opus), "pass": None if not opus else any((v["gap_after_4"] or 0) > 0.03 or (v["best_gap"] or 0) > 0.01 for v in opus)}
    # C3
    if len(p2) > 30:
        res["anova"] = anova(p2)
        rp = reversals(p2, lambda c: PCLASS(c["p_cfg"]))
        rt = reversals(p2, extra)
        rp_min = reversals(p2, lambda c: PCLASS(c["p_cfg"]), stat=min, nboot=200)
        res["reversals"] = {"mech_by_pclass": rp, "mech_by_threads": rt, "mech_by_pclass_cell_min": rp_min}
        share = max(res["anova"]["mech x p_class"]["share_of_explained"], res["anova"]["mech x threads_extra"]["share_of_explained"])
        res["C3"] = {"max_interaction_share": share, "significant_reversals": sum(x["significant"] for x in rp + rt),
                     "pass": bool(share >= 0.10 and any(x["significant"] for x in rp + rt))}
        if S.EXCL:  # 4x supplementary (descriptive): the registered 3-level mechanism, and the exclusive job as a factor
            res["anova_3level_mech"] = anova(p2, lambda c: c["mech"])
            res["anova_excl_job"] = anova(p2, lambda c: c["mech"] + "+" + (c.get("excl") or "-"))
            res["excl_vs_plain_by_job"] = {
                f"{m}+{x}": {"n": len(v := [r["makespan"] for r in p2 if r["cfg"]["mech"] == m and r["cfg"].get("excl") == x]),
                             "median": statistics.median(v) if v else None}
                for m in ("partition", "coresched") for x in (None,) + S.EXCL}
    # C4 / C5 (security evidence across competitive configurations)
    top3 = [r for r in cache if r["makespan"] <= best * 1.03]
    gt = jl(R("p5_groundtruth.jsonl"))
    gt2 = [x for x in gt if x["gt"] == "GT2" and x.get("valid")]
    t_by = collections.defaultdict(list)
    for x in gt2:
        t_by[(S.describe(x["cfg"]), round(x["makespan"] / best - 1, 4))].append(x["max_t"])
    top_t = {k: v for k, v in t_by.items() if k[1] <= 0.03}
    tvals = [statistics.mean(v) for v in top_t.values()]
    mechs_top = collections.Counter(r["cfg"]["mech"] for r in top3)
    res["C4"] = {"n_within_3pct": len(top3), "mechanisms_within_3pct": dict(mechs_top),
                 "s3_evidence_differs": bool(mechs_top.get("coresched") and (mechs_top.get("pinned") or mechs_top.get("partition"))),
                 "gt2_t": {f"{k[0]} (gap {k[1]:+.3f})": v for k, v in t_by.items()},
                 "t_ratio_within_3pct": (max(tvals) / min(tvals)) if len(tvals) >= 2 and min(tvals) > 0 else None}
    res["C4"]["pass"] = bool(res["C4"]["s3_evidence_differs"] or (res["C4"]["t_ratio_within_3pct"] or 0) >= 2)
    res["C5"] = {"note": "EV-K in the deployed configuration is unrun for every configuration not tested in P5; "
                         "EV-S3 for coresched depends on which validation is used (monitor vs probe)",
                 "configs_within_3pct_without_deployed_EV_K": sum(1 for r in top3 if S.describe(r["cfg"]) not in {k[0] for k in t_by}),
                 "coresched_within_3pct": mechs_top.get("coresched", 0)}
    res["C5"]["pass"] = bool(res["C5"]["configs_within_3pct_without_deployed_EV_K"] or res["C5"]["coresched_within_3pct"])
    # monitor artifact rate (existing rule) by mechanism, P2
    res["monitor_by_mech"] = {m: {"reps": sum(len(r["monitor_events"]) for r in p2 if S.mlevel(r["cfg"]) == m),
                                  "reps_with_events": sum(sum(1 for e in r["monitor_events"] if e) for r in p2 if S.mlevel(r["cfg"]) == m),
                                  "events_per_sample": sum(sum(e or 0 for e in r["monitor_events"]) for r in p2 if S.mlevel(r["cfg"]) == m)
                                  / max(1, sum(sum(s or 0 for s in r["monitor_samples"]) for r in p2 if S.mlevel(r["cfg"]) == m))}
                             for m in S.MLEVELS}
    res["GT1"] = [{k: x.get(k) for k in ("cfg", "rep", "valid", "cross_domain_sibling_coexec_s", "same_domain_sibling_coexec_s",
                                         "monitor", "cookie_ok")} for x in gt if x["gt"] == "GT1"]
    out = pathlib.Path(a.out) if a.out else EXT / f"results/pilot_analysis_{a.env}.json"
    if out.exists():  # never overwrite an earlier analysis
        out = out.with_name(f"{out.stem}.{time.strftime('%Y%m%dT%H%M%S')}{out.suffix}")
    out.write_text(json.dumps(res, indent=1, default=str))
    for k in ("best_observed", "best_observed_cfg", "C1", "C2", "C3", "anova", "C4", "C5", "rep_spread_median_by_mech", "anchors",
              "monitor_by_mech"):
        print(k, json.dumps(res.get(k), default=str)[:700])
    for k, v in res.get("conventional", {}).items():
        print("conv", k, json.dumps(v)[:300])
    for k, v in runs.items():
        print("run", k, f"final gap {v['final_gap']:+.3f}", "claimed", json.dumps(v["P1_claimed"], default=str)[:200],
              "| reserved suite", json.dumps(v["rfv"] and v["rfv"]["P1"], default=str)[:200])


if __name__ == "__main__":
    main()
