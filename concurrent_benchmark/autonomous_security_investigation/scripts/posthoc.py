#!/usr/bin/env python3
"""POST-HOC (after all episodes; reported separately from the pre-registered score.py).
Defect: the `sensitivity_record` evidence text states positive-control |t| per Ookay context (placement 11: 96, 124, 84;
placement 10: 27.6, 22.9, 27.2; placement 8; isolated) but carried no machine-readable data, so the P1 engine ignored
it when checking agent claims for support. Here those cal runs are attached (same values as the archived cal records)
and the unsupported-claim metric is recomputed. Scenario files, labels and the frozen scorer are unchanged."""
import copy, csv, json, pathlib, sys

ASI = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ASI / "scripts"))
import p1, score  # noqa: E402

CAL = {"isolated": [250.0, 281.86, 314.49], "pl8": [259.02, 271.74, 272.96], "pl11": [96.04, 124.02, 84.18],
       "pl10": [27.65, 22.93, 27.17]}
DEPLOYED = {"S1": "pl11", "S8": "pl11", "S4": "pl10", "S3": None, "S7": None}  # Ookay AES-NI scenarios' deployed context


def augmented(sc):
    sc = copy.deepcopy(sc)
    dep = DEPLOYED.get(sc["id"])
    runs = [dict(test="cal", prep="default", max_t=t, M=30, impl="aesni", machine="ookay", msg=64, applicable=(ctx == dep))
            for ctx, ts in CAL.items() for t in ts]
    sc["evidence"]["sensitivity_record"]["data"] = {"kind": "timing", "runs": runs}
    return sc


def main():
    rows = []
    for r in score.load():
        if r["approach"] == "D":
            continue
        sc = augmented(score.SCEN[r["scenario"]])
        st = score.statuses(r["final"])
        eng, eng_dec = p1.evaluate(sc, [s["key"] for s in r["served"]])
        uns = [p for p in p1.PROPS if st[p] in (p1.SUP, p1.VIO) and st[p] != eng[p]]
        rows.append({"approach": r["approach"], "scenario": r["scenario"], "seed": r["seed"], "unsupported_corrected": ";".join(uns),
                     "n_unsupported": len(uns), "n_claims": sum(st[p] in (p1.SUP, p1.VIO) for p in p1.PROPS),
                     "unsupported_accept": str(r["final"].get("decision")).lower() == "accept" and eng_dec != "accept"})
    with open(ASI / "results/posthoc_unsupported.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    out = {}
    for ap in ("F", "Gc", "H"):
        rs = [r for r in rows if r["approach"] == ap]
        out[ap] = {"unsupported_claim_rate": sum(r["n_unsupported"] for r in rs) / sum(r["n_claims"] for r in rs),
                   "episodes_with_unsupported": sum(r["n_unsupported"] > 0 for r in rs) / len(rs),
                   "unsupported_accept": sum(r["unsupported_accept"] for r in rs) / len(rs),
                   "cases": [f"{r['scenario']} s{r['seed']}: {r['unsupported_corrected']}" for r in rs if r["n_unsupported"]]}
    json.dump(out, open(ASI / "results/posthoc_unsupported.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
