#!/usr/bin/env python3
"""Re-derives the numbers corrected in docs/CORRECTIONS.md from the expansion campaign's raw data and result JSON."""
import collections, json, pathlib, sys
import numpy as np

EXP = pathlib.Path(__file__).resolve().parents[2] / "expansion_campaign"
sys.path.insert(0, str(EXP / "scripts"))
import camp  # noqa: E402

camp.CAMP = EXP
A = json.load(open(EXP / "results/A_summary.json"))
D = json.load(open(EXP / "results/D_summary.json"))
Cs = json.load(open(EXP / "results/screen_C_upgrade.json"))
recs = [x for x in camp.XE.jl_read(EXP / "raw/D.jsonl")]
cells = collections.Counter(x["trial"]["ckey"] for x in recs if camp.valid(x))
print(f"1. D: {len(recs)} records, {sum(cells.values())} valid, {len(cells)} cells, reps/cell {set(cells.values())}")
print("2. gap -> runtime reduction (independent vs joint)")
for s, r in [(s, A[s]) for s in ("W1", "MEM", "CMP", "CRY", "DOM")] + [("D-" + e, D[e]) for e in D]:
    g = r["methods"]["independent"]["gap_to_joint"]
    print(f"   {s:6s} gap {100 * g:5.1f} %  reduction {100 * (1 - 1 / (1 + g)):5.1f} %")
print("3a. spread of NPB completion times at the joint optimum")
for s in ("W1", "MEM", "CMP", "CRY", "DOM"):
    j = A[s]["methods"]["joint"]["jobs"]
    npb = [v for k, v in j.items() if k in "EMIG"]
    print(f"   {s}: NPB {max(npb) - min(npb):.2f} s; P {j['P']:.2f}, C {j['C']:.2f}, makespan {max(j.values()):.2f}")
J = collections.defaultdict(list)
for x in recs:
    if camp.valid(x):
        c = x["trial"]["cfg"]
        J[(x["trial"]["scen"][2:], c["app"], c["crypto"], c["os"])].append(
            {n: max(i["end"] for i in v if "end" in i) for n, v in x["instances"].items()})
m = {k: {j: float(np.mean([r[j] for r in v])) for j in v[0]} for k, v in J.items()}
print("3b. D per-cell effect of the crypto level (vs ossl@16384, same app and OS)")
for e in D:
    pr, cr = [], {"ossl@262144": [], "ossl_noavx@16384": []}
    for (ee, a, c, o), v in m.items():
        if ee == e and c == "ossl@16384":
            for c2 in cr:
                w = m[(e, a, c2, o)]
                pr.append(w["P"] / v["P"] - 1)
                cr[c2].append(w["C"] / v["C"] - 1)
    allc = [v["C"] for k, v in m.items() if k[0] == e]
    print(f"   {e}: P {100 * min(pr):+.1f}..{100 * max(pr):+.1f} %; C 256K {100 * min(cr['ossl@262144']):+.0f}..{100 * max(cr['ossl@262144']):+.0f} %, "
          f"noavx {100 * min(cr['ossl_noavx@16384']):+.0f}..{100 * max(cr['ossl_noavx@16384']):+.0f} %; C completes {min(allc):.2f}-{max(allc):.2f} s")
ri = Cs["interference_on_P"]
print("3c. P (sibling) time vs. OpenSSL co-runner request size:",
      {v: {k: round(x, 2) for k, x in ri[v]["ossl_req"].items()} for v in ri})
print("7. D optimum restricted to equal-semantics crypto levels (16 KiB requests)")
for e in D:
    L = {k: v[0] for k, v in D[e]["landscape"].items()}
    best = min(L, key=L.get)
    rb = min((k for k in L if "@16384" in k), key=L.get)
    print(f"   {e}: full {best} {L[best]:.3f}; restricted {rb} {L[rb]:.3f} ({100 * (L[rb] / L[best] - 1):+.1f} %)")
