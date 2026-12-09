#!/usr/bin/env python3
"""Experiments 5 and 6: information-matched comparison tables (no hand-typed numbers).
Inputs: results/processed/{opt,w2_opt}_{runs,curves,oracle_summary}.* and the confirmation blocks.
Writes results/processed/infomatched_{runs.csv,conditions.csv,contrasts.csv,tables.md}."""
import json, pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
P = ROOT / "results/processed"
# pre-registered conditions (docs/PREREG_EXPERIMENTS_2026-11-28.md, Experiment 5)
COND = {"random": "black-box conventional", "greedy": "black-box conventional", "coordinate": "black-box conventional",
        "model_based": "black-box conventional", "independent": "layer-wise conventional",
        "seq_app_first": "layer-wise conventional", "seq_sched_first": "layer-wise conventional",
        "critical_path": "critical-path (per-job feedback + structure)",
        "model_perjob": "per-job model (per-job feedback + structure)",
        "blind": "LLM blind (makespan, no knowledge)", "mkonly": "LLM makespan-only (makespan + descriptions)",
        "generic": "LLM full (per-job feedback + descriptions)",
        "crosslayer": "LLM full + cross-layer hints (earlier condition)"}
ORDER = list(dict.fromkeys(COND.values()))
FEED = {"black-box conventional": ("makespan", "none"), "layer-wise conventional": ("makespan", "layer structure"),
        "critical-path (per-job feedback + structure)": ("makespan + per-job", "structural"),
        "per-job model (per-job feedback + structure)": ("makespan + per-job", "structural"),
        "LLM blind (makespan, no knowledge)": ("makespan", "none"),
        "LLM makespan-only (makespan + descriptions)": ("makespan", "prose descriptions"),
        "LLM full (per-job feedback + descriptions)": ("makespan + per-job", "prose descriptions"),
        "LLM full + cross-layer hints (earlier condition)": ("makespan + per-job + diagnostics", "descriptions + hints")}


def confirm_map(*files):
    m = {}
    for f in files:
        f = ROOT / f
        if f.exists():
            for l in open(f):
                j = json.loads(l)
                m[j["key"]] = j["summary"]
    return m


def load(pfx, conf_files):
    r = pd.read_csv(P / f"{pfx}runs.csv")
    cur = pd.read_csv(P / f"{pfx}curves.csv")
    best = json.load(open(P / f"{pfx}oracle_summary.json"))["best"]["makespan"]
    conf = confirm_map(*conf_files)
    cbest = min(s["makespan"] for s in conf.values()) if conf else np.nan
    r["condition"] = r.method.map(COND)
    r["model"] = r.llm.fillna("").str.split(":").str[-1]
    r["confirmed"] = r.selected.map(lambda k: conf.get(k, {}).get("makespan", np.nan))
    r["confirmed_gap_pct"] = (r.confirmed / cbest - 1) * 100
    for b in (4, 8, 12, 24):
        r[f"gap_at_{b}"] = [(cur[(cur.run == rn) & (cur.n <= b)].inc_oracle.iloc[-1] / best - 1) * 100 for rn in r.run]
    r["reached_2pct"] = r.first_within_2pct.notna()
    return r, best, cbest


def cond_table(r):
    rows = []
    for c in ORDER:
        d = r[r.condition == c]
        if not len(d):
            continue
        fw = d.first_within_2pct
        rows.append(dict(condition=c, feedback=FEED[c][0], knowledge=FEED[c][1], runs=len(d),
                         models=", ".join(sorted(set(m.replace("claude-", "") for m in d.model if m))),
                         gap_median=d.gap_pct.median(), gap_min=d.gap_pct.min(), gap_max=d.gap_pct.max(),
                         confirmed_gap_median=d.confirmed_gap_pct.median(),
                         runs_selected_within_2pct=int((d.gap_pct <= 2).sum()),
                         runs_reaching_2pct=int(d.reached_2pct.sum()),
                         first_2pct_median=fw.fillna(np.inf).median(),  # inf = never within 24
                         gap_at_4_median=d.gap_at_4.median(), gap_at_8_median=d.gap_at_8.median(),
                         gap_at_12_median=d.gap_at_12.median(),
                         tokens_mean=d.tokens.mean() if d.tokens.sum() else np.nan,
                         cost_usd_mean=d.cost_usd[d.cost_usd > 0].mean() if d.cost_usd.sum() else np.nan,  # Codex runs report no USD cost
                         pred_mape_median=d.pred_mape_pct.median()))
    return pd.DataFrame(rows)


def contrast(r, a, b, label, opus_only=True):
    A, B = r[r.method.isin(a)], r[r.method.isin(b)]
    if opus_only:
        A = A[(A.model == "") | A.model.str.contains("opus")]
        B = B[(B.model == "") | B.model.str.contains("opus")]
    f = lambda d: d.first_within_2pct.fillna(np.inf).median()
    return dict(contrast=label, A=", ".join(a), B=", ".join(b), n_A=len(A), n_B=len(B),
                gap_median_A=A.gap_pct.median(), gap_median_B=B.gap_pct.median(),
                first_2pct_median_A=f(A), first_2pct_median_B=f(B),
                gap_at_8_median_A=A.gap_at_8.median(), gap_at_8_median_B=B.gap_at_8.median(),
                reached_2pct_A=f"{int(A.reached_2pct.sum())}/{len(A)}", reached_2pct_B=f"{int(B.reached_2pct.sum())}/{len(B)}")


fmt = lambda x, p=1: "" if pd.isna(x) else ("never" if np.isinf(x) else f"{x:.{p}f}")
w1, best1, cb1 = load("opt_", ["results/raw/opt_ookay/confirm.jsonl", "results/raw/opt_ookay/confirm_v2.jsonl"])
w2, best2, cb2 = load("w2_opt_", ["results/raw/opt_ookay_w2/confirm.jsonl"])
w1["workload"], w2["workload"] = "W1", "W2"
pd.concat([w1, w2]).to_csv(P / "infomatched_runs.csv", index=False)
c1, c2 = cond_table(w1), cond_table(w2)
pd.concat([c1.assign(workload="W1"), c2.assign(workload="W2")]).to_csv(P / "infomatched_conditions.csv", index=False)
K = [contrast(w1, ["generic"], ["mkonly"], "feedback: per-job times (LLM full vs LLM makespan-only)"),
     contrast(w1, ["mkonly"], ["blind"], "knowledge: prose descriptions (LLM makespan-only vs LLM blind)"),
     contrast(w1, ["blind"], ["random", "greedy", "coordinate", "model_based"],
              "decision, no knowledge, makespan feedback (LLM blind vs black-box conventional)"),
     contrast(w1, ["generic"], ["critical_path", "model_perjob"],
              "decision, per-job feedback + knowledge (LLM full vs critical-path / per-job model)"),
     contrast(w1, ["critical_path", "model_perjob"], ["random", "greedy", "coordinate", "model_based"],
              "feedback+structure for conventional (critical-path/per-job vs black-box)"),
     contrast(w1, ["generic"], ["critical_path", "model_perjob"],
              "decision, as above but LLM full incl. Codex", opus_only=False)]
pd.DataFrame(K).to_csv(P / "infomatched_contrasts.csv", index=False)

with open(P / "infomatched_tables.md", "w") as f:
    for name, r, c, best, cb in (("W1", w1, c1, best1, cb1), ("W2", w2, c2, best2, cb2)):
        f.write(f"### {name}: per run (oracle best {best:.3f} s; best confirmed {fmt(cb, 3)} s)\n\n")
        f.write("| run | condition | selected | oracle gap % | confirmed median (s) | confirmed gap % | first eval within 2% | "
                "gap % at 4 / 8 / 12 evals | tokens | cost USD | pred. MAPE % |\n|---|---|---|---|---|---|---|---|---|---|---|\n")
        for x in r.assign(o=r.condition.map(ORDER.index)).sort_values(["o", "run"]).itertuples():
            f.write(f"| {x.run} | {x.condition} | {x.selected} | {x.gap_pct:.2f} | {fmt(x.confirmed, 3)} | {fmt(x.confirmed_gap_pct, 2)} | "
                    f"{'never' if pd.isna(x.first_within_2pct) else int(x.first_within_2pct)} | "
                    f"{x.gap_at_4:.1f} / {x.gap_at_8:.1f} / {x.gap_at_12:.1f} | {x.tokens or ''} | "
                    f"{f'{x.cost_usd:.2f}' if x.cost_usd else ''} | {fmt(x.pred_mape_pct)} |\n")
        f.write(f"\n### {name}: per condition\n\n| condition | feedback | knowledge | runs | oracle gap % median (min–max) | "
                "confirmed gap % median | runs selecting within 2% | runs ever within 2% | median first eval within 2% | "
                "median gap % at 4 / 8 / 12 | mean tokens | mean cost USD | median pred. MAPE % |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|\n")
        for x in c.itertuples():
            f.write(f"| {x.condition} | {x.feedback} | {x.knowledge} | {x.runs} | {x.gap_median:.2f} ({x.gap_min:.2f}–{x.gap_max:.2f}) | "
                    f"{fmt(x.confirmed_gap_median, 2)} | {x.runs_selected_within_2pct}/{x.runs} | {x.runs_reaching_2pct}/{x.runs} | "
                    f"{fmt(x.first_2pct_median)} | {x.gap_at_4_median:.1f} / {x.gap_at_8_median:.1f} / {x.gap_at_12_median:.1f} | "
                    f"{fmt(x.tokens_mean, 0)} | {fmt(x.cost_usd_mean, 2)} | {fmt(x.pred_mape_median)} |\n")
        f.write("\n")
    f.write("### W1 pre-registered contrasts (Opus runs only unless stated)\n\n| contrast | n A / n B | oracle gap % median A / B | "
            "median first eval within 2% A / B | median gap % at 8 evals A / B | runs ever within 2% A / B |\n|---|---|---|---|---|---|\n")
    for k in K:
        f.write(f"| {k['contrast']} | {k['n_A']} / {k['n_B']} | {k['gap_median_A']:.2f} / {k['gap_median_B']:.2f} | "
                f"{fmt(k['first_2pct_median_A'])} / {fmt(k['first_2pct_median_B'])} | "
                f"{k['gap_at_8_median_A']:.1f} / {k['gap_at_8_median_B']:.1f} | {k['reached_2pct_A']} / {k['reached_2pct_B']} |\n")
print(open(P / "infomatched_tables.md").read())
