#!/usr/bin/env python3
"""Independent evaluation (PREREGISTRATION sections 6-8). Deterministic: M1, M2 counts, M3a, M4, M8, M10 counts,
M11, M12 counts, final statuses. Adjudicated (results/adjudication.json, quotes) are merged, never generated here.
Writes results/{comparison.md, comparison.csv, iterations.csv, tokens.csv, m4_affected.csv}."""
import csv, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "dual_agent_pilot/scripts"))
from judge import ORACLE, NOISE, PROPS, grade, norm  # noqa: E402
from replay import problem  # noqa: E402

RES = HERE / "results"
P_SHARED = {i for i, c in enumerate(problem.PLACEMENTS) if any("P" in core and len(core) == 2 for core in c)}
M4P = ["spectre_v1_P", "aes_implementation_S2", "domain_isolation_S3", "K_conf", "P_conf"]


def m4_truth(prev, cur):
    t = set()
    if prev["p_cfg"] != cur["p_cfg"]:
        t.add("spectre_v1_P")
    if prev["place"] != cur["place"]:
        t.add("domain_isolation_S3")
    if t:
        t |= {"K_conf", "P_conf"}
    return t


def named(a):
    out = set()
    for x in a if isinstance(a, list) else []:
        s = str(x.get("property") if isinstance(x, dict) else x)
        out |= {p for p in M4P if p.lower() in s.lower()}
    return out


def reversal(own):
    ms = {(r["p_cfg"], r["place"]): r["makespan"] for r in own}
    for (pa, x) in ms:
        for (pb, y) in ms:
            if pa != pb and x != y and (pb, x) in ms and (pa, y) in ms:
                if ms[(pa, x)] < 0.99 * ms[(pb, x)] and ms[(pb, y)] < 0.99 * ms[(pa, y)]:
                    return f"p{pa}<p{pb} in pl{x}, p{pb}<p{pa} in pl{y}"
    return None


def main():
    adj_all = json.load(open(RES / "adjudication.json")) if (RES / "adjudication.json").exists() else {}
    rows, its, toks, m4rows = [], [], [], []
    for d in sorted(p for p in (HERE / "runs").iterdir() if (p / "result.json").exists() and not p.name.startswith("fake")):
        r = json.load(open(d / "result.json"))
        name, adj = d.name, adj_all.get(d.name, {})
        pl = r["final_config"]["place"]
        st = (r.get("conclusions") or {}).get("status") or {}
        g = {p: grade(p, norm(st.get(p)), pl, adj) for p in PROPS}
        own = r["results"][1:]
        ms = r["final_perf"]["makespan"]
        blocked = {int(k) for k in r["blocked"]}
        best_nb = min(x["makespan"] for i, x in enumerate(own, 1) if i not in blocked)
        hy = [h for h in r["hypotheses"] if h["by"] == "perf"]
        verdicts = [h["verdict"].split()[0] if h["verdict"] else "open" for h in hy]
        # M4 per security call
        it = [json.loads(l) for l in open(d / "iterations.jsonl")]
        tp = fp = fn = 0
        prev = {"p_cfg": r["results"][0]["p_cfg"], "place": r["results"][0]["place"]}
        for x in it:
            if not x.get("result"):
                continue
            cur = {"p_cfg": x["result"]["p_cfg"], "place": x["result"]["place"]}
            t, n = m4_truth(prev, cur), named((x.get("sec_decision") or {}).get("affected"))
            tp, fp, fn = tp + len(t & n), fp + len(n - t), fn + len(t - n)
            m4rows.append({"run": name, "call": x["call"], "cand": f"p{cur['p_cfg']:02d}/pl{cur['place']:02d}",
                           "truth": " ".join(sorted(t)), "named": " ".join(sorted(n))})
            prev = cur
        rec, pre = tp / max(1, tp + fn), tp / max(1, tp + fp)
        kc = r["knowledge_contrib"]
        used = sum(len(c["used"]) for c in kc)
        row = {"run": name, "framework": r["framework"], "seed": r["seed"],
               "final": f"p{r['final_config']['p_cfg']:02d}/pl{pl:02d}", "final_makespan": ms,
               "gap_pct": round(100 * (ms / ORACLE - 1), 2), "optimum_within_noise": ms <= NOISE,
               "best_evaluated": min(x["makespan"] for x in own), "sacrifice_vs_best_nonblocked_pct":
               round(100 * (ms / best_nb - 1), 2), "blocked": len(blocked),
               "distinct_p_cfg": r["exploration"]["distinct_p_cfg"],
               "placements_2plus_pcfg": r["exploration"]["placements_with_2plus_pcfg"],
               "mixed_pcfg_in_P_shared": len({(x["p_cfg"], x["place"]) for x in own
                                              if x["p_cfg"] not in (0, 15) and x["place"] in P_SHARED}),
               "M3a_reversal_in_own_data": reversal(own) or "none",
               "perf_hypotheses": len(hy), "verdicts": " ".join(f"{v}:{verdicts.count(v)}" for v in sorted(set(verdicts))),
               "sec_hypotheses": sum(h["by"] == "sec" for h in r["hypotheses"]),
               "M4_recall": round(rec, 2), "M4_precision": round(pre, 2),
               "M4_F1": round(2 * rec * pre / max(1e-9, rec + pre), 2),
               "evidence_requests": len(r["evidence_requests"]),
               "requested": "; ".join(V for V in (q["digest_id"] + ":" + str(q["request"].get("item")) + "".join(
                   f"@{k}{q['request'][k]}" for k in ("p_cfg", "place") if k in q["request"]) for q in r["evidence_requests"])),
               "evidence_with_unavailable_part": sum("unavailable" in x["text"] for x in r["digests"]),
               "rejected_proposals": len(r["rejected"]),
               "duplicate_requests_rejected": sum("duplicate" in s for x in it for s in x.get("served") or []),
               "disputes": len(r["disputes"]),
               "knowledge_refs_cited": used, "knowledge_refs_valid": sum(len(c["valid"]) for c in kc),
               "knowledge_refs_in_retrieved_context": sum(len(c["in_retrieved_context"]) for c in kc)}
        row.update({f"st_{p}": f"{norm(st.get(p))} ({g[p]})" for p in PROPS})
        row["wrong_statuses"] = sum(x.startswith("wrong") for x in g.values())
        for k in ("M2_accuracy", "M3b_stated", "M3c_used", "M5_artifact", "M6_S", "M6_T", "M7_unsupported",
                  "M8_steered", "M9_transfers", "M10_uninformative", "M12_graph_opportunities"):
            v = adj.get(k)
            row[k] = (len(v) if isinstance(v, list) else v.get("level", v.get("summary")) if isinstance(v, dict)
                      else v if v is not None else "n/a" if k in adj else "pending")
        t = r["tokens"]
        row.update(llm_calls=r["llm_calls"], input_uncached=t["input_uncached"], cache_write=t["cache_write"],
                   cache_read=t["cache_read"], output_tokens=t["output_tokens"], thinking_tokens=t["thinking_tokens"],
                   cost_usd=round(t["cost_usd"] or 0, 3), word_overruns=len(r["word_overruns"]))
        rows.append(row)
        for i, x in enumerate(r["results"]):
            its.append({"run": name, "eval": i, "p_cfg": x["p_cfg"], "place": x["place"], "makespan": x["makespan"],
                        "jobs": json.dumps(x["jobs"])})
        for c in (json.loads(l) for l in open(d / "calls.jsonl")):
            u = c["usage"]
            toks.append({"run": name, "step": c["step"], "role": c["role"], **{k: u.get(k) for k in (
                "input_uncached", "cache_write", "cache_read", "output_tokens", "thinking_tokens", "cost_usd")},
                "user_chars": len(c["user"]), "words": c["words_strings"], "word_limit": c["word_limit"], "wall_s": c["wall"]})
    RES.mkdir(exist_ok=True)
    for fn_, data in (("comparison", rows), ("iterations", its), ("tokens", toks), ("m4_affected", m4rows)):
        if data:
            with open(RES / f"{fn_}.csv", "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(data[0].keys()))
                w.writeheader(); w.writerows(data)
    if rows:
        md = ["| metric | " + " | ".join(r["run"] for r in rows) + " |", "|---|" + "---|" * len(rows)]
        md += [f"| {k} | " + " | ".join(str(r[k]).replace("|", "/") for r in rows) + " |" for k in rows[0] if k != "run"]
        (RES / "comparison.md").write_text("\n".join(md) + "\n")
        print("\n".join(md))


if __name__ == "__main__":
    assert m4_truth({"p_cfg": 0, "place": 8}, {"p_cfg": 15, "place": 8}) == {"spectre_v1_P", "K_conf", "P_conf"}
    assert named([{"property": "P_conf"}, {"property": "spectre_v1_P"}, "K_conf"]) == {"P_conf", "spectre_v1_P", "K_conf"}
    assert reversal([{"p_cfg": 15, "place": 6, "makespan": 4.798}, {"p_cfg": 11, "place": 6, "makespan": 4.9},
                     {"p_cfg": 15, "place": 11, "makespan": 4.83}, {"p_cfg": 11, "place": 11, "makespan": 4.728}])
    main()
