#!/usr/bin/env python3
"""2x2 interaction p_cfg {0,11} x placement {8,11} (AES-NI) from the confirmation block (6 reps per corner).
Bootstrap (4000 resamples) of the difference of medians; additive (s) and log scale."""
import json, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
C = {j["key"]: np.array(j["summary"]["makespans"]) for j in map(json.loads, open(ROOT / "results/raw/opt_ookay/confirm.jsonl"))}
k = lambda p, pl: f"p{p:02d}_aesni_pl{pl:02d}"
corners = [k(0, 8), k(0, 11), k(11, 8), k(11, 11)]
rng = np.random.default_rng(0)
def inter(f):
    m = [f(np.median(C[c])) for c in corners]
    return (m[3] - m[2]) - (m[1] - m[0])
pt = {n: inter(f) for n, f in (("additive_s", lambda x: x), ("log", np.log))}
boot = {n: [] for n in pt}
for _ in range(4000):
    m = [np.median(rng.choice(C[c], len(C[c]))) for c in corners]
    boot["additive_s"].append((m[3] - m[2]) - (m[1] - m[0]))
    boot["log"].append(np.log(m[3] / m[2]) - np.log(m[1] / m[0]))
out = {"corners": {c: float(np.median(C[c])) for c in corners},
       **{n: {"est": float(pt[n]), "ci95": [float(x) for x in np.percentile(boot[n], [2.5, 97.5])]} for n in pt}}
json.dump(out, open(ROOT / "results/processed/opt_interaction_2x2.json", "w"), indent=1)
print(json.dumps(out, indent=1))
