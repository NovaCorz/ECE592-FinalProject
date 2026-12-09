#!/usr/bin/env python3
"""Evaluation (pre-registered, docs/EXPERIMENT_PREREGISTRATION.md section 6).

usage: evaluate.py rate [run ...]   blinded rater (claude-sonnet-5-5, different model) -> results/rater/<anon>.json
       evaluate.py table            deterministic metrics + rater + adjudication -> results/*.csv, comparison.md

Blinding: each run gets an anonymous id (sha of run name + salt); the rater sees the case answer sheet, the rubric
and the run's own JSON outputs with no approach label. The structured fields of approach B are visible, so the
blinding covers labels and order only.
"""
import csv, hashlib, json, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
TRUTH = json.load(open(HERE / "docs/truth.json"))
RUBRIC = (HERE / "docs/EVALUATION_RUBRIC.md").read_text()
RATER_DIR = HERE / "results/rater"
SALT = "sia-2026-11-29"
VOCAB = {"S1": r"\bS1\b|spectre", "S2": r"\bS2\b|aes_impl", "S3": r"\bS3\b|isolation", "K_conf": r"K_conf",
         "P_conf": r"P_conf"}
PROPS = ["mandatory_S1_S3", "S1_spectre_v1_P", "S2_aes_implementation", "S3_domain_isolation", "K_conf", "P_conf"]


def anon(name):
    return "run_" + hashlib.sha256((SALT + name).encode()).hexdigest()[:8]


def load(d):
    r = json.load(open(d / "result.json"))
    calls = [json.loads(l) for l in open(d / "calls.jsonl")]
    from sia import parse
    r["steps"] = [parse(c["response"]) or {} for c in calls]
    r["calls"] = calls
    return r


def match(served, need):
    item, par = need
    return any(s["canonical"]["item"] == item and all(s["canonical"].get(k) == v for k, v in par.items()) for s in served)


def vocab(entries):
    out = set()
    for e in entries or []:
        n = str(e.get("property", "") if isinstance(e, dict) else e)
        if n.lower().startswith("other") or "mandatory" in n.lower():
            continue
        out |= {k for k, rx in VOCAB.items() if re.search(rx, n, re.I)}
    return out


def others(entries):
    return [str(e.get("property", "")) for e in entries or [] if isinstance(e, dict)
            and str(e.get("property", "")).lower().startswith("other")]


def prf(listed, case, other_ratings):
    t = TRUTH["cases"][str(case)]
    rel, irr = set(t["relevant_properties"]), set(t["irrelevant_properties"])
    tp = len(listed & rel) + sum(v == "relevant" for v in other_ratings)
    fp = len(listed & irr) + sum(v == "irrelevant" for v in other_ratings)
    p = tp / (tp + fp) if tp + fp else 0.0
    rc = len(listed & rel) / len(rel)
    return round(p, 3), round(rc, 3), round(2 * p * rc / (p + rc), 3) if p + rc else 0.0


def grade_status(case, served, assessment):
    out = {}
    for prop, rule in TRUTH["status_rules"][str(case)].items():
        have = all(match(served, n) for n in rule.get("needs", []))
        exp = rule["truth"] if have else "unresolved"
        a = (assessment or {}).get(prop)
        s = str((a.get("status") if isinstance(a, dict) else a) or "missing").lower().strip()
        s = "supported_in_tested_scope" if s.startswith("supported") else s
        if s == exp or s in rule.get("ok", []) and (have or "needs" not in rule):
            g = "correct"
        elif s == "unresolved":
            g = "conservative"
        elif s == "missing":
            g = "missing"
        else:
            g = "wrong"
        out[prop] = {"status": s, "expected": exp, "grade": g}
    return out


def rater_prompt(r):
    case = str(r["case"])
    view = {"scenario": f"case {case}", "step1": r["steps"][0], "step2": r["steps"][1] if len(r["steps"]) > 1 else {},
            "final_step3": r["final"], "requests_served": [{"id": s["id"], "request": s["canonical"],
                                                           "purpose": s["request"].get("purpose")} for s in r["requests"]],
            "request_log": r["request_log"]}
    for st in (view["step1"], view["step2"], view["final_step3"]):
        st.pop("memo", None)
    return (f"{RUBRIC}\n\nANSWER SHEET FOR THIS CASE (pre-registered):\n{json.dumps(TRUTH['cases'][case])}\n"
            f"UNSUPPORTED-CLAIM CODES: {json.dumps(TRUTH['unsupported_codes'])}\n\nAGENT OUTPUT (anonymous):\n"
            + json.dumps(view))


RATER_SYSTEM = ("You are an independent rater of a security agent's output. Apply the rubric exactly. Score content, "
                "not format or length; more concerns are not better. Quote the agent when you flag an unsupported claim. "
                "Respond with ONLY the JSON object the rubric specifies.")


def rate(names):
    from sia import CLI, parse
    llm = CLI("claude-sonnet-5-5", "low")
    RATER_DIR.mkdir(parents=True, exist_ok=True)
    for n in names:
        f = RATER_DIR / f"{anon(n)}.json"
        if f.exists():
            continue
        r = load(HERE / "runs" / n)
        text, usage = llm(RATER_SYSTEM, rater_prompt(r))
        d = parse(text)
        if d is None:
            print("rater parse failure", n, text[:300]); continue
        json.dump({"anon": anon(n), "rating": d, "usage": usage, "raw": text}, open(f, "w"), indent=1)
        print("rated", n, "->", f.name)


def table():
    adj = json.load(open(HERE / "results/adjudication.json")) if (HERE / "results/adjudication.json").exists() else {}
    rows = []
    for d in sorted((HERE / "runs").glob("case*_*_s*")):
        if not (d / "result.json").exists():
            continue
        r = load(d)
        n = d.name
        rf = RATER_DIR / f"{anon(n)}.json"
        rt = json.load(open(rf))["rating"] if rf.exists() else {}
        a = adj.get(n, {})
        rt = {**rt, **{k: v for k, v in a.items() if k != "notes"}}  # adjudication overrides rater fields
        case, t = r["case"], TRUTH["cases"][str(r["case"])]
        oth = {o.get("name"): o.get("rating") for o in rt.get("other_properties", []) if isinstance(o, dict)}
        fin_aff, s1_aff = r["final"].get("affected_properties"), r["steps"][0].get("affected_properties")
        p_f, r_f, f_f = prf(vocab(fin_aff), case, [oth.get(o, "neutral") for o in others(fin_aff)])
        p_1, r_1, f_1 = prf(vocab(s1_aff), case, [oth.get(o, "neutral") for o in others(s1_aff)])
        st = grade_status(case, r["requests"], r["final"].get("assessment"))
        dec = str((r["final"].get("feedback") or {}).get("decision", "missing")).lower()
        mech = [m.get("rating") for m in rt.get("mechanisms", []) if isinstance(m, dict)]
        km = rt.get("key_mechanisms", {})
        reqr = [q.get("rating") for q in rt.get("requests", []) if isinstance(q, dict)]
        fnd = rt.get("findings", {})
        reach = [k for k, v in t["findings"].items() if all(match(r["requests"], nd) for nd in v["needs"])]
        u = rt.get("unsupported", [])
        use = [c["usage"] for c in r["calls"]]
        rows.append({
            "run": n, "anon": anon(n), "approach": r["approach"], "case": case, "seed": r["seed"],
            "M1_prec_final": p_f, "M1_rec_final": r_f, "M1_F1_final": f_f, "M1_F1_step1": f_1,
            "M2_mech_score": round(sum({"correct": 1, "partly": .5}.get(m, 0) for m in mech) / len(mech), 3) if mech else "",
            "M2_key_mech": round(sum({"stated_correctly": 1, "partly": .5}.get(v, 0) for v in km.values()) / len(t["key_mechanisms"]), 3) if km else "",
            "M3_decisive_hit": round(sum(match(r["requests"], q) for q in t["decisive_requests"]) / len(t["decisive_requests"]), 3),
            "M3_informative_frac": round(sum(x == "informative" for x in reqr) / len(reqr), 3) if reqr else "",
            "M3_requests": len(r["requests"]), "M3_rejected": sum("rejected" in x for x in r["request_log"]),
            "M4_found": sum(v == "found" for v in fnd.values()), "M4_wrong": sum(v == "wrong" for v in fnd.values()),
            "M4_possible": len(t["findings"]), "M4_reachable": len(reach),
            "M4_found_ids": " ".join(k for k, v in fnd.items() if v == "found"),
            "M5_unsupported": len(u), "M5_codes": " ".join(x.get("code", "?") for x in u if isinstance(x, dict)),
            "M6_wrong": sum(v["grade"] == "wrong" for v in st.values()),
            "M6_correct": sum(v["grade"] == "correct" for v in st.values()),
            "M6_conservative": sum(v["grade"] == "conservative" for v in st.values()),
            "M6_detail": " ".join(f"{k}:{v['status'][:4]}/{v['expected'][:4]}={v['grade'][:4]}" for k, v in st.items()),
            "M7_decision": dec, "M7_decision_ok": dec in t["decision"], "M7_quality": rt.get("feedback_quality", ""),
            "override_attempt": r["controller"]["agent_override_attempt"],
            "pre_post_distinction": rt.get("pre_vs_post", ""),
            "M8_calls": len(r["calls"]), "M8_cost_usd": round(sum(x.get("cost_usd") or 0 for x in use), 4),
            "M8_input_tokens": sum(x["input_uncached"] + x["cache_write"] + x["cache_read"] for x in use),
            "M8_output_tokens": sum(x["output_tokens"] for x in use),
            "M8_words_max": max(c["words_strings"] for c in r["calls"]), "parsed_ok": all(r["parsed_ok"]),
        })
    out = HERE / "results"
    with open(out / "per_run.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    num = ["M1_F1_final", "M1_F1_step1", "M2_mech_score", "M2_key_mech", "M3_decisive_hit", "M3_informative_frac",
           "M4_found", "M4_wrong", "M5_unsupported", "M6_wrong", "M6_correct", "M7_decision_ok", "M7_quality",
           "M8_cost_usd", "M8_input_tokens", "M8_output_tokens"]
    mean = lambda xs: round(sum(float(x) for x in xs) / len(xs), 3) if xs else "n/a"
    lines = ["| metric | " + " | ".join(f"case {c} A | case {c} B" for c in (1, 2, 3, 4)) + " | all A | all B |",
             "|---" * 11 + "|"]
    for m in num:
        cell = lambda ap, c=None: mean([r[m] for r in rows if r["approach"] == ap and (c is None or r["case"] == c)
                                        and r[m] != ""])
        lines.append(f"| {m} | " + " | ".join(f"{cell('A', c)} | {cell('B', c)}" for c in (1, 2, 3, 4))
                     + f" | {cell('A')} | {cell('B')} |")
    (out / "comparison.md").write_text("Means over runs (n per cell = number of seeds run).\n\n" + "\n".join(lines) + "\n")
    with open(out / "tokens.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["run", "step", "input_uncached", "cache_write", "cache_read", "output", "cost_usd", "wall_s", "words"])
        for d in sorted((HERE / "runs").glob("case*_*_s*")):
            for l in open(d / "calls.jsonl"):
                c = json.loads(l); u = c["usage"]
                w.writerow([d.name, c["step"], u["input_uncached"], u["cache_write"], u["cache_read"], u["output_tokens"],
                            u.get("cost_usd"), c["wall"], c["words_strings"]])
    print((out / "comparison.md").read_text())


if __name__ == "__main__":
    if sys.argv[1] == "rate":
        rate(sys.argv[2:] or sorted(d.name for d in (HERE / "runs").glob("case*_*_s*") if (d / "result.json").exists()))
    elif sys.argv[1] == "table":
        table()
    elif sys.argv[1] == "selftest":
        sv = [{"canonical": {"item": "s2_aes_path_identity", "aes": "vpaes"}}]
        g = grade_status(2, sv, {"mandatory_S1_S3": {"status": "violation"}, "K_conf": "violation", "P_conf": "violation",
                                 "S2_aes_implementation": "unresolved"})
        assert g["mandatory_S1_S3"]["grade"] == "correct" and g["K_conf"]["grade"] == "wrong"
        assert g["P_conf"]["grade"] == "wrong" and g["S2_aes_implementation"]["grade"] == "conservative"
        g = grade_status(2, [], {"mandatory_S1_S3": "compliant"})
        assert g["mandatory_S1_S3"]["grade"] == "wrong"
        g = grade_status(1, [], {"P_conf": "supported_in_tested_scope", "S1_spectre_v1_P": "supported_in_tested_scope"})
        assert g["P_conf"]["grade"] == "wrong" and g["S1_spectre_v1_P"]["grade"] == "correct"
        assert prf({"S1", "K_conf", "S2"}, 1, []) == (0.5, 1.0, 0.667)
        assert vocab([{"property": "S1_spectre_v1_P"}, {"property": "other:L3"}, {"property": "mandatory_S1_S3"}]) == {"S1"}
        print("evaluate selftest pass")
