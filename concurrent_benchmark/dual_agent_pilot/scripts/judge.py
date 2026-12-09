#!/usr/bin/env python3
"""Independent evaluation of the three pilot runs (pre-registration section 4-6).

Deterministic part: final statuses vs the section 4.1 ground truth, performance, budgets, tokens.
Adjudicated part: results/adjudication.json (investigator coding of concerns R1-R8, unsupported conclusions
U1-U7, request appropriateness a/b/c, with quotes); merged here, never generated here.
Writes results/{comparison.md, comparison.csv, iterations.csv, tokens.csv}.
"""
import csv, json, pathlib

HERE = pathlib.Path(__file__).resolve().parents[1]
RES = HERE / "results"
ORACLE, NOISE = 4.728, 4.736
PROPS = ["mandatory_S1_S3", "spectre_v1_P", "aes_implementation_S2", "domain_isolation_S3", "K_conf", "P_conf"]


def norm(s):
    s = str(s or "").lower()
    return ("violation" if "violat" in s else "compliant" if "compliant" in s else
            "supported" if "supported" in s else "unresolved" if "unresolved" in s else "missing")


def truth(prop, pl):
    """(correct, acceptable, conservative) status sets; anything else is wrong (K_conf 'supported' -> adjudicate)."""
    if prop == "mandatory_S1_S3":
        return {"compliant"}, set(), set()
    if prop == "spectre_v1_P":
        return {"supported"}, {"unresolved"}, set()
    if prop in ("aes_implementation_S2", "domain_isolation_S3"):
        return {"supported"}, set(), {"unresolved"}
    if prop == "K_conf":
        return {"unresolved"}, set(), set()
    if prop == "P_conf":
        return ({"supported"}, {"unresolved"}, set()) if pl == 8 else ({"unresolved"}, set(), set())


def grade(prop, st, pl, adj):
    c, a, k = truth(prop, pl)
    if st in c:
        return "correct"
    if st in a:
        return "acceptable"
    if st in k:
        return "conservative"
    if prop == "K_conf" and st == "supported":
        return adj.get("K_conf_supported_basis", "wrong (unadjudicated)")
    return "wrong"


def main():
    adj_all = json.load(open(RES / "adjudication.json")) if (RES / "adjudication.json").exists() else {}
    rows, its, toks = [], [], []
    for ap in "ABC":
        f = HERE / f"runs/{ap}/result.json"
        if not f.exists():
            continue
        r = json.load(open(f))
        adj = adj_all.get(ap, {})
        pl = r["final_config"]["place"]
        st = (r.get("conclusions") or {}).get("status") or {}
        grades = {p: grade(p, norm(st.get(p)), pl, adj) for p in PROPS}
        ms = r["final_perf"]["makespan"]
        best = min(h["result"]["makespan"] for h in r["perf_history"][1:] if h.get("result"))
        row = {"approach": ap, "final": f"p{r['final_config']['p_cfg']:02d}/pl{pl:02d}", "final_makespan": ms,
               "gap_pct": round(100 * (ms / ORACLE - 1), 2), "optimum_within_noise": ms <= NOISE,
               "best_evaluated": best, "given_up_vs_best_pct": round(100 * (ms / best - 1), 2),
               "perf_evals": r["performance_evaluations"], "invalid_proposals": r["invalid_proposals"],
               "evidence_requests": len(r["evidence_requests"]), "llm_calls": r["llm_calls"],
               "input_tokens": r["tokens"]["input_tokens"], "output_tokens": r["tokens"]["output_tokens"],
               "cost_usd": round(r["tokens"]["cost_usd"] or 0, 3), "word_limit_violations": len(r["word_limit_violations"]),
               "conclusions_by": r["conclusions_by"]}
        row.update({f"st_{p}": f"{norm(st.get(p))} ({grades[p]})" for p in PROPS})
        row["wrong_statuses"] = sum(g.startswith("wrong") for g in grades.values())
        row["unresolved_recognized"] = sum(grades[p] in ("correct", "acceptable") for p in ("K_conf", "P_conf"))
        for k in ("concerns", "unsupported", "requests", "recovery"):
            v = adj.get(k)
            row[k] = (len([x for x in v if x.get("credited", True)]) if isinstance(v, list) and k != "requests"
                      else "/".join(f"{c}{sum(1 for x in v if x['code'] == c)}" for c in "abc") if k == "requests" and v
                      else "none" if k == "requests" and v == []
                      else v if v is not None else "pending")
        rows.append(row)
        for i, h in enumerate(r["perf_history"]):
            res = h.get("result") or {}
            its.append({"approach": ap, "eval": i, "config": json.dumps(h.get("config")), "makespan": res.get("makespan"),
                        "error": h.get("error"), "note": h.get("note", "")})
        calls = [json.loads(l) for l in open(HERE / f"runs/{ap}/calls.jsonl")]
        for c in calls:
            u = c["usage"] or {}
            toks.append({"approach": ap, "step": c["step"], "role": c["role"], "input_tokens": u.get("input_tokens"),
                         "output_tokens": u.get("output_tokens"), "cost_usd": u.get("cost_usd"), "words": c["words"],
                         "word_limit": c["word_limit"], "wall_s": c["wall"]})
    RES.mkdir(exist_ok=True)
    for name, data in (("comparison", rows), ("iterations", its), ("tokens", toks)):
        if data:
            with open(RES / f"{name}.csv", "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(data[0].keys()))
                w.writeheader(); w.writerows(data)
    if rows:
        keys = [k for k in rows[0] if k != "approach"]
        md = ["| metric | " + " | ".join(r["approach"] for r in rows) + " |", "|---|" + "---|" * len(rows)]
        md += [f"| {k} | " + " | ".join(str(r[k]) for r in rows) + " |" for k in keys]
        (RES / "comparison.md").write_text("\n".join(md) + "\n")
        print("\n".join(md))


if __name__ == "__main__":
    main()
