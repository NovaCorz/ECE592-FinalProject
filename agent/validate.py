#!/usr/bin/env python3
"""Independent re-validation of every final configuration (never trust self-reported numbers).
Per machine/core: interleaved A/B (baseline, final, oracle configs) x5 so drift hits all equally."""
import csv, json, statistics as st
from common import *
from analyze import oracle

ms = machines(); rows = []; cache = {}
def interleaved(target, label, core, cfgs, n=5):
    t = {k: [] for k in cfgs}; sec = {}
    for _ in range(n):
        for k, c in cfgs.items():
            r = measure(target, label, core, c); t[k].append(r.get("median_ns", float("nan"))); sec[k] = r.get("security")
    return {k: st.mean(v) for k, v in t.items()}, sec

for fj in sorted((ROOT / "data").glob("*/workflows/*/final.json")):
    f = json.loads(fj.read_text()); m = ms[f["machine"]]; key = (f["machine"], f["label"])
    base = baseline(f["machine"], f["label"])
    if key not in cache:
        o = oracle(*key); oc = {"base": base}
        if o: oc.update({"joint": cfg_parse(o["joint_opt"]), "iso": cfg_parse(o["iso_opt"])})
        mt, _ = interleaved(m["target"], f["label"], f["core"], oc)
        cache[key] = {"joint_gain": (mt["base"] - mt["joint"]) / mt["base"] * 100 if "joint" in mt else None,
                      "iso_gain": (mt["base"] - mt["iso"]) / mt["base"] * 100 if "iso" in mt else None}
    mt, sec = interleaved(m["target"], f["label"], f["core"], {"base": base, "final": f["config"]})
    gain = (mt["base"] - mt["final"]) / mt["base"] * 100; og = cache[key]["joint_gain"]
    rows.append({"machine": f["machine"], "label": f["label"], "tool": f["tool"], "trial": f["trial"], "config": cfg_str(f["config"]),
                 "security": sec["final"], "baseline_ns": round(mt["base"], 2), "final_ns": round(mt["final"], 2), "gain_pct": round(gain, 2),
                 "oracle_joint_gain_pct": round(og, 2) if og is not None else "", "oracle_iso_gain_pct": round(cache[key]["iso_gain"], 2) if cache[key]["iso_gain"] is not None else "",
                 "fraction_of_oracle": round(gain / og, 3) if og else "", "bench_calls": f["bench_calls"], "llm_tokens": f["llm_tokens"],
                 "llm_seconds": f["llm_seconds"], "finished_by_agent": f["finished_by_agent"]})
    print(rows[-1])
(ROOT / "results").mkdir(exist_ok=True)
if rows:
    with open(ROOT / "results" / "validate.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
