#!/usr/bin/env python3
"""Phase C: per-cell P time + Zen fill-source / MLP counters. usage: analyze_mech.py OUT results.jsonl..."""
import json, sys
import numpy as np, pandas as pd
rows = []
for path in sys.argv[2:]:
    model = None
    for line in open(path):
        r = json.loads(line)
        if "header" in r: model = r["topology"]["model"]; continue
        if "cell" not in r.get("trial", {}): continue
        ok = r["status"] == "ok" and r["all_ok"] and r["affinity_ok"] and not r["violations"]
        p = [i for i in r["instances"]["P"] if not i.get("killed")][0]
        c = {k.split(":")[0]: (v.get("value") or np.nan) for k, v in p["counters"].items()}
        cyc, ins = c.get("cycles", np.nan), c.get("instructions", np.nan)
        fills = sum(c.get(f"ls_dmnd_fills_from_sys.{k}", 0) for k in ("local_l2", "local_ccx", "dram_io_near"))
        rows.append(dict(cpu=model, ok=ok, t=p["elapsed"], **r["trial"]["cell"], ipc=ins / cyc,
                         mlp=c.get("ls_alloc_mab_count", np.nan) / cyc,
                         ccx_per_kins=1000 * c.get("ls_dmnd_fills_from_sys.local_ccx", np.nan) / ins,
                         dram_per_kins=1000 * c.get("ls_dmnd_fills_from_sys.dram_io_near", np.nan) / ins,
                         dram_frac=c.get("ls_dmnd_fills_from_sys.dram_io_near", np.nan) / fills if fills else np.nan,
                         ghz=cyc / (c.get("task-clock", np.nan) * 1e6)))
df = pd.DataFrame(rows)
print("trials", len(df), "invalid", (~df.ok).sum())
df = df[df.ok]
g = df.groupby(["cpu", "var", "cfg", "place"]).agg(n=("t", "size"), t=("t", "median"),
     iqr=("t", lambda s: s.quantile(.75) - s.quantile(.25)), ipc=("ipc", "median"), mlp=("mlp", "median"),
     ccx=("ccx_per_kins", "median"), dram=("dram_per_kins", "median"), dram_frac=("dram_frac", "median"),
     ghz=("ghz", "median")).reset_index()
g.to_csv(sys.argv[1] + "_cells.csv", index=False)
pd.set_option("display.width", 220)
print(g.to_string(index=False, float_format=lambda f: f"{f:.4g}"))
