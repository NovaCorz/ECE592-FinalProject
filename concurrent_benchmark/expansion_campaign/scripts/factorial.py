#!/usr/bin/env python3
"""Shared analysis for measured full-factorial landscapes (Experiments A and D; definitions in docs/PROTOCOL.md).

A landscape is {cfg tuple: [makespan rep, ...]} over layers [(name, [levels])] with a baseline tuple.
Methods: baseline, independent, sequential (every layer order), pairwise joint (others at baseline), full joint.
"""
import itertools
import numpy as np
from scipy import stats


def means(L):
    return {c: float(np.mean(v)) for c, v in L.items() if len(v)}


def argmin(f, cands):
    cands = [c for c in cands if c in f]
    return min(cands, key=lambda c: f[c]) if cands else None


def vary(cur, i, levels):
    return [tuple(l if k == i else x for k, x in enumerate(cur)) for l in levels]


def methods(f, layers, base):
    """f: {cfg: mean}. Returns {method: cfg}."""
    n = len(layers)
    out = {"baseline": base}
    ind = list(base)
    for i, (_, lv) in enumerate(layers):
        ind[i] = argmin(f, vary(base, i, lv))[i]
    out["independent"] = tuple(ind)
    for order in itertools.permutations(range(n)):
        cur = tuple(base)
        for i in order:
            cur = argmin(f, vary(cur, i, layers[i][1]))
        out["seq:" + ">".join(layers[i][0] for i in order)] = cur
    if n > 2:
        for i, j in itertools.combinations(range(n), 2):
            cands = []
            for li in layers[i][1]:
                for lj in layers[j][1]:
                    c = list(base)
                    c[i], c[j] = li, lj
                    cands.append(tuple(c))
            out[f"pair:{layers[i][0]}+{layers[j][0]}"] = argmin(f, cands)
    out["joint"] = argmin(f, list(f))
    return out


def evaluate(L, layers, base, nboot=2000, seed=0):
    """Point estimates on mean landscape + bootstrap of each method's gap to the joint choice (both evaluated on the
    same resampled landscape) and of its improvement over the baseline."""
    f = means(L)
    m = methods(f, layers, base)
    rng = np.random.default_rng(seed)
    keys = list(L)
    boot = {k: [] for k in m}
    bimp = {k: [] for k in m}
    for _ in range(nboot):
        fb = {c: float(np.mean(rng.choice(L[c], len(L[c])))) for c in keys}
        mb = methods(fb, layers, base)
        for k, c in mb.items():
            boot[k].append(fb[c] / fb[mb["joint"]] - 1)
            bimp[k].append(1 - fb[c] / fb[base])
    res = {}
    for k, c in m.items():
        g, im = np.array(boot[k]), np.array(bimp[k])
        res[k] = {"cfg": list(c), "makespan": f[c], "sd": float(np.std(L[c], ddof=1)) if len(L[c]) > 1 else None, "n": len(L[c]),
                  "improvement_vs_baseline": 1 - f[c] / f[base], "gap_to_joint": f[c] / f[m["joint"]] - 1,
                  "boot_gap_median": float(np.median(g)), "boot_gap_ci95": [float(np.percentile(g, 2.5)), float(np.percentile(g, 97.5))],
                  "boot_P_gap_pos": float(np.mean(g > 0.0)), "boot_P_gap_gt1pct": float(np.mean(g > 0.01)),
                  "boot_improvement_ci95": [float(np.percentile(im, 2.5)), float(np.percentile(im, 97.5))]}
    return res


def anova(L, layers):
    """Type-I (sequential) ANOVA by OLS on dummy-coded factors: main effects, then 2-way, then 3-way interactions."""
    rows = [(c, y) for c, v in L.items() for y in v]
    y = np.array([r[1] for r in rows])
    n = len(layers)
    idx = [{l: k for k, l in enumerate(lv)} for _, lv in layers]

    def dummies(i):
        return np.array([[1.0 if idx[i][c[i]] == k else 0.0 for k in range(1, len(layers[i][1]))] for c, _ in rows])

    D = [dummies(i) for i in range(n)]
    terms = [(layers[i][0], D[i]) for i in range(n)]
    for order in range(2, n + 1):
        for comb in itertools.combinations(range(n), order):
            X = D[comb[0]]
            for j in comb[1:]:
                X = np.einsum("ri,rj->rij", X, D[j]).reshape(len(rows), -1)
            terms.append(("x".join(layers[i][0] for i in comb), X))
    X = np.ones((len(rows), 1))
    rss_prev, rank_prev = float(np.sum((y - y.mean()) ** 2)), 1
    out, sst = {}, rss_prev
    for name, T in terms:
        X = np.hstack([X, T])
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        rss = float(np.sum((y - X @ beta) ** 2))
        rk = int(np.linalg.matrix_rank(X))
        out[name] = {"ss": rss_prev - rss, "df": rk - rank_prev}
        rss_prev, rank_prev = rss, rk
    dfe = len(y) - rank_prev
    mse = rss_prev / dfe if dfe > 0 else float("nan")
    expl = sst - rss_prev
    for name, r in out.items():
        r["F"] = (r["ss"] / r["df"]) / mse if r["df"] and dfe > 0 else None
        r["p"] = float(stats.f.sf(r["F"], r["df"], dfe)) if r["F"] is not None else None
        r["partial_eta2"] = r["ss"] / (r["ss"] + rss_prev) if r["ss"] + rss_prev > 0 else None
        r["share_of_explained"] = r["ss"] / expl if expl > 0 else None
        r["noise_expected_share"] = r["df"] * mse / expl if expl > 0 else None
    out["_resid"] = {"ss": rss_prev, "df": dfe, "ms": mse, "r2": expl / sst if sst > 0 else None}
    return out


def preferred(f, layers, i, j):
    """For each level of layer j: the best level of layer i (others averaged over cells present)."""
    out = {}
    for lj in layers[j][1]:
        best = {}
        for li in layers[i][1]:
            v = [f[c] for c in f if c[i] == li and c[j] == lj]
            if v:
                best[li] = float(np.mean(v))
        if best:
            out[str(lj)] = min(best, key=best.get)
    return out


def interaction_contrast(L, layers, i, j, nboot=2000, seed=1):
    """Largest 2x2 interaction contrast between layers i and j (2-layer landscapes): pick the pair of levels of each
    that maximizes |(f11 - f12) - (f21 - f22)| on the means, report it relative to the mean makespan with a bootstrap CI.
    Note: the pair is chosen on the same data (selection bias), so the CI is optimistic; it is a magnitude, not a test."""
    f = means(L)
    li, lj = layers[i][1], layers[j][1]
    best, arg = 0, None
    for a1, a2 in itertools.combinations(li, 2):
        for b1, b2 in itertools.combinations(lj, 2):
            cs = [tuple((a if k == i else b) for k in range(2)) for a, b in ((a1, b1), (a1, b2), (a2, b1), (a2, b2))]
            if all(c in f for c in cs):
                v = (f[cs[0]] - f[cs[1]]) - (f[cs[2]] - f[cs[3]])
                if abs(v) > abs(best):
                    best, arg = v, cs
    if arg is None:
        return None
    rng = np.random.default_rng(seed)
    mu = float(np.mean(list(f.values())))
    bs = []
    for _ in range(nboot):
        m = [float(np.mean(rng.choice(L[c], len(L[c])))) for c in arg]
        bs.append(((m[0] - m[1]) - (m[2] - m[3])) / mu)
    return {"cells": [list(c) for c in arg], "contrast_rel": best / mu, "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}
