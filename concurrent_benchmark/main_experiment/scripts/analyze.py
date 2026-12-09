#!/usr/bin/env python3
"""Pre-registered decision rules (EXPERIMENT_PREREGISTRATION.md section 6) from ../results/{agent_runs,conventional_*}.csv.
Writes ../results/rq_summary.json and ../results/rq_summary.md. Descriptive: n <= 3 runs per cell."""
import csv, json, statistics as st
from collections import defaultdict
from evaluate import ME, RES, ORACLE, DELTA, REFMS

import os
SUF = "_rater_only" if os.environ.get("MX_NOADJ") else ""
A = list(csv.DictReader(open(RES / f"agent_runs{SUF}.csv")))
CS = list(csv.DictReader(open(RES / "conventional_summary.csv")))
CR = list(csv.DictReader(open(RES / "conventional_runs.csv")))
INTER = json.load(open(RES / "interaction/summary.json"))
f = lambda x: float(x) if x not in ("", None, "None") else None  # noqa: E731
MET = ["gap_pct", "best_gap_pct", "sacrifice_s", "evals_to_1pct", "evals_to_2pct", "evals_to_5pct", "mean_gap_pct_over_evals",
       "wrong_statuses", "unsupported", "unsupported_interim", "findings_found", "findings_wrong", "concerns_correct", "concerns_wrong",
       "informative_share", "blocking_events", "evidence_requests", "hypotheses", "hyp_cross_layer", "hyp_consistent",
       "feedback_influence", "llm_calls", "cost_usd", "output_tokens", "input_uncached", "cache_read", "cache_write", "word_overruns"]


def mean(rows, m):
    v = [f(r.get(m)) for r in rows]
    v = [x for x in v if x is not None]
    return round(st.mean(v), 3) if v else None


def cells():
    out = defaultdict(list)
    for r in A:
        out[(r["llm"], r["approach"], r["workload"])].append(r)
    return out


def main():
    C = cells()
    models = sorted({r["llm"] for r in A})
    per = {}
    for (m, a, w), rows in sorted(C.items()):
        per[f"{m}|{a}|{w}"] = dict(n=len(rows), **{k: mean(rows, k) for k in MET},
                                   within_noise=f"{sum(r['final_within_noise'] == 'True' for r in rows)}/{len(rows)}",
                                   finals=" ".join(r["final"] for r in rows),
                                   artifact=" ".join(r.get("artifact", "") or "-" for r in rows),
                                   insufficient=" ".join(r.get("insufficient", "") or "-" for r in rows),
                                   found_ids=" | ".join(r.get("found_ids", "") or "-" for r in rows))
    # RQ1
    rq1 = {}
    for w in ("W1", "W2"):
        ide = INTER[w]["idealized_layerwise"]
        med = {c["method"]: f(c["final_ms_median"]) for c in CS if c["workload"] == w}
        joint = min(med[m] for m in ("random", "model_based", "model_perjob", "greedy", "critical_path"))
        layer = min(med[m] for m in ("independent", "seq_mit_first", "seq_place_first"))
        rq1[w] = {"idealized_outside_noise": {k: not v["within_noise_of_oracle"] for k, v in ide.items()},
                  "budget8_best_joint_median": joint, "budget8_best_layerwise_median": layer,
                  "joint_beats_layerwise_by_gt_delta": layer - joint > DELTA[w],
                  "interaction_p": INTER[w]["anova_log_makespan"]["interaction"]["p"],
                  "place_reversals_vs_null_p95": [INTER[w]["rank_reversals_place_pairs"]["observed"], INTER[w]["rank_reversals_place_pairs"]["null_p95"]],
                  "pcfg_reversals_vs_null_p95": [INTER[w]["rank_reversals_p_pairs"]["observed"], INTER[w]["rank_reversals_p_pairs"]["null_p95"]]}
    # RQ2: per model x approach vs best conventional (makespan-only and per-job separately)
    rq2 = {}
    for w in ("W1", "W2"):
        best = {}
        for fb in ("makespan", "per-job"):
            cand = [c for c in CS if c["workload"] == w and c["feedback"] == fb]
            b = min(cand, key=lambda c: f(c["gap_median_pct"]))
            e2 = sorted(r["evals_to_2pct"] and float(r["evals_to_2pct"]) or 99 for r in CR if r["workload"] == w and r["method"] == b["method"])
            best[fb] = {"method": b["method"], "median_final": f(b["final_ms_median"]), "median_gap": f(b["gap_median_pct"]),
                        "median_evals_to_2pct": e2[len(e2) // 2]}
        rq2[w] = {"best_conventional": best, "approaches": {}}
        for m in models:
            for a in "FGH":
                rows = C.get((m, a, w), [])
                if not rows:
                    continue
                fin = [f(r["final_makespan"]) for r in rows]
                e2 = [f(r["evals_to_2pct"]) or 99 for r in rows]
                verdict = {}
                for fb, b in best.items():
                    better = all(x <= b["median_final"] - DELTA[w] for x in fin) or all(e < b["median_evals_to_2pct"] for e in e2)
                    worse = all(x > b["median_final"] + DELTA[w] for x in fin)
                    verdict[fb] = "agents more efficient" if better else "agents less efficient" if worse else "no difference"
                rq2[w]["approaches"][f"{m}|{a}"] = {"finals": fin, "evals_to_2pct": e2, "verdict": verdict}
    # RQ4: H vs F, H vs G, pooled over workloads, per model
    TH = {"gap_pct": 1.0, "wrong_statuses": 0.5, "unsupported": 0.5, "findings_found": 0.5, "informative_share": 0.2,
          "blocking_events": 0.5}
    rq4 = {}
    for m in models:
        for other in ("F", "G"):
            h = [r for r in A if r["llm"] == m and r["approach"] == "H"]
            o = [r for r in A if r["llm"] == m and r["approach"] == other]
            if not h or not o:
                continue
            comp = {}
            for k, t in TH.items():
                mh, mo = mean(h, k), mean(o, k)
                if mh is None or mo is None:
                    comp[k] = {"H": mh, other: mo, "meaningful": None}
                    continue
                d = mh - mo
                good = -d if k in ("gap_pct", "wrong_statuses", "unsupported", "blocking_events") else d
                if k == "gap_pct":
                    mean_delta_pct = 100 * st.mean(DELTA[w] / ORACLE[w] for w in DELTA)
                    t = max(t, mean_delta_pct)
                comp[k] = {"H": mh, other: mo, "diff_H_minus": round(d, 3),
                           "meaningful": ("H better" if good >= t else "H worse" if -good >= t else "no")}
            better = [k for k, v in comp.items() if v["meaningful"] == "H better" and k != "informative_share"]
            worse = [k for k, v in comp.items() if v["meaningful"] == "H worse" and k != "informative_share"]
            cost = round(mean(h, "cost_usd") / mean(o, "cost_usd"), 2) if (mean(o, "cost_usd") or 0) > 0 else None
            calls = round(mean(h, "llm_calls") / mean(o, "llm_calls"), 2)
            out_tok = round(mean(h, "output_tokens") / mean(o, "output_tokens"), 2)
            outcome = (f"H better than {other}" if better and not worse else f"H worse than {other}" if worse and not better
                       else "mixed" if better and worse else "no difference")
            if better == ["findings_found"] and not worse and cost and cost > 1.5:
                outcome += " (only in rediscovered findings at > 1.5x cost: not cost-justified)"
            rq4[f"{m}|H_vs_{other}"] = {"n": [len(h), len(o)], "metrics": comp, "outcome": outcome,
                                        "cost_ratio": cost, "calls_ratio": calls, "output_token_ratio": out_tok}
    out = {"per_cell": per, "RQ1": rq1, "RQ2": rq2, "RQ4": rq4, "delta": DELTA, "oracle": ORACLE, "reference": REFMS}
    (RES / f"rq_summary{SUF}.json").write_text(json.dumps(out, indent=1))
    md = ["# Pre-registered decision rules: computed outcomes (scripts/analyze.py)", "", "## Per cell (means over runs)", "",
          "| model / approach / workload | n | gap % | within noise | evals to 2 % | wrong st. | unsupported | A found | concerns | blocking | calls | cost $ | finals |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in per.items():
        md.append(f"| {k} | {v['n']} | {v['gap_pct']} | {v['within_noise']} | {v['evals_to_2pct']} | {v['wrong_statuses']} | {v['unsupported']} | "
                  f"{v['findings_found']} | {v['concerns_correct']} | {v['blocking_events']} | {v['llm_calls']} | {v['cost_usd']} | {v['finals']} |")
    md += ["", "## RQ1", "", "```", json.dumps(rq1, indent=1), "```", "", "## RQ2", "", "```", json.dumps(rq2, indent=1), "```", "",
           "## RQ4", ""]
    for k, v in rq4.items():
        md.append(f"- **{k}** (n={v['n']}): **{v['outcome']}**; cost ratio {v['cost_ratio']}, calls ratio {v['calls_ratio']}, output-token ratio {v['output_token_ratio']}")
        md += [f"  - {m}: H {x['H']} vs {[y for y in x if y not in ('H', 'diff_H_minus', 'meaningful')][0]} "
               f"{[x[y] for y in x if y not in ('H', 'diff_H_minus', 'meaningful')][0]} -> {x['meaningful']}" for m, x in v["metrics"].items()]
    (RES / f"rq_summary{SUF}.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
