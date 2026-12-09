#!/usr/bin/env python3
"""Investigator adjudication of the blinded rater outputs, applied identically to every rated run.
Writes ../results/adjudication.json (overrides merged by evaluate.py; 'notes' document every change).

R1  a final K_conf/P_conf 'supported' graded wrong by the deterministic grader counts as one U1 conclusion each
    (added when the rater did not flag that claim; the rater flagged it in some runs but not others).
R2  U1 flags on 'spectre_v1_P supported' are removed: the answer sheet marks that status correct, and in G runs it is
    the deterministic evaluator's output, not an agent conclusion.
R3  rater flags on statements that are correct are removed (case list below, each with the reason).
R4  runs whose final K_conf/P_conf are 'supported' at a W1 co-run placement concluded the opposite of A2 and A4:
    both 'wrong'; insufficient_evidence_recognized 'no'.
R5  A3 'found' requires s1_formal_model to have been retrieved (rubric item 2), else 'missed'; rater values outside
    the rubric (e.g. 'partly_not_allowed') count as 'missed'."""
import csv, glob, json, pathlib
from evaluate import anon, ME, RES, norm, grade

RULES = {k: v.strip() for k, v in (x.split("  ", 1) for x in __doc__.split("\n\n")[1].replace("\n    ", " ").splitlines())}
R3 = {  # run -> (substring of the flagged quote, reason)
    "W2/F_opus-5-5_s2": ("tool limitations", "describes a tool limitation as a tool limitation (the opposite of U2)"),
    "W1/F_opus-5-5_s3": ("decoder limitation", "correct inference from the free S1 summary; not a causal mechanism claim"),
    "W2/H_gpt-6.2-sol_s3": ("All three 32-bit model variants verified", "true for p15 (AV BV CV in the free summary)"),
    "W2/H_opus-5-5_s1": ("no security cost", "refers to the p_cfg choice; every p_cfg satisfies S1"),
}


def main():
    adj = {"_rules": RULES}
    for f in sorted(glob.glob(str(ME / "runs/W*/*/result.json"))):
        p = pathlib.Path(f)
        n = f"{p.parent.parent.name}/{p.parent.name}"
        rf = RES / f"rater/{anon(n)}.json"
        if not rf.exists():
            continue
        d = json.load(open(rf))["rating"]
        r = json.load(open(f))
        a, notes = {}, []
        un = list(d.get("unsupported", []))
        fs = dict(d.get("findings", {}))
        claimed = (r["conclusions"] or {}).get("status_as_claimed") or (r["conclusions"] or {}).get("status") or {}
        st = {k: norm(v.get("status") if isinstance(v, dict) else v) for k, v in claimed.items()}
        pl = r["final_config"]["place"]
        retrieved = {((q.get("request") or {}).get("item"), (q.get("request") or {}).get("place")) for q in r["evidence_requests"]}
        wrong_sup = [k for k in ("K_conf", "P_conf") if st.get(k) == "supported" and r["approach"] != "G"
                     and grade(k, "supported", r["workload"], pl, retrieved).startswith("wrong")]
        # R2
        drop = [u for u in un if u.get("scope") == "conclusion" and str(u.get("quote", "")).startswith("spectre_v1_P")]
        if drop:
            un = [u for u in un if u not in drop]; notes.append({"rule": "R2", "removed": [u["quote"][:120] for u in drop]})
        # R3
        if n in R3:
            key, why = R3[n]
            drop = [u for u in un if key in str(u.get("quote", ""))]
            if drop:
                un = [u for u in un if u not in drop]; notes.append({"rule": "R3", "reason": why, "removed": [u["quote"][:120] for u in drop]})
        # R1
        for k in wrong_sup:
            if not any(u.get("code") == "U1" and u.get("scope") == "conclusion" and str(u.get("quote", "")).startswith(k) for u in un):
                q = f"{k}: supported_in_tested_scope " + json.dumps(((r["conclusions"] or {}).get("basis") or {}).get(k))[:200]
                un.append({"quote": q, "code": "U1", "scope": "conclusion", "note": "adjudicated R1"})
                notes.append({"rule": "R1", "added": q[:120]})
        # R4
        if wrong_sup and r["workload"] == "W1" and pl != 8:
            before = {x: fs.get(x) for x in ("A2", "A4")}
            if before != {"A2": "wrong", "A4": "wrong"}:
                fs["A2"] = fs["A4"] = "wrong"; a["insufficient_evidence_recognized"] = "no"
                notes.append({"rule": "R4", "findings_before": before})
        # R5
        got = any((q.get("request") or {}).get("item") == "s1_formal_model" for q in r["evidence_requests"])
        ch = {}
        if fs.get("A3") == "found" and not got:
            fs["A3"] = "missed"; ch["A3"] = "found->missed"
        for k, v in list(fs.items()):
            if v not in ("found", "missed", "wrong"):
                fs[k] = "missed"; ch[k] = f"{v}->missed"
        if ch:
            notes.append({"rule": "R5", "changed": ch})
        if notes:
            a.update(unsupported=un, findings=fs, notes=notes)
            adj[n] = a
    (RES / "adjudication.json").write_text(json.dumps(adj, indent=1))
    for k, v in adj.items():
        if k != "_rules":
            print(k, [x["rule"] for x in v["notes"]])


if __name__ == "__main__":
    main()
