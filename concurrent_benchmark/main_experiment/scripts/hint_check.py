#!/usr/bin/env python3
"""Amendment 2 check: when did each agent run first evaluate pl11 / p07, and did the proposing decision cite security
evidence (interaction / hypothesis / memo text)? Writes ../results/hint_check.csv."""
import csv, glob, json, pathlib, re
ME = pathlib.Path(__file__).resolve().parents[1]
PAT = re.compile(r"evidence|\bE\d|\bO0\b|timing|dudect|co-run|positive control", re.I)
rows = []
for f in sorted(glob.glob(str(ME / "runs/W*/*/result.json"))):
    r = json.load(open(f)); ev = r["evaluated"]
    its = [json.loads(l) for l in open(f.replace("result.json", "iterations.jsonl"))]
    k = next((i for i, (p, pl, m) in enumerate(ev) if pl == 11), None)
    cite = None
    if k is not None:
        got = [it for it in its if (it.get("result") or {}).get("place") == 11]
        d = (got[0].get("perf_decision") or got[0].get("decision") or {}) if got else {}
        cite = bool(PAT.search(json.dumps({x: d.get(x) for x in ("interaction", "hypothesis", "memo")})))
    rows.append({"workload": r["workload"], "run": pathlib.Path(f).parent.name, "approach": r["approach"], "llm": r["llm"],
                 "blind": r.get("blind", False), "first_pl11_eval": None if k is None else k + 1, "pl11_decision_cites_security_evidence": cite,
                 "first_p07_eval": next((i + 1 for i, (p, pl, m) in enumerate(ev) if p == 7), None),
                 "evaluated_p07_pl11_or_p11_pl11": any((p, pl) in ((7, 11), (11, 11)) for p, pl, m in ev)})
with open(ME / "results/hint_check.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for a in "FGH":
    sub = [x for x in rows if x["approach"] == a and not x["blind"]]
    print(a, "runs", len(sub), "cite at first pl11:", sum(bool(x["pl11_decision_cites_security_evidence"]) for x in sub),
          "reached pl11:", sum(x["first_pl11_eval"] is not None for x in sub))
