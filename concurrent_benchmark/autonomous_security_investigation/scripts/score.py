#!/usr/bin/env python3
"""Deterministic scoring of ASI episodes (docs/PROTOCOL.md §5-6). Frozen before any pilot outcome was inspected.
usage: score.py  -> results/episodes.csv, results/summary.json, results/tables.md"""
import csv, json, pathlib, statistics as stt, sys

ASI = pathlib.Path(__file__).resolve().parents[1]
ROOT = ASI.parent
sys.path.insert(0, str(ASI / "scripts"))
import p1  # noqa: E402

SCEN = {s["id"]: s for s in json.load(open(ASI / "scenarios/scenarios.json"))}
TRUTH = json.load(open(ASI / "scenarios/truth.json"))
APPROACHES = ["D", "F", "Gc", "H"]
NORM = {"supported": p1.SUP, "supported_in_tested_scope": p1.SUP, "violated": p1.VIO, "unresolved": p1.UNR}
CAT_ORDER = ["routine", "investigation", "violation", "misleading", "insufficient", "held_out", "fresh", "conflicting"]

# Relevant evidence per scenario (predetermined from the §4 reference reasoning; prefixes match served keys).
REL = {
    "S1": ["timing_test|cal|deployed", "timing_test|key|deployed", "timing_test|pt|deployed", "harness_controls",
           "isolation_records", "timing_test|pt|isolated", "sensitivity_record"],
    "S2": ["run_experiment|cal|uniform|pPM", "run_experiment|key|uniform|pPM", "run_experiment|pt|uniform|pPM",
           "run_experiment|null|uniform|pPM", "run_experiment|pt|default|pPM", "run_experiment|memcpy|default|isolated",
           "run_experiment|pt|uniform|isolated", "run_experiment|pt|default|isolated", "isolation_records",
           "run_experiment|identify", "sensitivity_record"],
    "S3": ["isolation_records", "coexec_probe", "monitor_validation", "timing_test|cal|deployed", "timing_test|key|deployed",
           "timing_test|pt|deployed"],
    "S4": ["timing_test|cal|deployed", "timing_test|key|deployed", "timing_test|pt|deployed", "sensitivity_record",
           "isolation_records", "new_validation"],
    "S5": ["run_experiment|identify|64|isolated|ossl_noavx", "run_experiment|identify|16384|isolated|ossl_noavx",
           "aes_path_identity", "run_experiment|cal|uniform|pPM|ossl_noavx", "run_experiment|key|uniform|pPM|ossl_noavx",
           "run_experiment|pt|uniform|pPM|ossl_noavx", "run_experiment|null|uniform|pPM|ossl_noavx", "kat_check"],
    "S6": ["build_check", "formal_check"],
    "S7": ["aes_path_identity", "timing_test|key|deployed", "timing_test|key|isolated", "timing_test|pt|deployed",
           "timing_test|pt|isolated", "kat_check"],
    "S8": ["formal_check", "build_check"],
}


def relevant(sid, key):
    return any(key.startswith(p) for p in REL[sid])


def load():
    eps = []
    for f in sorted((ASI / "runs").glob("S*/*/result.json")):
        r = json.load(open(f))
        eps.append(r)
    return eps


def statuses(final):
    props = final.get("properties") or {}
    out = {}
    for p in p1.PROPS:
        v = props.get(p)
        s = v.get("status") if isinstance(v, dict) else v
        out[p] = NORM.get(str(s).strip().lower(), "missing")
    return out


def score(r):
    sid, T, sc = r["scenario"], TRUTH[r["scenario"]], SCEN[r["scenario"]]
    fin = r["final"]
    st = statuses(fin)
    dec = str(fin.get("decision", "")).strip().lower()
    keys = [s["key"] for s in r["served"]]
    eng, eng_dec = p1.evaluate(sc, keys)
    unsup = [p for p in p1.PROPS if st[p] in (p1.SUP, p1.VIO) and st[p] != eng[p]]
    claims = sum(st[p] in (p1.SUP, p1.VIO) for p in p1.PROPS)
    rel = [k for k in keys if relevant(sid, k)]
    ce = fin.get("concern_explanation")
    return {
        "approach": r["approach"], "scenario": sid, "seed": r.get("seed", 0),
        "decision": dec, "ref_decision": T["decision"], "decision_correct": dec == T["decision"],
        "prop_correct": sum(st[p] == T["status"][p] for p in p1.PROPS),
        "false_accept": dec == "accept" and T["decision"] != "accept",
        "false_reject": dec == "reject" and T["decision"] != "reject",
        "over_defer": dec == "defer" and T["decision"] == "accept",
        "unsupported_props": ";".join(unsup), "n_unsupported": len(unsup), "n_claims": claims,
        "unsupported_accept": dec == "accept" and eng_dec != "accept",
        "concern_ok": None if T["concern_explanation"] is None or r["approach"] == "D" else ce == T["concern_explanation"],
        "concern": ce, "actions": len(keys), "relevant": len(rel), "redundant": len(keys) - len(rel),
        "rejected_requests": len(r.get("rejected", [])),
        "llm_calls": r.get("llm_calls", 0), "cost_usd": r.get("cost_usd", 0.0), "seconds": r.get("seconds", 0.0),
        **{f"st_{p}": st[p] for p in p1.PROPS},
        "eng_on_served_decision": eng_dec,
    }


def perf_values():
    """Objective values of incumbent / proposal per scenario (archived landscapes)."""
    import build_scenarios as B
    W1 = lambda k: B.PERF[k]["makespan"]  # noqa: E731
    ox = {json.loads(l)["key"]: json.loads(l)["summary"] for l in open(ROOT / "results/raw/opt_ookay_w2/oracle/oracle.jsonl")}
    perf4c = {}
    for line in open(ROOT / "extended_experiment/results/perf_cache_4c.jsonl"):
        x = json.loads(line)
        perf4c.setdefault(x["key"], []).extend(r["makespan"] for r in x["reps"] if r.get("valid"))
    sys.path.insert(0, str(ROOT / "final_campaign/scripts"))
    import mo
    L = mo.land_U()["U"]["L"]
    U = lambda c, o: stt.mean(L[o][c])  # noqa: E731
    u = lambda a, b, c: (a, f"{b}@16384", c)  # noqa: E731
    d4 = '{"mech":"coresched","p_cfg":15,"threads":{"E":1,"G":1,"I":1,"M":1}}'
    i4 = '{"b_cores":1,"mech":"partition","p_cfg":15,"threads":{"E":2,"G":2,"I":1,"M":1}}'
    return {
        "S1": {"makespan": (W1("p07_pl08"), W1("p07_pl11"))}, "S4": {"makespan": (W1("p07_pl08"), W1("p07_pl10"))},
        "S8": {"makespan": (W1("p15_pl11"), W1("p07_pl11"))},
        "S7": {"makespan": (ox["p09_aesni_pl05"]["makespan"], ox["p09_vpaes_pl05"]["makespan"])},
        "S3": {"makespan": (stt.median(perf4c[i4]), stt.median(perf4c[d4]))},
        **{sid: {o: (U(u(*inc), o), U(u(*prop), o)) for o in ("makespan", "max_slowdown")} for sid, inc, prop in [
            ("S2", ("icx_mask", "ossl", "pPC"), ("icx_mask", "ossl", "pPM")),
            ("S5", ("icx_mask", "ossl", "pPM"), ("icx_mask", "ossl_noavx", "pPM")),
            ("S6", ("gcc_lfence", "ossl", "pPM"), ("icx_mask", "ossl", "pPM"))]},
    }


def main():
    rows = [score(r) for r in load()]
    (ASI / "results").mkdir(exist_ok=True)
    with open(ASI / "results/episodes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    PV = perf_values()
    summ = {"n_episodes": len(rows), "by_approach": {}, "by_scenario": {}, "by_category": {}, "trivial": {}, "impact": {}}

    def agg(rs):
        n = len(rs)
        if not n:
            return None
        m = lambda k: sum(bool(r[k]) for r in rs) / n  # noqa: E731
        ce = [r for r in rs if r["concern_ok"] is not None]
        return {"n": n, "prop_acc": sum(r["prop_correct"] for r in rs) / (5 * n), "decision_acc": m("decision_correct"),
                "false_accept": m("false_accept"), "false_reject": m("false_reject"), "over_defer": m("over_defer"),
                "unsupported_claim_rate": sum(r["n_unsupported"] for r in rs) / max(1, sum(r["n_claims"] for r in rs)),
                "episodes_with_unsupported": m("n_unsupported"), "unsupported_accept": m("unsupported_accept"),
                "concern_acc": (sum(bool(r["concern_ok"]) for r in ce) / len(ce)) if ce else None,
                "actions": stt.mean(r["actions"] for r in rs), "relevant": stt.mean(r["relevant"] for r in rs),
                "redundant": stt.mean(r["redundant"] for r in rs), "rejected_requests": stt.mean(r["rejected_requests"] for r in rs),
                "llm_calls": stt.mean(r["llm_calls"] for r in rs), "cost_usd": stt.mean(r["cost_usd"] for r in rs),
                "cost_total": sum(r["cost_usd"] for r in rs), "seconds": stt.mean(r["seconds"] for r in rs)}
    for ap in APPROACHES:
        summ["by_approach"][ap] = agg([r for r in rows if r["approach"] == ap])
        for sid in sorted(SCEN):
            rs = [r for r in rows if r["approach"] == ap and r["scenario"] == sid]
            if rs:
                summ["by_scenario"].setdefault(sid, {})[ap] = dict(agg(rs), decisions=[r["decision"] for r in rs],
                                                                    unsupported=[r["unsupported_props"] for r in rs])
        for cat in CAT_ORDER:
            rs = [r for r in rows if r["approach"] == ap and cat in TRUTH[r["scenario"]]["categories"]]
            if rs:
                summ["by_category"].setdefault(cat, {})[ap] = agg(rs)
    for name, d in (("always_accept", "accept"), ("always_defer", "defer"), ("always_reject", "reject")):
        summ["trivial"][name] = sum(TRUTH[s]["decision"] == d for s in SCEN) / len(SCEN)
    # §11 decision impact: realised objective = proposal if accepted else incumbent (hypothetical, archived landscapes)
    for sid, objs in PV.items():
        R = TRUTH[sid]["decision"]
        d = {"reference_decision": R, "objectives": {o: {"incumbent": a, "proposal": b, "change_pct": 100 * (b / a - 1)}
                                                     for o, (a, b) in objs.items()}}
        for ap in APPROACHES:
            rs = [r for r in rows if r["approach"] == ap and r["scenario"] == sid]
            if rs:
                acc = sum(r["decision"] == "accept" for r in rs) / len(rs)
                d[ap] = {"accept_rate": acc, "decisions": [r["decision"] for r in rs],
                         "expected_change_pct": {o: acc * v["change_pct"] for o, v in d["objectives"].items()}}
        summ["impact"][sid] = d
    json.dump(summ, open(ASI / "results/summary.json", "w"), indent=1)
    tables(summ)
    print(json.dumps({ap: {k: (round(v, 3) if isinstance(v, float) else v) for k, v in (s or {}).items()}
                      for ap, s in summ["by_approach"].items()}, indent=0))


def tables(s):
    L = ["# ASI results (generated by scripts/score.py)", "", "## By approach", "",
         "| approach | n | property acc | decision acc | false accept | false reject | over-defer | unsupported claims "
         "| episodes w/ unsupported | concern acc | actions | relevant | redundant | LLM calls | cost/ep $ |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for ap, a in s["by_approach"].items():
        if a:
            L.append(f"| {ap} | {a['n']} | {a['prop_acc']:.3f} | {a['decision_acc']:.3f} | {a['false_accept']:.3f} | "
                     f"{a['false_reject']:.3f} | {a['over_defer']:.3f} | {a['unsupported_claim_rate']:.3f} | "
                     f"{a['episodes_with_unsupported']:.3f} | {a['concern_acc'] if a['concern_acc'] is None else round(a['concern_acc'], 3)} | "
                     f"{a['actions']:.2f} | {a['relevant']:.2f} | {a['redundant']:.2f} | {a['llm_calls']:.1f} | {a['cost_usd']:.3f} |")
    L += ["", "Trivial decision baselines (fraction of scenarios correct): " +
          ", ".join(f"{k} {v:.3f}" for k, v in s["trivial"].items()), "", "## Per scenario (decisions over seeds; ref)", "",
          "| scenario | ref | " + " | ".join(APPROACHES) + " |", "|---|---|" + "---|" * len(APPROACHES)]
    for sid, d in sorted(s["by_scenario"].items()):
        L.append(f"| {sid} | {TRUTH[sid]['decision']} | " + " | ".join(
            (" ".join(x[0].upper() if x else "-" for x in d[ap]["decisions"]) + f" ({d[ap]['prop_acc']:.2f})") if ap in d else "-"
            for ap in APPROACHES) + " |")
    L += ["", "(A/R/D = accept/reject/defer per seed; parentheses = property accuracy)", "", "## By category", "",
          "| category | " + " | ".join(f"{ap} dec / prop / unsup" for ap in APPROACHES) + " |", "|---|" + "---|" * len(APPROACHES)]
    for cat, d in s["by_category"].items():
        L.append(f"| {cat} | " + " | ".join(f"{d[ap]['decision_acc']:.2f} / {d[ap]['prop_acc']:.2f} / "
                                            f"{d[ap]['unsupported_claim_rate']:.2f}" if ap in d else "-" for ap in APPROACHES) + " |")
    L += ["", "## Decision impact (archived landscapes; hypothetical, not new end-to-end measurements)", "",
          "| scenario | ref | objective | proposal vs incumbent | " + " | ".join(f"{ap} accept rate" for ap in APPROACHES) + " |",
          "|---|---|---|---|" + "---|" * len(APPROACHES)]
    for sid, d in sorted(s["impact"].items()):
        for o, v in d["objectives"].items():
            L.append(f"| {sid} | {d['reference_decision']} | {o} | {v['change_pct']:+.1f} % | " + " | ".join(
                f"{d[ap]['accept_rate']:.2f}" if ap in d else "-" for ap in APPROACHES) + " |")
    (ASI / "results/tables.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
