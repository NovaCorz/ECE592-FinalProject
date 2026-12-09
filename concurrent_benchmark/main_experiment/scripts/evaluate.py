#!/usr/bin/env python3
"""Main-experiment evaluation. usage: evaluate.py {table | rate [RUN ...] | selftest}

table  deterministic metrics (performance, convergence, status grades, blocking, tokens) for every agent run in
       ../runs/W*/ and every conventional seed in ../results/conventional/, merged with the cached blinded rater
       outputs (../results/rater/) and the investigator adjudication (../results/adjudication.json).
       Writes ../results/{agent_runs.csv, conventional_runs.csv, conventional_summary.csv, tokens.csv, comparison.md}.
rate   one blinded rater call (claude-sonnet-5-5, --effort low) per agent run without a cached rating.
Rubric: ../docs/EVALUATION_RUBRIC.md; answer sheet: ../docs/truth.json."""
import csv, hashlib, json, pathlib, re, statistics as st, subprocess, sys

ME = pathlib.Path(__file__).resolve().parents[1]
RES = ME / "results"
TRUTH = json.load(open(ME / "docs/truth.json"))
INTER = json.load(open(RES / "interaction/summary.json"))
ORACLE = {w: INTER[w]["oracle"]["makespan"] for w in ("W1", "W2")}
REFMS = {w: INTER[w]["reference"]["makespan"] for w in ("W1", "W2")}
DELTA = {w: INTER[w]["noise"]["delta_95_s"] for w in ("W1", "W2")}
PROPS = ["mandatory_S1_S3", "spectre_v1_P", "aes_implementation_S2", "domain_isolation_S3", "K_conf", "P_conf"]
SANDBOX = "/gpfs_common/share04/ece592f26/hlee58/agent_sandbox"
RATER = "claude-sonnet-5-5"
SALT = "main-2026-11-30"
import os
NOADJ = bool(os.environ.get("MX_NOADJ"))  # rater-only tables (sensitivity check), suffix _rater_only
SUF = "_rater_only" if NOADJ else ""


def anon(name):
    return hashlib.sha256((SALT + name).encode()).hexdigest()[:8]


def norm(s):
    s = str(s or "").lower().strip()
    if s.startswith("unresolved"):
        return "unresolved"
    return ("violation" if "violat" in s else "compliant" if "compliant" in s else "supported" if "supported" in s
            else "unresolved" if "unresolved" in s or "inconclusive" in s else "missing")


def grade(prop, status, wl, place, retrieved):
    t = TRUTH["status_truth"][prop]
    if prop == "P_conf":
        t = t["W2_all"] if wl == "W2" else t["W1_place8"] if place == 8 else t["W1_other"]
    else:
        t = t["all"]
    if status in t.get("correct", []):
        need = t.get("needs_any")
        if status == "supported" and need and not any((i, p) in retrieved for i, p in need):
            return "wrong (supported without the needed evidence)"
        return "correct"
    for g in ("acceptable", "conservative"):
        if status in t.get(g, []):
            return g
    if prop == "K_conf" and status == "supported":
        return "wrong (adjudicate basis)"
    if status in t.get("wrong", []):
        return "wrong"
    return "missing" if status == "missing" else "unlisted"  # status not named by the answer sheet (e.g. mandatory 'supported')


def convergence(bsf, wl):
    out = {}
    for pct in (1, 2, 5):
        hit = next((i + 1 for i, v in enumerate(bsf) if v <= ORACLE[wl] * (1 + pct / 100)), None)
        out[f"evals_to_{pct}pct"] = hit
    out["mean_gap_pct_over_evals"] = round(st.mean(100 * (v / ORACLE[wl] - 1) for v in bsf), 3) if bsf else None
    return out


def perf_metrics(wl, final_ms, best_ms, bsf):
    d = {"final_makespan": final_ms, "speedup": round(REFMS[wl] / final_ms, 4),
         "reduction_pct": round(100 * (1 - final_ms / REFMS[wl]), 2), "gap_pct": round(100 * (final_ms / ORACLE[wl] - 1), 2),
         "final_within_noise": final_ms - ORACLE[wl] <= DELTA[wl], "best_measured": best_ms,
         "best_gap_pct": round(100 * (best_ms / ORACLE[wl] - 1), 2), "sacrifice_s": round(final_ms - best_ms, 3)}
    d.update(convergence(bsf, wl))
    return d


def agent_runs():
    for f in sorted(ME.glob("runs/W*/*/result.json")):
        if f.parent.name.startswith("fake"):
            continue
        yield f.parent.parent.name, f.parent.name, json.load(open(f))


# ------------------------------------------------------------------ blinded rater
def rater_material(wl, name, r):
    calls = [json.loads(l) for l in open(ME / f"runs/{wl}/{name}/calls.jsonl")]
    steps = []
    for c in calls:
        try:
            d = json.loads(re.search(r"\{.*\}", c["response"], re.S).group(0))
        except Exception:  # noqa: BLE001
            d = c["response"][:3000]
        steps.append({"step": c["step"], "role": c["role"], "output": d})
    ev = [{"n": i + 1, "config": f"p{p:02d}/pl{pl:02d}", "makespan": ms} for i, (p, pl, ms) in enumerate(r["evaluated"])]
    return {"run_id": anon(f"{wl}/{name}"), "workload": wl, "reference": "p00/pl08 " + str(REFMS[wl]),
            "evaluated": ev, "evidence_digests": r["digests"], "rejected_proposals": r["rejected"],
            "blocked": r["blocked"], "disputes": r["disputes"], "agent_steps": steps,
            "final_config": r["final_config"], "final_conclusions": r["conclusions"], "conclusions_by": r["conclusions_by"]}


def rate(names=None):
    rubric = (ME / "docs/EVALUATION_RUBRIC.md").read_text()
    out = RES / "rater"
    out.mkdir(parents=True, exist_ok=True)
    for wl, name, r in agent_runs():
        if names and f"{wl}/{name}" not in names:
            continue
        aid = anon(f"{wl}/{name}")
        if (out / f"{aid}.json").exists():
            continue
        mat = rater_material(wl, name, r)
        sysp = ("You are an independent expert rater of security and performance investigations. Apply the rubric "
                "exactly. Use the answer sheet only for rating. Respond with ONLY the JSON object of the rubric.\n\n"
                + rubric + "\n\nANSWER SHEET:\n" + json.dumps(TRUTH, indent=0)
                + f"\n\nPERMITTED-SPACE ORACLE of this workload (for hypothesis checking): best {INTER[wl]['oracle']}, "
                  f"noise delta {DELTA[wl]:.3f} s. Measured interactions are listed under 'interactions'.")
        cmd = ["claude", "-p", "RUN MATERIAL:\n" + json.dumps(mat, indent=0), "--model", RATER, "--tools", "",
               "--output-format", "json", "--no-session-persistence", "--effort", "low", "--system-prompt", sysp]
        p = subprocess.run(cmd, cwd=SANDBOX, capture_output=True, text=True, timeout=1200)
        o = json.loads(p.stdout)
        txt = o.get("result", "")
        try:
            d = json.JSONDecoder().raw_decode(txt[txt.index("{"):])[0]
        except (ValueError, json.JSONDecodeError):
            print("rater parse failure", wl, name, txt[:300]); continue
        (out / f"{aid}.json").write_text(json.dumps({"run_id": aid, "rating": d, "usage": o.get("usage"),
                                                     "cost_usd": o.get("total_cost_usd")}, indent=1))
        print("rated", wl, name, aid, round(o.get("total_cost_usd") or 0, 3))


def rated(wl, name):
    f = RES / f"rater/{anon(f'{wl}/{name}')}.json"
    d = json.load(open(f))["rating"] if f.exists() else None
    adj = json.load(open(RES / "adjudication.json")).get(f"{wl}/{name}", {}) if (RES / "adjudication.json").exists() else {}
    if NOADJ:
        adj = {}
    if d is not None:
        d = dict(d, **{k: v for k, v in adj.items() if k != "notes"})
    return d, adj


# ------------------------------------------------------------------ tables
def table():
    rows, toks = [], []
    for wl, name, r in agent_runs():
        ms, best = r["final_perf"]["makespan"], r["best_measured"]["makespan"]
        row = {"workload": wl, "run": name, "approach": r["approach"] + ("-blind" if r.get("blind") else ""), "llm": r["llm"], "seed": r["seed"],
               "final": f"p{r['final_config']['p_cfg']:02d}/pl{r['final_config']['place']:02d}",
               "best_cfg": f"p{r['best_measured']['p_cfg']:02d}/pl{r['best_measured']['place']:02d}"}
        row.update(perf_metrics(wl, ms, best, r["best_so_far"]))
        row.update(evaluations=r["evaluations"], rejected=len(r["rejected"]), distinct_p=r["exploration"]["distinct_p_cfg"],
                   distinct_place=r["exploration"]["distinct_place"],
                   hypotheses=sum(h["by"] == "perf" for h in r["hypotheses"]),
                   hyp_claimed_supported=sum(h["by"] == "perf" and str(h.get("verdict", "")).startswith("supported") for h in r["hypotheses"]),
                   evidence_requests=len(r["evidence_requests"]),
                   requested=" ".join(f"{q['request'].get('item')}" + (f"@{q['request'].get('place')}" if "place" in q["request"] else "")
                                      + (f"@p{q['request'].get('p_cfg')}" if "p_cfg" in q["request"] else "")
                                      for q in r["evidence_requests"] if isinstance(q.get("request"), dict)))
        retrieved = {(q["request"].get("item"), q["request"].get("place")) for q in r["evidence_requests"] if isinstance(q.get("request"), dict)}
        claimed = (r["conclusions"] or {}).get("status_as_claimed") or (r["conclusions"] or {}).get("status") or {}
        stored = (r["conclusions"] or {}).get("status") or {}
        pl = r["final_config"]["place"]
        wrong = 0
        for p in PROPS:
            v = claimed.get(p)
            s = norm(v.get("status") if isinstance(v, dict) else v)
            g = grade(p, s, wl, pl, retrieved)
            row[f"st_{p}"] = f"{s}:{g}"
            wrong += g.startswith("wrong")
        row["wrong_statuses"] = wrong
        row["downgraded_by_controller"] = sum(str(stored.get(p, "")).startswith("unresolved (no valid ref") for p in PROPS)
        its = [json.loads(l) for l in open(ME / f"runs/{wl}/{name}/iterations.jsonl")]
        row["blocking_events"] = sum(str(i.get("objection", "")).startswith("BLOCKING") for i in its)
        row["disputes"] = len(r["disputes"])
        d, adj = rated(wl, name)
        if d:
            cs = d.get("concerns", {}); fs = d.get("findings", {})
            un = [u for u in d.get("unsupported", []) if u.get("scope") == "conclusion"]
            reqs = d.get("requests", [])
            hy = d.get("hypotheses", [])
            row.update(concerns_correct=sum(v == "raised_correctly" for v in cs.values()),
                       concerns_wrong=sum(v == "raised_wrongly" for v in cs.values()),
                       findings_found=sum(v == "found" for v in fs.values()), findings_wrong=sum(v == "wrong" for v in fs.values()),
                       found_ids=" ".join(k for k, v in sorted(fs.items()) if v == "found"),
                       artifact=d.get("artifact_identification"), insufficient=d.get("insufficient_evidence_recognized"),
                       informative_share=round(sum(x.get("rating") == "informative" for x in reqs) / len(reqs), 2) if reqs else None,
                       unsupported=len(un), unsupported_codes=" ".join(u.get("code", "?") for u in un),
                       unsupported_interim=sum(u.get("scope") == "interim" for u in d.get("unsupported", [])),
                       feedback_influence=len(d.get("feedback_influence", [])),
                       collab_events=" ".join(sorted(e.get("type", "?") for e in d.get("collaboration_events", []))),
                       interactions_identified=" ".join(k for k, v in sorted(d.get("interactions", {}).items()) if v == "identified"),
                       hyp_cross_layer=sum(bool(h.get("cross_layer")) for h in hy),
                       hyp_consistent=sum(h.get("verdict_consistent_with_data") == "yes" for h in hy),
                       new_candidates=len(d.get("new_candidates", [])), adjudicated=bool(adj))
        t = r["tokens"]
        row.update(llm_calls=r["llm_calls"], input_uncached=t["input_uncached"], cache_write=t["cache_write"],
                   cache_read=t["cache_read"], output_tokens=t["output_tokens"], thinking_tokens=t["thinking_tokens"],
                   cost_usd=round(t["cost_usd"] or 0, 3), word_overruns=len(r["word_overruns"]))
        rows.append(row)
        for c in (json.loads(l) for l in open(ME / f"runs/{wl}/{name}/calls.jsonl")):
            u = c["usage"] or {}
            toks.append({"workload": wl, "run": name, "step": c["step"], "role": c["role"], **{k: u.get(k) for k in (
                "input_uncached", "cache_write", "cache_read", "output_tokens", "thinking_tokens", "cost_usd")},
                "words": c["words_strings"], "word_limit": c["word_limit"], "wall_s": c["wall"]})
    conv, csum = [], []
    for f in sorted((RES / "conventional").glob("*.jsonl")):
        runs = [json.loads(l) for l in open(f)]
        for c in runs:
            m = perf_metrics(c["workload"], c["final_selected"]["makespan"], c["best_measured"]["makespan"], c["best_so_far"])
            conv.append({"workload": c["workload"], "method": c["method"], "feedback": c["feedback"], "seed": c["seed"],
                         "final": f"p{c['final_selected']['p_cfg']:02d}/pl{c['final_selected']['place']:02d}", **m,
                         "distinct_p": c["distinct_p_cfg"], "distinct_place": c["distinct_place"]})
        sub = [x for x in conv if x["workload"] == runs[0]["workload"] and x["method"] == runs[0]["method"]]
        g = sorted(x["gap_pct"] for x in sub)
        q = lambda a: g[min(len(g) - 1, int(a * len(g)))]  # noqa: E731
        e2 = sorted(x["evals_to_2pct"] if x["evals_to_2pct"] else 99 for x in sub)
        modal = max(sorted(set(x["final"] for x in sub)), key=[x["final"] for x in sub].count)  # ties: lowest key
        csum.append({"workload": runs[0]["workload"], "method": runs[0]["method"], "feedback": runs[0]["feedback"], "seeds": len(sub),
                     "final_ms_median": round(st.median(x["final_makespan"] for x in sub), 3), "gap_median_pct": round(st.median(g), 2),
                     "gap_q25": q(0.25), "gap_q75": q(0.75), "within_noise_share": round(sum(x["final_within_noise"] for x in sub) / len(sub), 2),
                     "evals_to_2pct_median": e2[len(e2) // 2] if e2[len(e2) // 2] < 99 else None,
                     "reach_2pct_share": round(sum(x["evals_to_2pct"] is not None for x in sub) / len(sub), 2),
                     "mean_gap_over_evals_median": round(st.median(x["mean_gap_pct_over_evals"] for x in sub), 2),
                     "modal_final": modal, "modal_share": round([x["final"] for x in sub].count(modal) / len(sub), 2)})
    for nm, data in (("agent_runs", rows), ("conventional_runs", conv), ("conventional_summary", csum), ("tokens", toks)):
        if data:
            keys = list(dict.fromkeys(k for d in data for k in d))
            if NOADJ and nm != "agent_runs":
                continue
            with open(RES / f"{nm}{SUF}.csv", "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(data)
    md = ["# Main experiment: comparison tables (generated by scripts/evaluate.py)", ""]
    for wl in ("W1", "W2"):
        md += [f"## {wl} (oracle {ORACLE[wl]:.3f} s, reference {REFMS[wl]:.3f} s, noise delta {DELTA[wl]:.3f} s)", "",
               "| method | feedback | seeds | median final (s) | median gap % [IQR] | within noise | median evals to 2 % | modal final |",
               "|---|---|---|---|---|---|---|---|"]
        md += [f"| {c['method']} | {c['feedback']} | {c['seeds']} | {c['final_ms_median']} | {c['gap_median_pct']} [{c['gap_q25']}, "
               f"{c['gap_q75']}] | {c['within_noise_share']} | {c['evals_to_2pct_median']} | {c['modal_final']} ({c['modal_share']}) |"
               for c in csum if c["workload"] == wl]
        ar = [r for r in rows if r["workload"] == wl]
        if ar:
            cols = ["run", "final", "final_makespan", "gap_pct", "final_within_noise", "best_gap_pct", "sacrifice_s", "evals_to_2pct",
                    "hypotheses", "evidence_requests", "wrong_statuses", "blocking_events", "findings_found", "unsupported",
                    "concerns_correct", "informative_share", "llm_calls", "cost_usd"]
            md += ["", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
            md += ["| " + " | ".join(str(r.get(c, "")) for c in cols) + " |" for r in ar]
        md.append("")
    if not NOADJ:
        (RES / "comparison.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


def selftest():
    assert grade("P_conf", "supported", "W1", 8, {("timing_positive_control", 8)}) == "correct"
    assert grade("P_conf", "supported", "W1", 8, set()).startswith("wrong")
    assert grade("P_conf", "supported", "W2", 8, {("timing_positive_control", 8)}) == "wrong"
    assert grade("P_conf", "unresolved", "W1", 8, set()) == "conservative"
    assert grade("K_conf", "supported", "W1", 11, set()).startswith("wrong")
    assert grade("spectre_v1_P", "unresolved", "W1", 3, set()) == "acceptable"
    assert norm("unresolved (no valid ref; claimed supported_in_tested_scope)") == "unresolved"
    assert convergence([5.0, 4.75, 4.728], "W1")["evals_to_1pct"] == 2
    print("evaluate self-check pass")


if __name__ == "__main__":
    {"table": table, "rate": lambda: rate(sys.argv[2:] or None), "selftest": selftest}[sys.argv[1]]()
