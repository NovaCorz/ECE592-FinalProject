#!/usr/bin/env python3
"""Figures for CROSS_LAYER_SECURITY_REPORT.md from results/processed/* (no hand-typed numbers).
usage: figures.py [all|effect|detect|var|h11|agents|configs]"""
import json, pathlib, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import histlib as hl

SI = pathlib.Path(__file__).resolve().parents[1]
P, F, RAW = SI / "results/processed", SI / "figures", SI / "results/raw"
F.mkdir(exist_ok=True)
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#444",
                     "axes.labelcolor": "#191919", "xtick.color": "#444", "ytick.color": "#444", "legend.frameon": False,
                     "savefig.bbox": "tight", "figure.dpi": 150})
# validated categorical palette (dataviz reference instance), fixed order by C's SMT-sibling type
SIBC = {"isolated": "#257de0", "none": "#f47230", "E": "#00b894", "M": "#f2a600", "P": "#ee7fac"}
ORDER = ["A_isolated", "B_reference", "C_independent", "D_sequential", "E_joint", "F1_sibling_M", "F2_sibling_P"]
LAB = {"A_isolated": "A isolated", "B_reference": "B ref.\np00/pl8", "C_independent": "C indep.\np15/pl8",
       "D_sequential": "D seq.\np15/pl6", "E_joint": "E joint\np07/pl11", "F1_sibling_M": "F1\np07/pl10", "F2_sibling_P": "F2\np07/pl9"}
SIB = {"A_isolated": "isolated", "B_reference": "none", "C_independent": "none", "D_sequential": "E", "E_joint": "E",
       "F1_sibling_M": "M", "F2_sibling_P": "P"}


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(F / f"{name}.{ext}")
    plt.close(fig)
    print("wrote", name)


def legend_sib(ax, **kw):
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", ls="", color=c, label=("C's SMT sibling: " if k == "isolated" else "") + ("isolated (no co-runners)" if k == "isolated" else "idle (other cores busy)" if k == "none" else f"job {k}"))
         for k, c in SIBC.items()]
    ax.legend(handles=h, **kw)


def strip(ax, d, col, scale=1e3, ci=None):
    for i, c in enumerate(ORDER):
        g = d[d.cond == c]
        if not len(g):
            continue
        y = g[col].values * scale
        ax.plot(i + np.linspace(-0.12, 0.12, len(y)), y, "o", ms=3.5, color=SIBC[SIB[c]], alpha=0.75)
        if ci is not None:
            r = ci[ci.cond == c]
            if len(r):
                m, lo, hi = r.iloc[0][[f"{ci.attrs['m']}", f"{ci.attrs['lo']}", f"{ci.attrs['hi']}"]] * scale
                ax.errorbar(i + 0.25, m, yerr=[[m - lo], [hi - m]], fmt="s", ms=4, color="#191919", capsize=2, lw=1)
    ax.set_xticks(range(len(ORDER)))
    ax.set_xticklabels([LAB[c] for c in ORDER], fontsize=7.5)
    ax.axhline(0, color="#999", lw=0.8)


def fig_effect():
    r = pd.read_csv(P / "runs.csv")
    c = pd.read_csv(P / "conditions.csv")
    r, c = r[(r.test == "pt") & r.valid], c[c.test == "pt"]
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.4))
    c.attrs.update(m="dP99", lo="dP99_lo", hi="dP99_hi")
    strip(ax[0], r, "dP_990", ci=c)
    ax[0].set_ylabel("excess slow-call rate, random − fixed\nP(t ≥ 99th pct) difference (×10⁻³)")
    ax[0].set_title("(a) primary estimand dP99, 30 M per run", fontsize=9, loc="left")
    c2 = c.copy()
    c2.attrs.update(m="band_dP", lo="band_lo", hi="band_hi")
    for i, cd in enumerate(ORDER):
        g = c[c.cond == cd]
        if len(g) and not pd.isna(g.iloc[0].get("predband_min", np.nan)) and cd != "A_isolated":
            ax[1].add_patch(plt.Rectangle((i - 0.3, g.iloc[0].predband_min * 1e3), 0.6,
                                          (g.iloc[0].predband_max - g.iloc[0].predband_min) * 1e3, color="#d9d9d9", lw=0, zorder=0))
    strip(ax[1], r, "band_dP", ci=c2)
    ax[1].set_ylabel("slow-event band [m+150s, m+700s)\nprobability difference (×10⁻³)")
    ax[1].set_title("(b) scaled band; grey = H-B prediction range (same events, more noise)", fontsize=9, loc="left")
    legend_sib(ax[1], loc="upper right", fontsize=7)
    fig.text(0.01, -0.04, "Dots: individual runs (seed-paired across placements). Black squares: mean and 95 % t-interval over runs.",
             fontsize=7.5, color="#666")
    save(fig, "fig_s1_effect_sizes")


def fig_detect():
    r = pd.read_csv(P / "runs.csv")
    r = r[(r.test == "pt") & r.valid]
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.4), gridspec_kw={"width_ratios": [1.15, 1]})
    for i, c in enumerate(ORDER):
        g = r[r.cond == c]
        ax[0].plot(i - 0.12 + np.linspace(-0.06, 0.06, len(g)), g.dudect_max_t_5M, "o", mfc="white", ms=4, color=SIBC[SIB[c]])
        ax[0].plot(i + 0.12 + np.linspace(-0.06, 0.06, len(g)), g.dudect_max_t, "o", ms=4, color=SIBC[SIB[c]])
    ax[0].axhline(10, color="#dc3c3d", lw=1, ls="--")
    ax[0].text(len(ORDER) - 0.5, 10.5, "dudect threshold |t| = 10", ha="right", fontsize=7, color="#666")
    ax[0].set_yscale("log")
    ax[0].set_xticks(range(len(ORDER)))
    ax[0].set_xticklabels([LAB[c] for c in ORDER], fontsize=7.5)
    ax[0].set_ylabel("dudect max |t|")
    ax[0].set_title("(a) conventional check: open = first 5 M, filled = 30 M (same runs)", fontsize=9, loc="left")
    for c in ORDER:
        for nm in r[r.cond == c].name:
            meta = json.load(open(RAW / "hist" / f"{nm}.json"))
            n = np.array([x["n"] for x in meta["chunks"]]) / 1e6
            t = np.array([x["max_t"] for x in meta["chunks"]])
            ax[1].plot(n, t, color=SIBC[SIB[c]], lw=0.8, alpha=0.6)
    nn = np.linspace(1, 30, 50)
    A = r[r.cond == "A_isolated"]
    if len(A):
        k = A.dudect_max_t.median() / np.sqrt(30)
        ax[1].plot(nn, k * np.sqrt(nn), color="#191919", lw=1, ls=":", label="√N growth from A's median")
    ax[1].axhline(10, color="#dc3c3d", lw=1, ls="--")
    ax[1].set_xlabel("measurements (M)")
    ax[1].set_ylabel("dudect max |t|")
    ax[1].set_yscale("log")
    ax[1].set_title("(b) t trajectory per run (1 M chunks)", fontsize=9, loc="left")
    ax[1].legend(fontsize=7, loc="lower right")
    legend_sib(ax[0], loc="upper right", fontsize=7)
    save(fig, "fig_s2_detectability")


def fig_var():
    r = pd.read_csv(P / "runs.csv")
    r = r[(r.test == "pt") & r.valid]
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.4))
    x = np.arange(-100, 2500)
    for c in ORDER:
        acc, tot = np.zeros(len(x)), 0
        for nm in r[r.cond == c].name:
            meta, H, OV, hdr = hl.load(RAW / "hist" / nm)
            h = H.sum((0, 1)).astype(float)
            ov = OV.sum(0)[:, 0].sum()
            med = hl.quantile(h, ov, 0.5)
            c_ = np.cumsum(h[::-1])[::-1]
            idx = np.clip((med + x).astype(int), 0, len(h) - 1)
            acc += (c_[idx] + ov) / (h.sum() + ov)
            tot += 1
        if tot:
            ax[0].plot(x, acc / tot, color=SIBC[SIB[c]], lw=1.3, label=LAB[c].replace("\n", " "),
                       ls="-" if c in ("A_isolated", "B_reference", "D_sequential", "F1_sibling_M") else "--")
    ax[0].set_yscale("log")
    ax[0].set_xlabel("ticks above the run median")
    ax[0].set_ylabel("P(call time ≥ median + x)")
    ax[0].set_title("(a) tail of the timing distribution (both classes, all runs)", fontsize=9, loc="left")
    ax[0].legend(fontsize=6.5, ncol=2)
    A = r[r.cond == "A_isolated"].name
    h0, h1, n0, n1 = 0, 0, 0, 0
    for nm in A:
        meta, H, OV, hdr = hl.load(RAW / "hist" / nm)
        h = H.sum(0).astype(float)
        h0, h1 = h0 + h[0], h1 + h[1]
        n0 += h[0].sum() + OV.sum(0)[0, 0]
        n1 += h[1].sum() + OV.sum(0)[1, 0]
    if len(A):
        v = np.arange(3200, 4300)
        w = 10
        b0 = np.add.reduceat(h0[3200:4300], np.arange(0, 1100, w)) / n0
        b1 = np.add.reduceat(h1[3200:4300], np.arange(0, 1100, w)) / n1
        ax[1].step(v[::w], b0, where="post", color="#257de0", lw=1.1, label="fixed plaintext")
        ax[1].step(v[::w], b1, where="post", color="#f47230", lw=1.1, label="random plaintext")
        ax[1].set_yscale("log")
        ax[1].set_xlabel("call time (TSC ticks), 10-tick bins")
        ax[1].set_ylabel("fraction of calls")
        ax[1].set_title("(b) A isolated: the class difference is a rate of slow calls", fontsize=9, loc="left")
        ax[1].legend(fontsize=7)
    save(fig, "fig_s3_variability")


def fig_h11():
    r = pd.concat([pd.read_csv(P / "runs.csv"), pd.read_csv(P / "followup_runs.csv")])
    r = r[r.valid & ~r.name.str.endswith("_rerun")]
    groups = [("main, default prep.", "pt", "A_isolated", lambda n: n.endswith("_30M")),
              ("memcpy control (no AES)", "memcpy", "A_isolated", lambda n: n.endswith("_v2")),
              ("uniform prep.", "pt", "A_isolated", lambda n: n.endswith("_v2_uniform")),
              ("all-zero vs random (ptz)", "ptz", "A_isolated", lambda n: n.endswith("_30M")),
              ("16 KiB, default prep.", "pt", "A_isolated", lambda n: n.endswith("_16k")),
              ("16 KiB memcpy control", "memcpy", "A_isolated", lambda n: n.endswith("_16k")),
              ("16 KiB, uniform prep.", "pt", "A_isolated", lambda n: n.endswith("_16k_uniform")),
              ("16 KiB memcpy, 'uniform' prep. (R1)", "memcpy", "A_isolated", lambda n: n.endswith("_16k_uniform")),
              ("16 KiB, store-equalised (R2)", "pt", "A_isolated", lambda n: n.endswith("_16kus_uniform")),
              ("16 KiB memcpy, store-equalised (R3)", "memcpy", "A_isolated", lambda n: n.endswith("_16kus_uniform")),
              ("E joint, uniform prep.", "pt", "E_joint", lambda n: n.endswith("_v2_uniform")),
              ("E joint, 16 KiB default", "pt", "E_joint", lambda n: n.endswith("_16k"))]
    fig, ax = plt.subplots(1, 2, figsize=(12, 3.9))
    for i, (lab, t, c, f) in enumerate(groups):
        g = r[(r.test == t) & (r.cond == c) & r.name.map(f)]
        col = "#257de0" if c == "A_isolated" else "#00b894"
        ax[0].plot(np.full(len(g), i), g.dudect_max_t, "o", color=col, ms=4)
        ax[1].plot(np.full(len(g), i), g.RR_990, "o", color=col, ms=4)
    for a in ax:
        a.set_xticks(range(len(groups)))
        a.set_xticklabels([g[0] for g in groups], rotation=35, ha="right", fontsize=7.5)
    ax[0].set_yscale("log")
    ax[0].axhline(10, color="#dc3c3d", ls="--", lw=1)
    ax[0].set_ylabel("dudect max |t| at 30 M")
    from matplotlib.lines import Line2D
    ax[0].legend(handles=[Line2D([], [], marker="o", ls="", color="#257de0", label="A isolated"),
                          Line2D([], [], marker="o", ls="", color="#00b894", label="E joint (sibling E)")], fontsize=7, loc="upper left")
    ax[1].text(0.99, 0.97, "at 16 KiB the difference is a fast mode of the fixed\nclass (lower tail), so RR99 understates it; see (a)",
               transform=ax[1].transAxes, ha="right", va="top", fontsize=7, color="#666")
    ax[1].axhline(1, color="#999", lw=0.8)
    ax[1].set_ylabel("RR99 = P(slow | random) / P(slow | fixed)")
    ax[0].set_title("(a) conventional detection", fontsize=9, loc="left")
    ax[1].set_title("(b) slow-call rate ratio at the 99th pct", fontsize=9, loc="left")
    save(fig, "fig_s4_harness_artifact")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for k, fn in (("effect", fig_effect), ("detect", fig_detect), ("var", fig_var), ("h11", fig_h11)):
        if what in ("all", k):
            fn()
