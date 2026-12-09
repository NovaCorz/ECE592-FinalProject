#!/usr/bin/env python3
"""Experiment 3 audit over every raw campaign on disk: trials, planned-policy violations, affinity read-back
failures and (where the runtime monitor existed, i.e. from 2026-11-28 on) runtime monitor counts.
Writes results/processed/isolation_audit.{csv,md}."""
import glob, json, pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
rows = []


def add(campaign, rec):
    iso = rec.get("isolation")
    rows.append(dict(campaign=campaign, status=rec.get("status"), policy=rec.get("policy"),
                     planned_violations=len(rec.get("violations") or []),
                     affinity_readback_ok=rec.get("affinity_ok"), monitored=iso is not None,
                     samples=(iso or {}).get("samples", 0), threads=(iso or {}).get("threads_seen", 0),
                     mon_affinity=(iso or {}).get("n_affinity_violations", 0), mon_cpu=(iso or {}).get("n_cpu_violations", 0),
                     mon_cross=(iso or {}).get("n_cross_domain", 0), fault_injection="escape" in json.dumps(rec.get("trial", rec.get("tasks", "")))))


for f in glob.glob(str(ROOT / "results/raw/**/*.jsonl"), recursive=True):
    camp = str(pathlib.Path(f).relative_to(ROOT / "results/raw"))
    if any(x in camp for x in ("INVALID", "haunted", "calib_genoa/", "calib_turin/")) or camp.endswith("summary.jsonl"):
        continue
    for l in open(f):
        try:
            r = json.loads(l)
        except json.JSONDecodeError:
            continue
        if "mapping" in r:                      # full worker trial record
            add(camp, r)
        elif isinstance(r.get("summary"), dict) and "reps" in r["summary"]:   # oracle/evaluation/confirm summaries
            for rep in r["summary"]["reps"]:
                iso = rep.get("isolation") or {}
                rows.append(dict(campaign=camp, status="ok" if rep.get("valid") else "invalid", policy="smt",
                                 planned_violations=len(rep.get("violations") or []), affinity_readback_ok=rep.get("valid"),
                                 monitored=bool(iso), samples=iso.get("samples", 0), threads=iso.get("threads_seen", 0),
                                 mon_affinity=iso.get("n_affinity_violations", 0), mon_cpu=iso.get("n_cpu_violations", 0),
                                 mon_cross=iso.get("n_cross_domain", 0), fault_injection=False))
df = pd.DataFrame(rows)
df["family"] = df.campaign.str.split("/").str[0]
g = df.groupby("family").agg(trials=("status", "size"), rejected=("status", lambda s: (s == "rejected").sum()),
                              planned_violations=("planned_violations", "sum"),
                              readback_failures=("affinity_readback_ok", lambda s: int((s == False).sum())),
                              monitored_trials=("monitored", "sum"), monitor_samples=("samples", "sum"),
                              threads=("threads", "sum"), monitor_affinity=("mon_affinity", "sum"),
                              monitor_cross_domain=("mon_cross", "sum")).reset_index()
df.to_csv(ROOT / "results/processed/isolation_audit_trials.csv", index=False)
g.to_csv(ROOT / "results/processed/isolation_audit.csv", index=False)
with open(ROOT / "results/processed/isolation_audit.md", "w") as f:
    f.write("| campaign family | trial records | rejected before launch | planned-policy violations | affinity read-back failures | monitored trials | monitor samples | threads observed | monitor affinity violations | monitor cross-domain co-running |\n")
    f.write("|---|---|---|---|---|---|---|---|---|---|\n")
    for r in g.itertuples():
        f.write(f"| {r.family} | {r.trials} | {r.rejected} | {r.planned_violations} | {r.readback_failures} | {r.monitored_trials} | "
                f"{r.monitor_samples} | {r.threads} | {r.monitor_affinity} | {r.monitor_cross_domain} |\n")
print(open(ROOT / "results/processed/isolation_audit.md").read())
