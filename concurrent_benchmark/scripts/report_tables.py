#!/usr/bin/env python3
"""Markdown tables for EXPERIMENT_REPORT.md from processed/raw optimization data (no hand-typed numbers)."""
import glob, json, pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
P = ROOT / "results/processed"
runs = pd.read_csv(P / "opt_runs.csv")
osum = json.load(open(P / "opt_oracle_summary.json"))
best = osum["best"]["makespan"]
cf = ROOT / "results/raw/opt_ookay/confirm.jsonl"
conf = {j["key"]: j for j in map(json.loads, open(cf))} if cf.exists() else {}
cbest = min((j["summary"]["makespan"] for j in conf.values()), default=None)

def invalid(run):
    f = ROOT / "results/raw/opt_ookay/runs" / run / "decisions.jsonl"
    if not f.exists():
        return ""
    o = [json.loads(l).get("outcome") for l in open(f)]
    return sum(1 for x in o if isinstance(x, dict) and "error" in x)

print("| run | LLM | evals used | diagnostics | selected | oracle gap % | confirmed median (s) | confirmed gap % | first eval within 2% | tokens | cost USD | pred. MAPE % | rejected proposals |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in runs.itertuples():
    c = conf.get(r.selected, {}).get("summary", {})
    cm = c.get("makespan")
    llm = r.llm if isinstance(r.llm, str) else ""
    fw = "" if pd.isna(r.first_within_2pct) else int(r.first_within_2pct)
    print(f"| {r.run} | {llm.split(':')[-1]} | {r.used} | {r.diagnostics} | {r.selected} | {r.gap_pct:.1f} | "
          f"{'' if cm is None else f'{cm:.3f}'} | {'' if cm is None else f'{(cm / cbest - 1) * 100:.1f}'} | {fw} | "
          f"{r.tokens or ''} | {f'{r.cost_usd:.2f}' if r.cost_usd else ''} | "
          f"{'' if pd.isna(r.pred_mape_pct) else f'{r.pred_mape_pct:.1f}'} | {invalid(r.run)} |")
if conf:
    print("\n| config | selected by | confirmed median (s) | range (s) | gap to best confirmed % |")
    print("|---|---|---|---|---|")
    for k, j in sorted(conf.items(), key=lambda kv: kv[1]["summary"]["makespan"]):
        s = j["summary"]
        print(f"| {k} | {', '.join(j['selected_by'])} | {s['makespan']:.3f} | {min(s['makespans']):.3f}–{max(s['makespans']):.3f} | {(s['makespan'] / cbest - 1) * 100:.1f} |")

# anytime: incumbent oracle gap (%) at selected budgets, per run and family median
cur = pd.read_csv(P / "opt_curves.csv")
fam = lambda m: {"crosslayer": "cross-layer LLM", "generic": "generic LLM"}.get(m, "conventional")
B = [2, 4, 8, 12, 24]
rows = []
for rn, d in cur.groupby("run"):
    g = (d.set_index("n").inc_oracle / best - 1) * 100
    rows.append(dict(run=rn, family=fam(d.method.iloc[0]), **{f"n={b}": g[g.index <= b].iloc[-1] for b in B}))
a = pd.DataFrame(rows)
print("\n| family | runs | " + " | ".join(f"median gap % at {b} evals" for b in B) + " |")
print("|---|---|" + "---|" * len(B))
for f, d in a.groupby("family"):
    print(f"| {f} | {len(d)} | " + " | ".join(f"{d[f'n={b}'].median():.1f}" for b in B) + " |")
a.to_csv(P / "opt_anytime.csv", index=False)

# RQ6: per model x mode
print()
L = runs[runs.llm.apply(lambda x: isinstance(x, str))].copy()
L["model"] = L.llm.str.split(":").str[-1]
for (m, mode), d in L.groupby(["model", "method"]):
    lat = []
    for rn in d.run:
        lat += [x["llm_wall"] for x in map(json.loads, open(ROOT / "results/raw/opt_ookay/runs" / rn / "decisions.jsonl")) if "llm_wall" in x]
    sel = ", ".join(f"{s} ({g:.1f}%)" for s, g in zip(d.selected, d.gap_pct))
    cost = f"${d.cost_usd.mean():.2f}" if d.cost_usd.sum() else "n/a"
    print(f"| {m} {mode} | {len(d)} | {sel} | {d.first_within_2pct.median():g} | {d.tokens.mean() / 1e3:.0f} k | {cost} | {pd.Series(lat).median():.0f} s |")
