#!/usr/bin/env python3
"""Analyze the Ookay joint-optimization campaign.
usage: analyze_opt.py [RUNS_DIR] [ORACLE_JSONL]
Outputs results/processed/opt_*.csv|json and prints a summary.
A method's *selected* config = its best measured config. It is scored by the ORACLE's independent
measurement of that config (and later by the confirmation block), so a method is not credited for a
lucky noisy measurement of its own."""
import glob, json, pathlib, sys
import numpy as np, pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import problem

ROOT = pathlib.Path(__file__).resolve().parents[1]
RUNS = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results/raw/opt_ookay/runs"
ORC = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "results/raw/opt_ookay/oracle/oracle.jsonl"
OUT = ROOT / "results/processed"
PFX = "opt_" if problem.WORKLOAD == "W1" else f"{problem.WORKLOAD.lower()}_opt_"  # never overwrite W1 outputs


def load_oracle():
    rows = []
    for l in open(ORC):
        r = json.loads(l)
        s = r["summary"]
        rows.append(dict(key=r["key"], **r["cfg"], valid=s["valid"], makespan=s["makespan"],
                         spread=(max(s["makespans"]) - min(s["makespans"])) if s["makespans"] else np.nan,
                         **{f"job_{j}": np.median([x["jobs"].get(j, np.nan) for x in s["reps"]]) for j in problem.JOBS}))
    return pd.DataFrame(rows)


def oracle_analysis(o):
    v = o[o.valid]
    best = v.loc[v.makespan.idxmin()]
    ref = v[v.key == problem.key(problem.REFERENCE)].makespan.iloc[0]
    res = {"n": len(o), "invalid": int((~o.valid).sum()), "best": best[["key", "p_cfg", "aes", "place", "makespan"]].to_dict(),
           "reference_makespan": ref, "best_improvement_vs_ref": 1 - best.makespan / ref,
           "median_rep_spread_pct": float(np.nanmedian(v.spread / v.makespan) * 100)}
    # does the best p_cfg depend on placement? (aes fixed at its best)
    a = v[v.aes == best.aes]
    bp = a.loc[a.groupby("place").makespan.idxmin()][["place", "p_cfg", "makespan"]]
    res["best_pcfg_per_place"] = {int(r.place): int(r.p_cfg) for r in bp.itertuples()}
    bq = a.loc[a.groupby("p_cfg").makespan.idxmin()][["p_cfg", "place"]]
    res["best_place_per_pcfg"] = {int(r.p_cfg): int(r.place) for r in bq.itertuples()}
    # independent optimum: each layer optimized at the others' reference values, then combined
    R = problem.REFERENCE
    sp = v[(v.aes == R["aes"]) & (v.place == R["place"])].sort_values("makespan").iloc[0].p_cfg
    pl = v[(v.aes == R["aes"]) & (v.p_cfg == R["p_cfg"])].sort_values("makespan").iloc[0].place
    ae = v[(v.p_cfg == R["p_cfg"]) & (v.place == R["place"])].sort_values("makespan").iloc[0].aes
    comb = v[(v.p_cfg == sp) & (v.place == pl) & (v.aes == ae)].makespan.iloc[0]
    res["oracle_independent"] = {"p_cfg": int(sp), "place": int(pl), "aes": ae, "makespan": comb,
                                 "gap_to_joint_pct": (comb / best.makespan - 1) * 100}
    # sequential optima (exhaustive within each layer, oracle values)
    def seq(order):
        cur = dict(R)
        for L in order:
            col = {"spectre": "p_cfg", "aes": "aes", "place": "place"}[L]
            m = v
            for k, c in (("p_cfg", "p_cfg"), ("aes", "aes"), ("place", "place")):
                if k != col:
                    m = m[m[k] == cur[k]]
            cur[col] = m.sort_values("makespan").iloc[0][col]
        ms = v[(v.p_cfg == cur["p_cfg"]) & (v.place == cur["place"]) & (v.aes == cur["aes"])].makespan.iloc[0]
        return {"cfg": {k: (int(x) if k != "aes" else x) for k, x in cur.items()}, "makespan": ms,
                "gap_to_joint_pct": (ms / best.makespan - 1) * 100}
    res["oracle_seq_app_first"] = seq(["spectre", "aes", "place"])
    res["oracle_seq_sched_first"] = seq(["place", "aes", "spectre"])
    rank = v.makespan.rank()
    res["n_within_1pct"] = int((v.makespan <= best.makespan * 1.01).sum())
    res["n_within_5pct"] = int((v.makespan <= best.makespan * 1.05).sum())
    return res


def runs(o):
    orc = o.set_index("key").makespan
    best = o[o.valid].makespan.min()
    rows, curves = [], []
    for sfile in sorted(glob.glob(str(RUNS / "*/summary.json"))):
        s = json.load(open(sfile))
        rd = pathlib.Path(sfile).parent
        name = rd.name
        evs = [json.loads(l) for l in open(rd / "evaluations.jsonl")]
        hw = [e for e in evs if e["kind"] in ("eval", "diagnostic")]
        inc, inc_meas = None, np.inf
        for e in hw:
            if e["kind"] == "eval" and e["summary"]["valid"] and e["summary"]["makespan"] < inc_meas:
                inc_meas, inc = e["summary"]["makespan"], problem.key(e["cfg"])
            curves.append(dict(run=name, method=s["method"], llm=s.get("llm"), seed=s["seed"], n=e["n"],
                               kind=e["kind"], incumbent=inc, inc_measured=inc_meas,
                               inc_oracle=orc.get(inc, np.nan) if inc else np.nan))
        dec = rd / "decisions.jsonl"
        tok = cost = npred = 0; errs = []
        if dec.exists():
            D = [json.loads(l) for l in open(dec)]
            calls = [d for d in D if "usage" in d]
            tok = sum((d["usage"].get("input_tokens") or 0) + (d["usage"].get("output_tokens") or 0) for d in calls)
            cost = sum(d["usage"].get("cost_usd") or 0 for d in calls)
            outs = {d["n"]: d["outcome"] for d in D if "outcome" in d}
            for d in calls:
                dd = d.get("decision") or {}
                pred = dd.get("predicted_makespan") or dd.get("predicted_value") or (dd.get("prediction") or {}).get("makespan")
                out = outs.get(d["n_next"], {})
                if isinstance(pred, (int, float)) and out.get("makespan"):
                    errs.append(abs(pred - out["makespan"]) / out["makespan"] * 100)
        sel = problem.key(s["best"]["cfg"]) if s.get("best") else None
        n_diag = sum(e["kind"] == "diagnostic" for e in hw)
        rows.append(dict(run=name, method=s["method"], llm=s.get("llm"), seed=s["seed"], used=s["used"],
                         diagnostics=n_diag, hw_seconds=s["hw_seconds"], selected=sel,
                         sel_measured=s["best"]["makespan"] if s.get("best") else np.nan,
                         sel_oracle=orc.get(sel, np.nan), gap_pct=(orc.get(sel, np.nan) / best - 1) * 100,
                         first_within_2pct=next((c["n"] for c in curves if c["run"] == name and c["inc_oracle"] <= best * 1.02), None),
                         tokens=tok, cost_usd=cost, pred_mape_pct=np.mean(errs) if errs else np.nan, n_pred=len(errs)))
    return pd.DataFrame(rows), pd.DataFrame(curves)


if __name__ == "__main__":
    o = load_oracle()
    o.to_csv(OUT / f"{PFX}oracle.csv", index=False)
    oa = oracle_analysis(o) if o.valid.any() and len(o) == len(problem.space()) else {"partial": len(o)}
    json.dump(oa, open(OUT / f"{PFX}oracle_summary.json", "w"), indent=1, default=str)
    print(json.dumps(oa, indent=1, default=str))
    r, c = runs(o)
    r.to_csv(OUT / f"{PFX}runs.csv", index=False); c.to_csv(OUT / f"{PFX}curves.csv", index=False)
    pd.set_option("display.width", 220)
    if len(r):
        print(r.drop(columns=["hw_seconds"]).to_string(index=False, float_format=lambda f: f"{f:.3f}"))
