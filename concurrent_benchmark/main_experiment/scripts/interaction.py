#!/usr/bin/env python3
"""Permitted-space (AES-NI, 192 configurations) oracle and cross-layer interaction analysis, W1 and W2.
Replays the existing exhaustive measurements (2 repetitions per configuration); nothing is measured.
Writes ../results/interaction/{summary.json, cells_W*.csv, best_per_*.csv} and ../figures/fig_int_*.{pdf,png}.
Directly measured effects (ANOVA, rank reversals, per-job times) are kept apart from hypothesized hardware explanations,
which this script does not test."""
import csv, json, pathlib, sys

import numpy as np
from scipy import stats

ME = pathlib.Path(__file__).resolve().parents[1]
X = ME.parent
sys.path.insert(0, str(X / "scripts"))
import problem  # noqa: E402  (W1 problem; placements are identical in W2)

OUT = ME / "results/interaction"
FIG = ME / "figures"
FILES = {"W1": X / "results/raw/opt_ookay/oracle/oracle.jsonl", "W2": X / "results/raw/opt_ookay_w2/oracle/oracle.jsonl"}
REF = (0, 8)
FREQ = [1, 1 / 2, 1 / 4, 1 / 8]
LF_LOAD = {p: sum(f for s, f in enumerate(FREQ) if not p >> s & 1) / sum(FREQ) for p in range(16)}  # share of executed sites with LFENCE
P_SIB = {pl: next((x for c in cores if "P" in c for x in c if x != "P"), "none") for pl, cores in enumerate(problem.PLACEMENTS)}
C_SIB = {pl: next((x for c in cores if "C" in c for x in c if x != "C"), "none") for pl, cores in enumerate(problem.PLACEMENTS)}


def load(wl):
    reps = np.zeros((16, 12, 2)); jobs = {}
    for line in open(FILES[wl]):
        o = json.loads(line)
        c, s = o["cfg"], o["summary"]
        if c["aes"] != "aesni":
            continue
        assert s["valid"] and len(s["makespans"]) == 2
        reps[c["p_cfg"], c["place"]] = s["makespans"]
        jobs[(c["p_cfg"], c["place"])] = {j: float(np.median([r["jobs"][j] for r in s["reps"]])) for j in "PCEMIG"}
    return reps, jobs


def anova(y):
    """Balanced two-way ANOVA with replication; y[a, b, r]."""
    a, b, r = y.shape
    g = y.mean(); ma = y.mean((1, 2)); mb = y.mean((0, 2)); mab = y.mean(2)
    ss = {"p_cfg": b * r * ((ma - g) ** 2).sum(), "place": a * r * ((mb - g) ** 2).sum(),
          "interaction": r * ((mab - ma[:, None] - mb[None, :] + g) ** 2).sum(), "error": ((y - mab[..., None]) ** 2).sum()}
    df = {"p_cfg": a - 1, "place": b - 1, "interaction": (a - 1) * (b - 1), "error": a * b * (r - 1)}
    mse = ss["error"] / df["error"]
    res = {"ss": ss, "df": df, "sigma_rep": float(np.sqrt(mse))}
    tot = sum(ss.values())
    for k in ("p_cfg", "place", "interaction"):
        F = ss[k] / df[k] / mse
        res[k] = {"F": float(F), "p": float(stats.f.sf(F, df[k], df["error"])), "share_of_SS": float(ss[k] / tot),
                  "partial_eta2": float(ss[k] / (ss[k] + ss["error"]))}
    return res


def reversals(m, delta):
    """Pairs (i,j) of rows whose order reverses between two columns with both differences > delta."""
    n_rev, n_pairs, ex = 0, 0, []
    A, B = m.shape
    for i in range(A):
        for j in range(i + 1, A):
            d = m[i] - m[j]
            pos, neg = np.where(d > delta)[0], np.where(d < -delta)[0]
            n_pairs += 1
            if len(pos) and len(neg):
                n_rev += 1
                k1, k2 = pos[np.argmax(d[pos])], neg[np.argmin(d[neg])]
                ex.append((i, j, int(k1), int(k2), float(d[k1]), float(d[k2])))
    return n_rev, n_pairs, sorted(ex, key=lambda e: -min(e[4], -e[5]))


def null_reversals(y, delta, axis_rows, n=500, seed=0):
    """Reversal counts expected without interaction: additive fit + Gaussian rep noise (parametric bootstrap)."""
    rng = np.random.default_rng(seed)
    mab = y.mean(2); g = mab.mean()
    add = mab.mean(1)[:, None] + mab.mean(0)[None, :] - g
    sig = anova(y)["sigma_rep"]
    out = []
    for _ in range(n):
        sim = (add[..., None] + rng.normal(0, sig, y.shape)).mean(2)
        out.append(reversals(sim if axis_rows else sim.T, delta)[0])
    return float(np.mean(out)), float(np.percentile(out, 95))


def idealized(m):
    """Layer-exhaustive independent and sequential optimization on the measured means (not budget-limited)."""
    p_ref, pl_ref = REF
    p_ind = int(np.argmin(m[:, pl_ref])); pl_ind = int(np.argmin(m[p_ref, :]))
    seq_mit = (p_ind, int(np.argmin(m[p_ind, :])))
    seq_pl = (int(np.argmin(m[:, pl_ind])), pl_ind)
    return {"independent": (p_ind, pl_ind), "seq_mitigation_first": seq_mit, "seq_placement_first": seq_pl}


def analyse(wl):
    reps, jobs = load(wl)
    m = reps.mean(2)
    an, anl = anova(reps), anova(np.log(reps))
    sig = an["sigma_rep"]
    delta = 1.96 * sig  # SD of a difference of two 2-rep means = sigma_rep
    opt = np.unravel_index(np.argmin(m), m.shape)
    ref = m[REF]
    best_p = {pl: int(np.argmin(m[:, pl])) for pl in range(12)}
    best_pl = {p: int(np.argmin(m[p, :])) for p in range(16)}
    near_p = {pl: [int(p) for p in np.where(m[:, pl] - m[:, pl].min() <= delta)[0]] for pl in range(12)}
    near_pl = {p: [int(k) for k in np.where(m[p, :] - m[p, :].min() <= delta)[0]] for p in range(16)}
    # does the best mitigation of placement a lose significantly in placement b?
    cost_p = [[float(m[best_p[a], b] - m[best_p[b], b]) for b in range(12)] for a in range(12)]
    sig_dep_p = sum(c > delta for row in cost_p for c in row)
    rp = reversals(m, delta); rpl = reversals(m.T, delta)
    nullp = null_reversals(reps, delta, True); nullpl = null_reversals(reps, delta, False)
    ide = {k: {"p_cfg": v[0], "place": v[1], "makespan": float(m[v]), "gap_pct": float(100 * (m[v] / m[opt] - 1)),
               "within_noise_of_oracle": bool(m[v] - m[opt] <= delta)} for k, v in idealized(m).items()}
    ide["independent"]["evaluations"] = 16 + 12 - 1 + (idealized(m)["independent"] not in [(best_p[REF[1]], REF[1]), (REF[0], best_pl[REF[0]])])
    ide["seq_mitigation_first"]["evaluations"] = 16 + 11
    ide["seq_placement_first"]["evaluations"] = 12 + 15
    order = sorted(range(192), key=lambda i: m.flat[i])
    rank = {(i // 12, i % 12): r + 1 for r, i in enumerate(order)}
    crit = {k: max(v, key=v.get) for k, v in jobs.items()}
    s = {"workload": wl, "n_configs": 192, "reference": {"p_cfg": REF[0], "place": REF[1], "makespan": float(ref)},
         "oracle": {"p_cfg": int(opt[0]), "place": int(opt[1]), "makespan": float(m[opt]),
                    "improvement_vs_ref_pct": float(100 * (1 - m[opt] / ref)), "critical_job": crit[tuple(int(x) for x in opt)]},
         "within_noise_of_oracle": [f"p{p:02d}/pl{pl:02d}" for p in range(16) for pl in range(12) if m[p, pl] - m[opt] <= delta],
         "within_1pct": int((m <= 1.01 * m[opt]).sum()), "within_2pct": int((m <= 1.02 * m[opt]).sum()),
         "within_5pct": int((m <= 1.05 * m[opt]).sum()),
         "noise": {"sigma_rep_s": sig, "sigma_rep_pct_of_mean": float(100 * sig / m.mean()), "delta_95_s": delta,
                   "note": "2 repetitions per configuration, run at different core rotations; delta = 1.96 x SD of a difference of two 2-rep means"},
         "anova_makespan": {k: an[k] for k in ("p_cfg", "place", "interaction")},
         "anova_log_makespan": {k: anl[k] for k in ("p_cfg", "place", "interaction")},
         "best_p_per_place": best_p, "p_within_noise_per_place": near_p, "best_place_per_p": best_pl,
         "place_within_noise_per_p": near_pl, "distinct_best_p": len(set(best_p.values())),
         "distinct_best_place": len(set(best_pl.values())),
         "best_p_transfer_loss_pairs_gt_delta": f"{sig_dep_p}/132",
         "max_best_p_transfer_loss_s": float(max(max(r) for r in cost_p)),
         "rank_reversals_p_pairs": {"observed": rp[0], "pairs": rp[1], "null_mean": nullp[0], "null_p95": nullp[1],
                                    "top_examples": [{"p_a": e[0], "p_b": e[1], "place_where_a_slower": e[2],
                                                      "place_where_a_faster": e[3], "d1_s": e[4], "d2_s": e[5]} for e in rp[2][:5]]},
         "rank_reversals_place_pairs": {"observed": rpl[0], "pairs": rpl[1], "null_mean": nullpl[0], "null_p95": nullpl[1],
                                        "top_examples": [{"pl_a": e[0], "pl_b": e[1], "p_where_a_slower": e[2],
                                                          "p_where_a_faster": e[3], "d1_s": e[4], "d2_s": e[5]} for e in rpl[2][:5]]},
         "idealized_layerwise": ide, "rank_of": {k: rank[(v["p_cfg"], v["place"])] for k, v in ide.items()},
         "critical_job_counts": {j: sum(c == j for c in crit.values()) for j in "PCEMIG"}}
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"cells_{wl}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["p_cfg", "place", "placement", "P_sibling", "C_sibling", "lfence_share", "makespan", "rep1", "rep2",
                    "rank", "critical_job"] + [f"job_{j}" for j in "PCEMIG"])
        for p in range(16):
            for pl in range(12):
                w.writerow([p, pl, problem.describe_placement(pl), P_SIB[pl], C_SIB[pl], round(LF_LOAD[p], 4), round(m[p, pl], 4),
                            round(reps[p, pl, 0], 4), round(reps[p, pl, 1], 4), rank[(p, pl)], crit[(p, pl)]]
                           + [round(jobs[(p, pl)][j], 4) for j in "PCEMIG"])
    return s, m, reps, jobs


def residual(m):
    l = np.log(m)
    return l - l.mean(1, keepdims=True) - l.mean(0, keepdims=True) + l.mean()


# ------------------------------------------------------------------ figures
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SER = ["#257de0", "#f47230", "#00b894", "#6a4ce2"]  # validated categorical slots (blue, orange, aqua, violet)


def style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8.5, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": INK2,
                         "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "legend.frameon": False,
                         "savefig.bbox": "tight", "figure.dpi": 150, "axes.titlesize": 9, "axes.titleweight": "bold",
                         "font.family": "DejaVu Sans", "lines.linewidth": 1.6})
    return plt


def save(fig, name):
    FIG.mkdir(exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"{name}.{ext}", dpi=300 if ext == "png" else None)


def figures(res):
    plt = style()
    # (1) heat maps: makespan relative to the reference, both workloads
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.3), constrained_layout=True)
    for ax, wl in zip(axs, ("W1", "W2")):
        s, m = res[wl][0], res[wl][1]
        rel = 100 * (1 - m / s["reference"]["makespan"])
        porder = sorted(range(16), key=lambda p: (LF_LOAD[p], p))
        im = ax.imshow(rel[porder], aspect="auto", cmap="Blues", vmin=min(0, rel.min()), vmax=rel.max())
        ax.set_yticks(range(16), [f"p{p:02d}" for p in porder], fontsize=6.5)
        ax.set_xticks(range(12), [str(k) for k in range(12)], fontsize=7)
        ax.set_xlabel("placement"); ax.set_title(f"{wl}: runtime reduction vs reference (%)")
        o = s["oracle"]; ax.add_patch(plt.Rectangle((o["place"] - .5, porder.index(o["p_cfg"]) - .5), 1, 1, fill=False, ec=INK, lw=1.4))
        r = s["reference"]; ax.plot(r["place"], porder.index(r["p_cfg"]), marker="o", ms=4, mfc="white", mec=INK)
        for pl in range(12):
            bp = s["best_p_per_place"][pl]
            ax.plot(pl, porder.index(bp), marker="x", ms=4, color="#ec4647" if False else INK, mew=0.9)
        fig.colorbar(im, ax=ax, shrink=0.8)
    axs[0].set_ylabel("p_cfg (top: no LFENCE, bottom: all LFENCE)")
    fig.text(0.5, -0.04, "x = best p_cfg in that placement;  box = permitted-space oracle;  o = reference (p00, pl08)",
             ha="center", color=INK2, fontsize=7.5)
    save(fig, "fig_int_heatmap"); plt.close(fig)
    # (2) interaction plot: P's run time vs LFENCE share, by P's SMT sibling (directly measured)
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=False, constrained_layout=True)
    for ax, wl in zip(axs, ("W1", "W2")):
        jobs = res[wl][3]
        for c, sib in zip(SER, ("none", "C", "E", "M")):
            pls = [pl for pl in range(12) if P_SIB[pl] == sib]
            xs = sorted(set(LF_LOAD.values()))
            ys = [np.mean([jobs[(p, pl)]["P"] for p in range(16) if LF_LOAD[p] == x for pl in pls]) for x in xs]
            ax.plot([100 * x for x in xs], ys, "-o", color=c, ms=3, label=f"P alone on core" if sib == "none" else f"P + {sib}")
        ax.set_xlabel("executed sites with LFENCE (%)"); ax.set_title(f"{wl}: run time of P (s)")
        ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
    axs[0].legend(fontsize=7, loc="upper left")
    save(fig, "fig_int_ptime"); plt.close(fig)
    # (3) ranking reversal: makespan vs p_cfg in two placements with opposite p_cfg preferences
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9), constrained_layout=True)
    for ax, wl in zip(axs, ("W1", "W2")):
        s, m = res[wl][0], res[wl][1]
        porder = sorted(range(16), key=lambda p: (LF_LOAD[p], p))
        pls = [REF[1], s["oracle"]["place"]] + [pl for pl in (6, 3) if pl not in (REF[1], s["oracle"]["place"])][:1]
        for c, pl in zip(SER, pls):
            ax.plot(range(16), m[porder, pl], "-o", color=c, ms=2.8, label=f"pl{pl}: {problem.describe_placement(pl)}")
        ax.set_xticks(range(16), [f"{p}" for p in porder], fontsize=6.5)
        ax.set_xlabel("p_cfg (share of executed sites with LFENCE: low to high)"); ax.set_title(f"{wl}: makespan (s) by p_cfg in three placements")
        ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
        ax.legend(fontsize=6.5, loc="best")
    save(fig, "fig_int_rank"); plt.close(fig)


def main():
    res = {wl: analyse(wl) for wl in ("W1", "W2")}
    r1, r2 = residual(res["W1"][1]), residual(res["W2"][1])
    same_best = sum(res["W1"][0]["best_p_per_place"][pl] == res["W2"][0]["best_p_per_place"][pl] for pl in range(12))
    overlap = sum(bool(set(res["W1"][0]["p_within_noise_per_place"][pl]) & set(res["W2"][0]["p_within_noise_per_place"][pl]))
                  for pl in range(12))
    out = {wl: res[wl][0] for wl in res}
    out["W1_vs_W2"] = {
        "interaction_residual_pearson_r": float(np.corrcoef(r1.ravel(), r2.ravel())[0, 1]),
        "interaction_residual_spearman": float(stats.spearmanr(r1.ravel(), r2.ravel())[0]),
        "makespan_spearman": float(stats.spearmanr(res["W1"][1].ravel(), res["W2"][1].ravel())[0]),
        "same_best_p_in_placement": f"{same_best}/12", "noise_sets_overlap_in_placement": f"{overlap}/12",
        "same_oracle": out["W1"]["oracle"]["p_cfg"] == out["W2"]["oracle"]["p_cfg"] and out["W1"]["oracle"]["place"] == out["W2"]["oracle"]["place"],
        "W1_oracle_rank_in_W2": int(1 + (res["W2"][1] < res["W2"][1][out["W1"]["oracle"]["p_cfg"], out["W1"]["oracle"]["place"]]).sum()),
        "W2_oracle_rank_in_W1": int(1 + (res["W1"][1] < res["W1"][1][out["W2"]["oracle"]["p_cfg"], out["W2"]["oracle"]["place"]]).sum())}
    out["_scope"] = ("Measured effects only (2-rep replay, AES-NI). Hardware explanations (SMT port/dispatch sharing, LFENCE "
                     "serialization vs masking uops) are hypotheses: no performance counters were available (perf denied).")
    (OUT / "summary.json").write_text(json.dumps(out, indent=1, default=int))
    figures(res)
    for wl in ("W1", "W2"):
        s = out[wl]
        print(wl, "oracle", s["oracle"], "| interaction F=%.1f p=%.1e share=%.3f" % (s["anova_log_makespan"]["interaction"]["F"],
              s["anova_log_makespan"]["interaction"]["p"], s["anova_log_makespan"]["interaction"]["share_of_SS"]),
              "| sigma %.4f s" % s["noise"]["sigma_rep_s"], "| reversals p", s["rank_reversals_p_pairs"]["observed"],
              "null", round(s["rank_reversals_p_pairs"]["null_mean"], 1), "| best p per place", s["best_p_per_place"])
        print("   idealized", {k: (v["p_cfg"], v["place"], round(v["gap_pct"], 2), v["within_noise_of_oracle"]) for k, v in s["idealized_layerwise"].items()},
              "| within noise", s["within_noise_of_oracle"], "| 1/2/5%", s["within_1pct"], s["within_2pct"], s["within_5pct"])
    print("W1 vs W2", out["W1_vs_W2"])


if __name__ == "__main__":
    main()
