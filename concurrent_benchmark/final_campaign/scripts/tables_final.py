#!/usr/bin/env python3
"""Markdown tables for FINAL_REPORT.md from results/*.json (numbers are never typed by hand). -> results/tables_final.md"""
import json, pathlib

R = pathlib.Path(__file__).resolve().parents[1] / "results"
pc = lambda x: "—" if x is None else f"{100 * x:.1f} %"


def table_C():
    S = json.load(open(R / "agents_summary.json"))
    T = json.load(open(R / "agents_tests.json"))
    out = ["**Table C1.** Gap of the best-so-far configuration to the oracle after 4 / 8 / 12 / 16 evaluations (mean over runs), "
           "final choice, evaluations to reach within 2 % (median; 17 = never), LLM cost. Agents: 3 seeds; baselines: 20 seeds. [replay]", "",
           "| env | method | @4 | @8 | @12 | @16 | final | to 2 % | natural budget | cost |", "|---|---|---|---|---|---|---|---|---|---|"]
    for e, r in S.items():
        for a, v in r["arms"].items():
            f2 = sorted(p["first_within_2pct"] or 17 for p in v["runs"])
            out.append(f"| {e} | **{a}** (n={len(v['runs'])}) | " + " | ".join(pc(v[f"mean_gap@{k}"]) for k in (4, 8, 12, 16))
                       + f" | {pc(v['mean_final_gap'])} ({', '.join(pc(p['final_gap']) for p in v['runs'])}) | {f2} | — | ${v['cost_usd'] / len(v['runs']):.2f}/run |")
        for k, v in r["baselines"].items():
            if k.startswith("seq:") and k not in ("seq:app>os", "seq:os>app", "seq:app>crypto>os", "seq:os>app>crypto"):
                continue
            nat = f"{v['natural']['evals']} evals, {pc(v['natural']['gap'])}" if "natural" in v else "—"
            out.append(f"| {e} | {k} | " + " | ".join(pc(v[f"mean_gap@{c}"]) for c in (4, 8, 12, 16))
                       + f" | {pc(v['mean_final_gap'])} | {v['median_first_within_2pct']:.1f} | {nat} | $0 |")
        out.append(f"| {e} | oracle (reference only) | | | | | {r['oracle']:.3f} s; baseline {r['baseline']:.3f} s | | exhaustive | |")
    out += ["", "**Table C2.** Exploratory test: evaluations to within 2 %, agent vs application-first sequential (one-sided "
            "Mann-Whitney, Holm over 7 comparisons; 3 agent seeds treated as independent). [replay]", "",
            "| env | arm | agent runs | app-first median | p | p (Holm) |", "|---|---|---|---|---|---|"]
    out += [f"| {t['env']} | {t['arm']} | {t['agent']} | {t['baseline_median']:.1f} | {t['p_one_sided']:.3f} | {t['p_holm']:.3f} |" for t in T]
    return "\n".join(out)


if __name__ == "__main__":
    (R / "tables_final.md").write_text(table_C() + "\n")
    print((R / "tables_final.md").read_text())
