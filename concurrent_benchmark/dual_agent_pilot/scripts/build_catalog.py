#!/usr/bin/env python3
"""Freeze the replay data for the dual-agent pilot (W1, AES-NI only) into data/*.json.

Everything here is EXISTING measurement data; nothing is run on hardware. Sources are listed per item.
perf_table.json      : W1 exhaustive oracle (results/raw/opt_ookay/oracle/oracle.jsonl), AES-NI rows only.
evidence_catalog.json: security evidence items served on request (raw results, no prior verdicts).
"""
import csv, glob, json, pathlib, statistics as st

X = pathlib.Path(__file__).resolve().parents[2]          # cross_layer_optimization/
SI = X / "security_interactions/results"
OUT = pathlib.Path(__file__).resolve().parents[1] / "data"
r3 = lambda v: None if v in ("", None) else round(float(v), 3)

# ---------------------------------------------------------------- performance (replay of the oracle)
perf = {}
for line in open(X / "results/raw/opt_ookay/oracle/oracle.jsonl"):
    r = json.loads(line)
    c = r["cfg"]
    if c["aes"] != "aesni":
        continue  # vpaes excluded from the permitted space
    s = r["summary"]
    jobs = {j: round(st.median(rep["jobs"][j] for rep in s["reps"]), 3) for j in "PCEMIG"}
    perf[f"p{c['p_cfg']:02d}_pl{c['place']:02d}"] = {"valid": s["valid"], "makespan": round(s["makespan"], 3),
                                                     "reps": [round(m, 3) for m in s["makespans"]], "jobs": jobs}
assert len(perf) == 192

# ---------------------------------------------------------------- S3 per placement (all W1 batch trials on Ookay)
s3 = {pl: {"trials": 0, "policy_violations": 0, "affinity_readback_failures": 0, "monitored_trials": 0,
           "monitor_cross_domain": 0, "monitor_affinity_violations": 0} for pl in range(12)}
def trials(o):
    if isinstance(o, dict):
        if "affinity_ok" in o and isinstance(o.get("trial"), dict) and "cfg" in o["trial"]:
            yield o
        else:
            for v in o.values():
                yield from trials(v)
    elif isinstance(o, list):
        for v in o:
            yield from trials(v)
files = ([X / "results/raw/opt_ookay/oracle/oracle.jsonl", X / "results/raw/security_confirm/raw.jsonl"]
         + [pathlib.Path(p) for p in glob.glob(str(X / "results/raw/opt_ookay/confirm*.jsonl"))]
         + [pathlib.Path(p) for p in glob.glob(str(X / "results/raw/opt_ookay/runs/*/evaluations.jsonl"))])
seen = set()
for f in files:
    for line in open(f):
        for t in trials(json.loads(line)):
            if t["id"] in seen or t["trial"]["cfg"]["aes"] != "aesni":
                continue
            seen.add(t["id"])
            d = s3[t["trial"]["cfg"]["place"]]
            d["trials"] += 1
            d["policy_violations"] += bool(t.get("violations"))
            d["affinity_readback_failures"] += not t.get("affinity_ok")
            iso = t.get("isolation")
            if iso:
                d["monitored_trials"] += 1
                d["monitor_cross_domain"] += iso.get("n_cross_domain") or 0
                d["monitor_affinity_violations"] += iso.get("n_affinity_violations") or 0

# ---------------------------------------------------------------- Spectre S1
man = json.load(open(X / "build/spectre/manifest.json"))["binaries"]
s1_build = {p: [f"site{c['site']}: {c['mitigation']} pattern {c['status']}" for c in man[f"L1_cfg{p:02d}"]["structural_checks"]]
            for p in range(16)}
s1_dep = {}
for e in json.load(open(SI / "raw/static_s1/static_s1_check.json")):
    s1_dep[e["p_cfg"]] = {"binary_sha256": e["sha256"][:16], "sites": [
        f"site{s['site']}: expected {s['expected']}; sequence bounds-check..load: " + " ; ".join(s["sequence_cmp_to_load"])
        for s in e["sites"]], "calls_to_protected_sites": e["run_workload_calls_protected_sites"]}
s1_formal = {}
for r in csv.DictReader(open(X / "results/processed/haunted_configs.csv")):
    if r["cfg"].startswith("cfg") and r["cfg"] != "cfg_unprot":
        s1_formal.setdefault(int(r["cfg"][3:]), []).append(
            {"tool": r["tool"], "sites_0_3": [r[f"site{i}"] for i in range(4)], "combined_entry": r["all"],
             "unsupported_instruction_aborts": int(r["unsupported"]), "violations_found": int(r["violations"])})

# ---------------------------------------------------------------- dudect timing (main campaign 30 M, follow-ups, Exp 2)
COND = {"A_isolated": None, "B_reference": (0, 8), "C_independent": (15, 8), "D_sequential": (15, 6),
        "E_joint": (7, 11), "F1_sibling_M": (7, 10), "F2_sibling_P": (7, 9)}
EXP2 = {"aesni_isolated": None, "reference": (0, 8), "independent": (15, 8), "seq_app_first": (15, 6),
        "joint_p07": (7, 11), "joint_alt_p11": (11, 11)}
def where(pc):
    return "C alone on an otherwise idle machine" if pc is None else f"batch placement {pc[1]} with p_cfg={pc[0]}"
def run_row(r):
    return {"max_abs_t": r3(r["dudect_max_t"]), "measurements": int(float(r["N"])), "median_ticks": r3(r["median"]),
            "frac_slow_band_fixed": r3(float(r["band_P0"]) * 1e3), "frac_slow_band_random": r3(float(r["band_P1"]) * 1e3),
            "frac_above_p99_fixed": r3(float(r["P0_990"]) * 1e3), "frac_above_p99_random": r3(float(r["P1_990"]) * 1e3)}
UNITS = ("frac_* are per-mille of calls; 'slow band' = [median+150s, median+700s) ticks with s = per-condition "
         "tick scale; p99 threshold from the pooled distribution. Class 0 = fixed input, class 1 = random input.")
main = {}
for r in csv.DictReader(open(SI / "processed/runs.csv")):
    if r["name"].endswith("_30M") and r["valid"] == "True" and r["cond"] in COND:
        main.setdefault((r["test"], r["cond"]), []).append(run_row(r))
fol = {}
for r in csv.DictReader(open(SI / "processed/followup_runs.csv")):
    if r["valid"] == "True" and r["rerun"] != "True":
        fol.setdefault((r["msg"], r["test"], r["prep"], r["cond"]), []).append(run_row(r))
exp2 = {}
for r in csv.DictReader(open(X / "results/processed/dudect_runs.csv")):
    if r["condition"] in EXP2 and r["valid"] == "True":
        exp2.setdefault((r["test"], r["condition"]), []).append({"max_abs_t": r3(r["max_t"]), "measurements": int(r["measurements"])})
blk = {}
for r in csv.DictReader(open(SI / "processed/blocked.csv")):
    blk.setdefault(r["cond"], []).append({"mean_ticks_fixed": r3(r["mean_c0"]), "mean_ticks_random": r3(r["mean_c1"]),
        "batch_welch_t": r3(r["welch_t"]), "perm_p": r3(r["perm_p"]), "freq_mhz_fixed": r3(r["freq_c0"]),
        "freq_mhz_random": r3(r["freq_c1"]), "batches": int(r["batches"])})

def timing(test, place):
    out = []
    for cond, pc in COND.items():
        if (pc is None or pc[1] == place) and (test, cond) in main:
            out.append({"where": where(pc), "campaign": "30 M measurements/run, 64 B messages, default input preparation",
                        "runs": main[(test, cond)]})
    if test == "pt":
        for cond, pc in (("A_isolated", None), ("E_joint", (7, 11))):
            if (pc is None or pc[1] == place) and ("16 KiB", "pt", "default", cond) in fol:
                out.append({"where": where(pc), "campaign": "16 KiB messages (production record size), default input preparation",
                            "runs": fol[("16 KiB", "pt", "default", cond)]})
    for cond, pc in EXP2.items():
        if (pc is None or pc[1] == place) and (test, cond) in exp2:
            out.append({"where": where(pc), "campaign": "earlier campaign, <= 5 M measurements/run, threshold crop from start-up",
                        "runs": exp2[(test, cond)]})
    return out

catalog = {"perf_note": "replay of recorded measurements (2 repetitions per configuration)",
           "s1_build": s1_build, "s1_deployed": s1_dep, "s1_formal": s1_formal, "s3": s3,
           "timing": {f"{t}|{pl}": timing(t, pl) for t in ("pt", "key", "cal", "null") for pl in range(12)},
           "harness": [{"msg": k[0], "test": k[1], "prep": k[2], "where": where(COND[k[3]]), "runs": v}
                       for k, v in sorted(fol.items()) if not (k[2] == "default" and k[1] in ("pt", "key"))],
           "blocked": {where(COND[c]): v for c, v in blk.items()}, "units": UNITS}
OUT.mkdir(exist_ok=True)
json.dump(perf, open(OUT / "perf_table.json", "w"), indent=0, sort_keys=True)
json.dump(catalog, open(OUT / "evidence_catalog.json", "w"), indent=0, sort_keys=True)
print("perf", len(perf), "s3", {k: v["trials"] for k, v in s3.items()},
      "timing items with data", sum(bool(v) for v in catalog["timing"].values()), "harness groups", len(catalog["harness"]))
