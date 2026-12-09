#!/usr/bin/env python3
"""Phase A analysis: placement x mitigation interaction for protected app P.

usage: analyze_feas.py OUT_PREFIX results.jsonl [results.jsonl ...]
Writes OUT_PREFIX_cells.csv, OUT_PREFIX_interactions.csv, prints a summary.
Placement effect  D(cfg) = T(pack) - T(spread)              (seconds, lower T better)
Additive interaction I(a,b) = D(a) - D(b)
Multiplicative: Dlog(cfg) = log T(pack) - log T(spread);  Ilog(a,b) = Dlog(a) - Dlog(b)
95% CIs: percentile bootstrap (resampling repetitions within each cell independently).
"""
import json, sys
import numpy as np, pandas as pd

rng = np.random.default_rng(0)
B = 4000


def load(paths):
    rows, bad = [], []
    for path in paths:
        host = None
        for line in open(path):
            r = json.loads(line)
            if "header" in r:
                host = r["topology"]["model"]; continue
            if "fatal" in r:
                bad.append((path, r["fatal"])); continue
            cell = r["trial"].get("cell")
            if not cell:
                continue
            valid = r["status"] == "ok" and r["all_ok"] and r["affinity_ok"] and not r["violations"]
            if not valid:
                bad.append((r["id"], r["status"], r.get("violations")))
            p = [i for i in r["instances"]["P"] if not i.get("killed")]
            if not p:
                continue
            c = {k.split(":")[0]: v.get("value") for k, v in p[0]["counters"].items()}
            x = [i for i in r["instances"].get("X", []) if not i.get("killed")
                 and i["start"] >= p[0]["start"] and i["end"] <= p[0]["end"]]
            rows.append(dict(cpu=host, valid=valid, t=p[0]["elapsed"], **cell,
                             ipc=(c.get("instructions") or 0) / (c.get("cycles") or np.nan),
                             mpki=1000 * (c.get("cache-misses") or 0) / (c.get("instructions") or np.nan),
                             ghz=(c.get("cycles") or np.nan) / ((c.get("task-clock") or np.nan) * 1e6),
                             x_full_overlap=len(x), x_mean=np.mean([i["elapsed"] for i in x]) if x else np.nan,
                             load=float(r["loadavg_start"].split()[0])))
    return pd.DataFrame(rows), bad


def boot_median(v):
    v = np.asarray(v)
    return np.median(rng.choice(v, (B, len(v))), axis=1)


def main():
    out, paths = sys.argv[1], sys.argv[2:]
    df, bad = load(paths)
    print(f"{len(df)} P measurements; invalid trials: {len(bad)}")
    for b in bad[:10]:
        print("  INVALID", b)
    df = df[df.valid]
    df["partner"] = df.partner.fillna("none")
    cells = df.groupby(["cpu", "var", "cfg", "partner", "place"]).agg(
        n=("t", "size"), T_med=("t", "median"), T_iqr=("t", lambda s: s.quantile(.75) - s.quantile(.25)),
        ipc=("ipc", "median"), mpki=("mpki", "median"), ghz=("ghz", "median"),
        x_mean=("x_mean", "median"), load=("load", "median")).reset_index()
    cells.to_csv(f"{out}_cells.csv", index=False)
    pd.set_option("display.width", 200)
    print(cells.to_string(index=False, float_format=lambda f: f"{f:.4g}"))
    inter = []
    for (cpu, var, partner), g in df[df.partner != "none"].groupby(["cpu", "var", "partner"]):
        D, Dl = {}, {}
        for cfg, gc in g.groupby("cfg"):
            pk, sp = gc[gc.place == "pack"].t.values, gc[gc.place == "spread"].t.values
            bp, bs = boot_median(pk), boot_median(sp)
            D[cfg], Dl[cfg] = bp - bs, np.log(bp) - np.log(bs)
            inter.append(dict(cpu=cpu, var=var, partner=partner, kind="place_effect", a=cfg, b=None,
                              add=np.median(D[cfg]), add_lo=np.percentile(D[cfg], 2.5), add_hi=np.percentile(D[cfg], 97.5),
                              log=np.median(Dl[cfg]), log_lo=np.percentile(Dl[cfg], 2.5), log_hi=np.percentile(Dl[cfg], 97.5)))
        cfgs = sorted(D)
        for i, a in enumerate(cfgs):
            for b in cfgs[i + 1:]:
                I, Il = D[a] - D[b], Dl[a] - Dl[b]
                inter.append(dict(cpu=cpu, var=var, partner=partner, kind="interaction", a=a, b=b,
                                  add=np.median(I), add_lo=np.percentile(I, 2.5), add_hi=np.percentile(I, 97.5),
                                  log=np.median(Il), log_lo=np.percentile(Il, 2.5), log_hi=np.percentile(Il, 97.5)))
    it = pd.DataFrame(inter)
    it.to_csv(f"{out}_interactions.csv", index=False)
    print(it.to_string(index=False, float_format=lambda f: f"{f:+.4f}"))


if __name__ == "__main__":
    main()
