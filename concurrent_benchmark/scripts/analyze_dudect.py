#!/usr/bin/env python3
"""Experiment 2 analysis (pre-registered decision rule). Writes results/processed/dudect_*.{csv,md,json}."""
import json, pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
R = ROOT / "results/raw/dudect_ookay"
P = ROOT / "results/processed"
rows = []
for l in open(R / "raw.jsonl"):
    r = json.loads(l)
    d = r.get("dudect") or {}
    iso = r.get("isolation") or {}
    rows.append(dict(condition=r["condition"], test=r["test"], run=r["run"], status=r.get("status"),
                     valid=bool(d) and r.get("status") == "ok" and r.get("all_ok") and not r.get("violations"),
                     measurements=d.get("measurements"), max_t=d.get("max_t"), raw_t=d.get("raw_t"),
                     max_tau=d.get("max_tau"), leakage=d.get("leakage_found"), mean0=d.get("mean0"), sd0=d.get("sd0"),
                     mean1=d.get("mean1"), sd1=d.get("sd1"), seconds=d.get("seconds"),
                     cpu=r.get("mapping", {}).get("C"), mapping=json.dumps(r.get("mapping")),
                     n_cross_domain=iso.get("n_cross_domain"), n_affinity_violations=iso.get("n_affinity_violations"),
                     monitor_samples=iso.get("samples")))
df = pd.DataFrame(rows).sort_values(["condition", "test", "run"])
df.to_csv(P / "dudect_runs.csv", index=False)


def verdict(g):
    v = g[g.valid]
    k = int(v.leakage.sum())
    n = len(v)
    lab = ("leakage detected" if k >= 2 else "inconclusive" if k == 1 else "no leakage detected") if n == 3 else f"incomplete ({n}/3 valid runs)"
    return pd.Series(dict(runs=n, detected=k, verdict=lab, max_abs_t=v.max_t.max(), median_max_t=v.max_t.median(),
                          measurements_median=v.measurements.median(),
                          cv_pct=100 * ((v.sd0 + v.sd1) / 2 / ((v.mean0 + v.mean1) / 2)).median(),
                          mean_ticks=((v.mean0 + v.mean1) / 2).median(),
                          monitor_cross_domain=int(g.n_cross_domain.fillna(0).sum()),
                          monitor_affinity=int(g.n_affinity_violations.fillna(0).sum())))


s = df.groupby(["condition", "test"]).apply(verdict).reset_index()
s.to_csv(P / "dudect_summary.csv", index=False)
with open(P / "dudect_summary.md", "w") as f:
    f.write("| condition | test | valid runs | runs detecting | verdict | max abs t (3 runs) | median max t | measurements/run (median) | mean time (TSC ticks) | CV % | monitor cross-domain / affinity |\n")
    f.write("|---|---|---|---|---|---|---|---|---|---|---|\n")
    for r in s.itertuples():
        f.write(f"| {r.condition} | {r.test} | {r.runs} | {r.detected} | {r.verdict} | {r.max_abs_t:.2f} | {r.median_max_t:.2f} | "
                f"{r.measurements_median:,.0f} | {r.mean_ticks:,.0f} | {r.cv_pct:.1f} | {r.monitor_cross_domain} / {r.monitor_affinity} |\n")
ex = R / "examples.json"
if ex.exists():
    e = json.load(open(ex))
    with open(P / "dudect_examples.md", "w") as f:
        f.write("| dudect example | expected | observed (120 s timeout) | agrees | last dudect line |\n|---|---|---|---|---|\n")
        for k, v in e.items():
            f.write(f"| {k} | {'leak' if v['expected_leak'] else 'no leak'} | {'leak' if v['observed_leak'] else 'no leak detected'} | "
                    f"{'yes' if v['agree'] else 'NO'} | `{v['last'][:110]}` |\n")
print(open(P / "dudect_summary.md").read())
