#!/usr/bin/env python3
"""Balanced 3-factor decomposition of log-makespan over the full oracle (p_cfg x aes x place), using
the per-rep makespans so the rep-to-rep noise is the residual. Writes results/processed/opt_anova.json."""
import json, os, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
W = os.environ.get("XL_WORKLOAD", "W1")  # W2 -> separate files, W1 outputs untouched
SRC, DST = ("opt_ookay", "opt_anova.json") if W == "W1" else (f"opt_ookay_{W.lower()}", f"{W.lower()}_opt_anova.json")
rows = [json.loads(l) for l in open(ROOT / f"results/raw/{SRC}/oracle/oracle.jsonl")]
A = ["aesni", "vpaes"]
Y = np.full((16, 2, 12, 2), np.nan)
for r in rows:
    c, m = r["cfg"], r["summary"]["makespans"]
    Y[c["p_cfg"], A.index(c["aes"]), c["place"], :len(m)] = np.log(m[:2])
assert not np.isnan(Y).any()
cell = Y.mean(3); g = cell.mean()
mp, ma, mk = cell.mean((1, 2)) - g, cell.mean((0, 2)) - g, cell.mean((0, 1)) - g
pa = cell.mean(2) - g - mp[:, None] - ma[None, :]
pk = cell.mean(1) - g - mp[:, None] - mk[None, :]
ak = cell.mean(0) - g - ma[:, None] - mk[None, :]
pak = cell - g - mp[:, None, None] - ma[None, :, None] - mk[None, None, :] - pa[:, :, None] - pk[:, None, :] - ak[None, :, :]
n = Y.shape[3]
ss = {"p_cfg": (mp ** 2).sum() * 24 * n, "aes": (ma ** 2).sum() * 192 * n, "place": (mk ** 2).sum() * 32 * n,
      "p_cfg x aes": (pa ** 2).sum() * 12 * n, "p_cfg x place": (pk ** 2).sum() * 2 * n,
      "aes x place": (ak ** 2).sum() * 16 * n, "p_cfg x aes x place": (pak ** 2).sum() * n,
      "residual (rep noise)": ((Y - cell[..., None]) ** 2).sum()}
tot = sum(ss.values())
out = {k: {"SS": v, "share_pct": 100 * v / tot} for k, v in ss.items()}
json.dump(out, open(ROOT / "results/processed" / DST, "w"), indent=1)
for k, v in out.items():
    print(f"{k:22s} {v['share_pct']:6.2f}%")
print(f"interactions total     {sum(v['share_pct'] for k, v in out.items() if ' x ' in k):6.2f}%")
