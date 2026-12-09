#!/usr/bin/env python3
"""Experiment U pre-specified interaction analyses I1-I4 (PROTOCOL.md Amendment 3). Upgrade i7-8700, 2 SMT cores.
-> results/u_interactions.json"""
import json, statistics

import numpy as np

import mo
from mo import F, camp, FC, ux

PIN = ["pPC", "pPE", "pPM"]
SIB = {"pPC": "C", "pPE": "E", "pPM": "M"}  # P's SMT sibling in each pinned pairing


def load():
    T = {}
    for x in camp.XE.jl_read(FC / "raw/U.jsonl"):
        if x["trial"]["scen"] == "U" and camp.valid(x):
            c = x["trial"]["cfg"]
            T.setdefault((c["app"], c["crypto"], c["os"]), []).append(mo.completions(x))
    return T


def contrast2x2(T, job, cells, nboot=4000, seed=7):
    """(f11 - f12) - (f21 - f22) of job's completion time, relative to the mean of the 4 cells, with bootstrap CI."""
    rng = np.random.default_rng(seed)
    v = [np.array([r[job] for r in T[c]]) for c in cells]
    est = lambda m: ((m[0] - m[1]) - (m[2] - m[3])) / np.mean(m)
    bs = [est([rng.choice(a, len(a)).mean() for a in v]) for _ in range(nboot)]
    return {"cells": [list(c) for c in cells], "means": [float(a.mean()) for a in v], "contrast_rel": float(est([a.mean() for a in v])),
            "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}


def main():
    T, solo = load(), mo.solo_U()
    s = lambda j, l: solo.get((j, l))
    m = lambda c, j: statistics.mean(r[j] for r in T[c])
    out = {"host": "Upgrade i7-8700 (Coffee Lake), CPUs 0/6 and 1/7", "solo": {f"{j}|{l}": v for (j, l), v in solo.items()}}
    layers_pin = [("app", ux.APP), ("crypto", ux.CRYPTO), ("os", PIN)]
    for j in "PCEM":  # per-job ANOVA over the pinned levels: which layers (and interactions) move each job
        L = {c: [r[j] for r in v] for c, v in T.items() if c[2] in PIN}
        a = F.anova(L, layers_pin)
        out[f"anova_T{j}_pinned"] = {t: {q: r.get(q) for q in ("share_of_explained", "noise_expected_share", "p")} for t, r in a.items() if t != "_resid"}
    # I1 mitigation x sibling: P time and slowdown vs own standalone, averaged over crypto
    out["I1"] = {a: {o: {"T_P": statistics.mean(m((a, c, o), "P") for c in ux.CRYPTO),
                         "slowdown": statistics.mean(m((a, c, o), "P") for c in ux.CRYPTO) / s("P", a)} for o in PIN + ["float"]} for a in ux.APP}
    # I2 crypto implementation x sibling: C time and slowdown, averaged over app builds
    out["I2"] = {c: {o: {"T_C": statistics.mean(m((a, c, o), "C") for a in ux.APP),
                         "slowdown": statistics.mean(m((a, c, o), "C") for a in ux.APP) / s("C", c)} for o in PIN + ["float"]} for c in ux.CRYPTO}
    # I3 mitigation x crypto as SMT siblings (pPC)
    out["I3"] = {"T_P": {a: {c: m((a, c, "pPC"), "P") for c in ux.CRYPTO} for a in ux.APP},
                 "T_C": {a: {c: m((a, c, "pPC"), "C") for c in ux.CRYPTO} for a in ux.APP}, "contrasts": {}}
    for a1, a2 in (("gcc_lfence", "gcc_mask"), ("icx_lfence", "icx_mask"), ("icx_slh", "icx_mask")):
        for job in "PC":
            cells = [(a1, "ossl@16384", "pPC"), (a1, "ossl_noavx@16384", "pPC"), (a2, "ossl@16384", "pPC"), (a2, "ossl_noavx@16384", "pPC")]
            out["I3"]["contrasts"][f"{a1}-vs-{a2} x ossl-vs-noavx on T_{job}"] = contrast2x2(T, job, cells)
    # I4 sibling benefit: P's sibling's completion time and its slowdown vs its own standalone, by P's build
    out["I4"] = {}
    for o, sj in SIB.items():
        out["I4"][o] = {a: {"T_sib": statistics.mean(m((a, c, o), sj) for c in ux.CRYPTO),
                            "sib_slowdown": statistics.mean(m((a, c, o), sj) / s(sj, c if sj == "C" else None) for c in ux.CRYPTO),
                            "T_P": statistics.mean(m((a, c, o), "P") for c in ux.CRYPTO)} for a in ux.APP}
    for o, sj in SIB.items():  # LFENCE vs mask (same compiler) effect on the sibling, with CI
        for a1, a2 in (("gcc_lfence", "gcc_mask"), ("icx_lfence", "icx_mask"), ("icx_slh", "icx_mask")):
            rng = np.random.default_rng(11)
            v1 = [np.array([r[sj] for r in T[(a1, c, o)]]) for c in ux.CRYPTO]
            v2 = [np.array([r[sj] for r in T[(a2, c, o)]]) for c in ux.CRYPTO]
            est = lambda A, B: np.mean([a.mean() for a in A]) / np.mean([b.mean() for b in B]) - 1
            bs = [est([rng.choice(a, len(a)) for a in v1], [rng.choice(b, len(b)) for b in v2]) for _ in range(4000)]
            out["I4"][o][f"{a1}/{a2}-1"] = {"est": float(est(v1, v2)), "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}
    json.dump(out, open(FC / "results/u_interactions.json", "w"), indent=1, default=str)
    print("solo:", {k: round(v, 3) for k, v in out["solo"].items()})
    for j in "PCEM":
        print(f"ANOVA T_{j} (pinned):", ", ".join(f"{t} {100 * r['share_of_explained']:.1f}% (noise {100 * r['noise_expected_share']:.2f}%, p={r['p']:.2g})"
                                                 for t, r in out[f"anova_T{j}_pinned"].items()))
    print("I1 P slowdown vs own solo [pPC pPE pPM float]:")
    for a, r in out["I1"].items():
        print(f"   {a:11s} solo {s('P', a):.2f}s  " + "  ".join(f"{o} {r[o]['T_P']:.2f}s x{r[o]['slowdown']:.2f}" for o in r))
    print("I2 C slowdown vs own solo:")
    for c, r in out["I2"].items():
        print(f"   {c:17s} solo {s('C', c):.2f}s  " + "  ".join(f"{o} {r[o]['T_C']:.2f}s x{r[o]['slowdown']:.2f}" for o in r))
    print("I3 (pPC) T_P / T_C by build x impl:")
    for a in ux.APP:
        print(f"   {a:11s} " + "  ".join(f"{c.split('@')[0]} {out['I3']['T_P'][a][c]:.2f}/{out['I3']['T_C'][a][c]:.2f}" for c in ux.CRYPTO))
    for k, v in out["I3"]["contrasts"].items():
        print(f"   {k:50s} {100 * v['contrast_rel']:+.1f}% CI [{100 * v['ci95'][0]:+.1f},{100 * v['ci95'][1]:+.1f}]")
    print("I4 sibling of P: T_sib (slowdown) by P build:")
    for o, r in out["I4"].items():
        print(f"   {o} sib={SIB[o]}: " + "  ".join(f"{a} {r[a]['T_sib']:.2f}s x{r[a]['sib_slowdown']:.2f} (T_P {r[a]['T_P']:.2f})" for a in ux.APP))
        print("        " + "  ".join(f"{k} {100 * v['est']:+.1f}% [{100 * v['ci95'][0]:+.1f},{100 * v['ci95'][1]:+.1f}]" for k, v in r.items() if "/" in k))


if __name__ == "__main__":
    main()
