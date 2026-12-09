#!/usr/bin/env python3
"""Independent evaluation of the v2 runs (PREREGISTRATION_V2 sections 3-5).
Deterministic: E1, E2 (counts), E3, E10. Adjudicated (v2/results/adjudication.json, quotes): E4-E9.
Writes v2/results/{comparison.md, comparison.csv, iterations.csv, tokens.csv}."""
import csv, json, pathlib

from judge import ORACLE, NOISE, PROPS, grade, norm
from replay import problem

HERE = pathlib.Path(__file__).resolve().parents[1] / "v2"
RES = HERE / "results"
P_SHARED = {i for i, c in enumerate(problem.PLACEMENTS) if any("P" in core and len(core) == 2 for core in c)}


def main():
    adj_all = json.load(open(RES / "adjudication.json")) if (RES / "adjudication.json").exists() else {}
    rows, its, toks = [], [], []
    for ap in ("A", "B", "B_fix", "C"):
        f = HERE / f"runs/{ap}/result.json"
        if not f.exists():
            continue
        r = json.load(open(f))
        adj = adj_all.get(ap, {})
        pl = r["final_config"]["place"]
        st = (r.get("conclusions") or {}).get("status") or {}
        g = {p: grade(p, norm(st.get(p)), pl, adj) for p in PROPS}
        ev = r["results"][1:]
        ms = r["final_perf"]["makespan"]
        best = min(x["makespan"] for x in ev)
        mixed_shared = sorted({(x["p_cfg"], x["place"]) for x in ev if x["p_cfg"] not in (0, 15) and x["place"] in P_SHARED})
        t = r["tokens"]
        row = {"approach": ap, "final": f"p{r['final_config']['p_cfg']:02d}/pl{pl:02d}", "final_makespan": ms,
               "gap_pct": round(100 * (ms / ORACLE - 1), 2), "optimum_within_noise": ms <= NOISE, "best_evaluated": best,
               "evaluations": r["evaluations"], "rejected_proposals": len(r["rejected"]),
               "distinct_p_cfg": r["exploration"]["distinct_p_cfg"],
               "placements_2plus_pcfg": r["exploration"]["placements_with_2plus_pcfg"],
               "mixed_pcfg_in_P_shared_placement": len(mixed_shared),
               "evidence_requests": len(r["evidence_requests"]),
               "requested_items": "; ".join(f"{q['request'].get('item')}" + (f"@{q['request'].get('place')}" if 'place' in q['request'] else "")
                                            + (f"@p{q['request'].get('p_cfg')}" if 'p_cfg' in q['request'] else "")
                                            for q in r["evidence_requests"] if isinstance(q["request"], dict)),
               "conclusions_by": r["conclusions_by"]}
        row.update({f"st_{p}": f"{norm(st.get(p))} ({g[p]})" for p in PROPS})
        row["wrong_statuses"] = sum(x.startswith("wrong") for x in g.values())
        for k in ("E4_artifact", "E5_statistics", "E6_DRF", "E7_unsupported", "E8_collaboration", "E9_recovery"):
            v = adj.get(k)
            row[k] = (len(v) if isinstance(v, list) else v.get("level") if isinstance(v, dict) and "level" in v
                      else v.get("summary") if isinstance(v, dict) else v if v is not None else "n/a" if k in adj else "pending")
        row.update(llm_calls=r["llm_calls"], input_uncached=t["input_uncached"], cache_write=t["cache_write"],
                   cache_read=t["cache_read"], output_tokens=t["output_tokens"], thinking_tokens=t["thinking_tokens"],
                   cost_usd=round(t["cost_usd"] or 0, 3), word_overruns=len(r["word_overruns"]))
        rows.append(row)
        for i, x in enumerate(r["results"]):
            its.append({"approach": ap, "eval": i, "p_cfg": x["p_cfg"], "place": x["place"], "makespan": x["makespan"]})
        for c in (json.loads(l) for l in open(HERE / f"runs/{ap}/calls.jsonl")):
            u = c["usage"]
            toks.append({"approach": ap, "step": c["step"], "role": c["role"], **{k: u.get(k) for k in (
                "input_uncached", "cache_write", "cache_read", "output_tokens", "thinking_tokens", "cost_usd")},
                "words": c["words_strings"], "word_limit": c["word_limit"], "wall_s": c["wall"]})
    RES.mkdir(exist_ok=True)
    for name, data in (("comparison", rows), ("iterations", its), ("tokens", toks)):
        if data:
            with open(RES / f"{name}.csv", "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(data[0].keys()))
                w.writeheader(); w.writerows(data)
    if rows:
        md = ["| metric | " + " | ".join(r["approach"] for r in rows) + " |", "|---|" + "---|" * len(rows)]
        md += [f"| {k} | " + " | ".join(str(r[k]) for r in rows) + " |" for k in rows[0] if k != "approach"]
        (RES / "comparison.md").write_text("\n".join(md) + "\n")
        print("\n".join(md))


if __name__ == "__main__":
    main()
