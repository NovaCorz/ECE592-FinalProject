#!/usr/bin/env python3
"""Publication figures from processed measurement tables. usage: figures.py [fig2|fig6|mech|all]"""
import json, pathlib, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
P, F = ROOT / "results/processed", ROOT / "figures"
F.mkdir(exist_ok=True)
# validated categorical slots 1-3 (dataviz reference palette; all-pairs CVD-safe), + markers/linestyles
C = {0: "#257de0", 7: "#f47230", 15: "#00b894"}
MK = {0: "o", 7: "s", 15: "^"}
LS = {0: "-", 7: "--", 15: ":"}
NAME = {0: "cfg0 all-LFENCE", 7: "cfg7 mask sites 0-2", 15: "cfg15 all-mask"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#444", "axes.labelcolor": "#191919", "xtick.color": "#444",
                     "ytick.color": "#444", "legend.frameon": False, "savefig.bbox": "tight", "figure.dpi": 150})
PARTNER = {"npb:ep.A": "EP (FP compute)", "npb:mg.A": "MG (streaming)", "npb:is.A": "IS (random access)",
           "aes:aesni:4096": "AES-NI GCM", "aes:vpaes:1024": "vpaes GCM"}


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(F / f"{name}.{ext}")
    plt.close(fig)
    print("wrote", name)


def fig2():
    """Interaction plots: P time spread vs SMT-pack per partner (Ookay & Upgrade); line crossing = reversal."""
    hosts = [("ookay", "Ookay i7-7700"), ("upgrade", "Upgrade i7-8700")]
    partners = ["npb:ep.A", "npb:mg.A", "aes:aesni:4096", "npb:is.A"]
    fig, axes = plt.subplots(2, 4, figsize=(9.5, 4.6), sharex=True)
    for r, (h, hl) in enumerate(hosts):
        c = pd.read_csv(P / f"feas_smt_{h}_v1_cells.csv")
        c = c[c["var"] == "L1"]
        for k, pt in enumerate(partners):
            ax = axes[r, k]
            for cfg in (7, 15):
                d = c[(c.partner == pt) & (c.cfg == cfg)].set_index("place")
                y = [d.loc["spread", "T_med"], d.loc["pack", "T_med"]]
                e = [d.loc["spread", "T_iqr"] / 2, d.loc["pack", "T_iqr"] / 2]
                ax.errorbar([0, 1], y, yerr=e, color=C[cfg], marker=MK[cfg], ls=LS[cfg], lw=2, ms=6,
                            capsize=2, label=NAME[cfg])
            ax.set_xticks([0, 1], ["own core", "SMT sibling"])
            ax.set_xlim(-0.3, 1.3)
            if r == 0:
                ax.set_title(f"partner: {PARTNER[pt]}", fontsize=9)
            if k == 0:
                ax.set_ylabel(f"{hl}\nP completion time (s)")
    axes[0, 0].legend(loc="upper left", fontsize=8)
    fig.suptitle("Fig. 2  Best Spectre-V1 mitigation depends on the SMT sibling: cfg7 wins except next to IS (lines cross)",
                 fontsize=10, x=0.02, ha="left")
    fig.text(0.02, -0.02, "Median of 5 reps; error bars = IQR/2. Fixed-work P (L1-resident tables); partner loops for full overlap.",
             fontsize=7.5, color="#666")
    save(fig, "fig2_interaction_smt")


def fig6():
    """Relative placement penalty log(T_pack/T_spread) by mitigation, across platforms and layers."""
    rows = []
    for h, lab in (("ookay", "Ookay\nSMT"), ("upgrade", "Upgrade\nSMT")):
        i = pd.read_csv(P / f"feas_smt_{h}_v1_interactions.csv")
        for v in ("L1", "LLC"):
            s = i[(i.kind == "place_effect") & (i.partner == "npb:ep.A") & (i["var"] == v)]
            for _, x in s.iterrows():
                rows.append((f"{lab}\n{v} tables, EP", int(x.a), x.log, x.log_lo, x.log_hi))
    i = pd.read_csv(P / "feas_v1_interactions.csv")
    for cpu, lab in (("AMD EPYC 9654", "Genoa\nCCX L3"), ("AMD EPYC 9455", "Turin 9455\nCCX L3")):
        for v in ("L1", "LLC"):
            s = i[(i.kind == "place_effect") & (i.partner == "mg.B") & (i["var"] == v) & i.cpu.str.startswith(cpu)]
            for _, x in s.iterrows():
                rows.append((f"{lab}\n{v} tables, MG", int(x.a), x.log, x.log_lo, x.log_hi))
    df = pd.DataFrame(rows, columns=["group", "cfg", "log", "lo", "hi"])
    groups = list(dict.fromkeys(df.group))
    fig, ax = plt.subplots(figsize=(9.5, 3.4))
    w = 0.26
    for j, cfg in enumerate((0, 7, 15)):
        d = df[df.cfg == cfg].set_index("group").loc[groups]
        x = np.arange(len(groups)) + (j - 1) * w
        ax.bar(x, np.exp(d.log) - 1, w - 0.03, color=C[cfg], label=NAME[cfg], edgecolor="white", lw=0.5,
               hatch=["", "///", ".."][j])
        ax.errorbar(x, np.exp(d.log) - 1, yerr=[np.exp(d.log) - np.exp(d.lo), np.exp(d.hi) - np.exp(d.log)],
                    fmt="none", color="#333", lw=0.8, capsize=1.5)
    ax.set_xticks(np.arange(len(groups)), groups, fontsize=7.5)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_ylabel("slowdown of P from co-location")
    ax.axhline(0, color="#999", lw=0.8)
    ax.legend(fontsize=8, ncol=3, loc="upper left")
    ax.set_title("Fig. 6  Co-location penalty by mitigation across CPUs and isolation layers (95% bootstrap CI)",
                 fontsize=10, loc="left")
    save(fig, "fig6_cross_platform")


def mech():
    """Phase C mechanism: MLP and DRAM fill rate by mitigation, spread vs pack (Genoa)."""
    c = pd.read_csv(P / "mech_v1_cells.csv")
    c = c[(c["var"] == "LLC") & c.cpu.str.contains("9654")]
    fig, axes = plt.subplots(1, 3, figsize=(9.5, 2.8))
    cfgs = [-1, 0, 7, 15]
    lab = ["unprot.", "cfg0", "cfg7", "cfg15"]
    for ax, col, yl in zip(axes, ("mlp", "dram", "t"),
                           ("in-flight L1D misses / cycle", "DRAM demand fills / kinst", "P time (s, log)")):
        for k, (pl, hatch, colr) in enumerate((("spread", "", "#257de0"), ("pack", "///", "#f47230"))):
            v = [c[(c.cfg == g) & (c.place == pl)][col].iloc[0] for g in cfgs]
            ax.bar(np.arange(4) + (k - 0.5) * 0.38, v, 0.36, color=colr, hatch=hatch, edgecolor="white", lw=0.5,
                   label="own CCX (spread)" if pl == "spread" else "CCX shared with MG (pack)")
        ax.set_xticks(range(4), lab)
        ax.set_ylabel(yl)
        if col == "t":
            ax.set_yscale("log")
    axes[0].legend(fontsize=7.5, loc="upper right")
    fig.suptitle("Mechanism (Genoa, LLC variant): LFENCE collapses MLP to ~1, so each extra DRAM miss from CCX sharing is paid serially",
                 fontsize=9.5, x=0.02, ha="left")
    save(fig, "fig_mech_genoa")


def place_label(i):
    import problem
    return " | ".join("".join(g) for g in problem.PLACEMENTS[i])


def fig3(pfx="opt_", name="fig3_oracle_heatmap",
         title="Fig. 3  Exhaustive oracle (384 configs, Ookay): the best mitigation depends on placement and vice versa"):
    """Oracle landscape: makespan over p_cfg x placement, one panel per AES implementation."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import problem
    o = pd.read_csv(P / f"{pfx}oracle.csv")
    osum = json.load(open(P / f"{pfx}oracle_summary.json"))
    vmin, vmax = o.makespan.min(), o.makespan.max()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), sharey=True, gridspec_kw={"wspace": 0.05})
    marks = [(problem.REFERENCE, "R"), (osum["oracle_independent"], "I"), (osum["oracle_seq_app_first"]["cfg"], "S"),
             (osum["best"], "*")]
    for ax, aes in zip(axes, ("aesni", "vpaes")):
        m = o[o.aes == aes].pivot(index="place", columns="p_cfg", values="makespan")
        im = ax.imshow(m.values, cmap="Blues", vmin=vmin, vmax=vmax, aspect="auto")
        for (i, j), v in np.ndenumerate(m.values):
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=5,
                    color="white" if v > (vmin + vmax) / 2 else "#191919")
        for c, t in marks:
            if c["aes"] == aes:
                ax.add_patch(plt.Rectangle((int(c["p_cfg"]) - .5, int(c["place"]) - .5), 1, 1, fill=False,
                                           ec="#f47230" if t != "*" else "#191919", lw=1.6))
                ax.text(int(c["p_cfg"]) + .42, int(c["place"]) - .3, t, fontsize=6.5, ha="right", va="center",
                        color="#191919", fontweight="bold")
        ax.set_xticks(range(16), [str(k) for k in m.columns], fontsize=7)
        ax.set_title(f"AES-GCM implementation: {'AES-NI' if aes == 'aesni' else 'vpaes (SSSE3)'}", fontsize=9)
        ax.spines[["left", "bottom"]].set_visible(False)
    axes[0].set_yticks(range(12), [f"{i}: {place_label(i)}" for i in range(12)], fontsize=7)
    axes[0].set_ylabel("placement (jobs sharing a physical core)")
    fig.supxlabel("Spectre-V1 mitigation p_cfg (bit k = 1: site k index-masked, 0: LFENCE; 0 = all-LFENCE, 15 = all-mask)",
                  fontsize=9, y=0.0)
    cb = fig.colorbar(im, ax=axes, fraction=0.025, pad=0.01)
    cb.set_label("batch makespan (s), median of 2 reps")
    fig.suptitle(title,
                 fontsize=10, x=0.02, ha="left")
    fig.text(0.02, -0.07, "R = reference (all-LFENCE, AES-NI, pl 8)   I = layers optimized independently from R   "
             f"S = sequential (application first)   * = joint optimum.  Rep spread median {osum['median_rep_spread_pct']:.1f}%.", fontsize=7.5, color="#666")
    save(fig, name)


FAM = {"crosslayer": ("cross-layer LLM agent", "#00b894", "^"), "generic": ("generic LLM optimizer", "#f47230", "s")}
CONV = ("conventional optimizer", "#257de0", "o")
ORIG = ["independent", "seq_sched_first", "seq_app_first", "coordinate", "random", "greedy", "model_based", "generic", "crosslayer"]


def run_label(r):
    llm = (r.llm if isinstance(r.llm, str) else "").split(":")[-1].replace("claude-", "").replace("-5-5", " 5.5").replace("gpt-6.2-sol", "Codex")
    return f"{r.method}{' ' + llm if llm else ''} s{r.seed}"


def fig4():
    """Method comparison: selected config scored by oracle and by the independent confirmation block."""
    runs = pd.read_csv(P / "opt_runs.csv")
    runs = runs[runs.method.isin(ORIG) & (runs.run != "model_based_s2")]  # as originally published
    osum = json.load(open(P / "opt_oracle_summary.json"))
    conf = {}
    cf = ROOT / "results/raw/opt_ookay/confirm.jsonl"
    if cf.exists():
        conf = {j["key"]: j["summary"] for j in map(json.loads, open(cf))}
    order = {m: i for i, m in enumerate(["independent", "seq_sched_first", "seq_app_first", "coordinate", "random",
                                         "greedy", "model_based", "generic", "crosslayer"])}
    runs = runs.assign(o=runs.method.map(order)).sort_values(["o", "llm", "seed"], na_position="first").reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7.5, 0.28 * len(runs) + 1.4))
    for i, r in runs.iterrows():
        lab, col, mk = FAM.get(r.method, CONV)
        ax.plot(r.sel_oracle, i, marker=mk, color=col, ms=7, mfc="white", mew=1.6, ls="none")
        c = conf.get(r.selected)
        if c:
            ax.plot([min(c["makespans"]), max(c["makespans"])], [i, i], color=col, lw=2)
            ax.plot(c["makespan"], i, marker=mk, color=col, ms=7, ls="none")
        ax.text(ax.get_xlim()[1] if False else 6.45, i, f"{r.selected}", fontsize=6.5, va="center", color="#666")
    ax.axvline(osum["best"]["makespan"], color="#191919", lw=1, ls="--")
    ax.axvline(osum["reference_makespan"], color="#999", lw=1, ls=":")
    ax.text(osum["best"]["makespan"], -0.9, " joint optimum", fontsize=7, va="bottom")
    ax.text(osum["reference_makespan"], -0.9, "reference ", fontsize=7, ha="right", va="bottom", color="#666")
    ax.set_yticks(range(len(runs)), [run_label(r) for r in runs.itertuples()], fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlim(4.6, 6.9)
    ax.set_xlabel("batch makespan of the selected configuration (s)")
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker=m, color=c, ls="none", label=l) for l, c, m in (CONV, *FAM.values())]
    h += [Line2D([], [], marker="o", color="#444", mfc="white", ls="none", label="oracle value (2 reps)"),
          Line2D([], [], marker="o", color="#444", ls="-", label="confirmation median, range (6 reps)")]
    ax.legend(handles=h, fontsize=7, loc="center", bbox_to_anchor=(0.58, 0.45))
    fig.suptitle("Fig. 4  Selected configuration per method (budget 24 hardware evaluations, diagnostics charged)",
                 fontsize=10, x=0.02, ha="left")
    save(fig, "fig4_method_comparison")


def fig5():
    """Anytime performance: oracle value of the incumbent vs. budget used."""
    cur = pd.read_csv(P / "opt_curves.csv")
    cur = cur[cur.method.isin(ORIG) & ~cur.run.isin(["model_based_s2"])]
    osum = json.load(open(P / "opt_oracle_summary.json"))
    best = osum["best"]["makespan"]
    fams = [("conventional", lambda m: m not in FAM), ("generic", lambda m: m == "generic"),
            ("crosslayer", lambda m: m == "crosslayer")]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
    styles = ["-", "--", ":", "-."]
    mks = ["o", "s", "^", "D", "v", "P", "X", "*", "h", "<"]
    for ax, (fam, sel) in zip(axes, fams):
        lab, col, _ = FAM.get(fam, CONV)
        runs = [r for r in cur.run.unique() if sel(cur[cur.run == r].method.iloc[0])]
        G = []
        for rn in sorted(runs):
            d = cur[cur.run == rn]
            g = ((d.set_index("n").inc_oracle / best - 1) * 100).reindex(range(1, 25)).ffill()
            G.append(g)
            ax.step(g.index, g.values, where="post", color=col, lw=0.9, alpha=0.45)
        med = pd.concat(G, axis=1).median(axis=1)
        ax.step(med.index, med.values, where="post", color="#191919", lw=2.2, label=f"median of {len(G)} runs")
        ax.set_yscale("symlog", linthresh=1)
        ax.set_yticks([0, 1, 2, 5, 10, 20, 40], ["0", "1", "2", "5", "10", "20", "40"])
        ax.axhline(2, color="#999", lw=0.8, ls=":")
        ax.set_title(lab, fontsize=9)
        ax.set_xlabel("hardware evaluations used")
        ax.plot([], [], color=col, lw=0.9, alpha=0.6, label="individual run")
        ax.legend(fontsize=7, loc="upper right")
    axes[0].set_ylabel("incumbent gap to joint optimum (%)\n(oracle value of best-measured config)")
    fig.suptitle("Fig. 5  Sample efficiency: LLM agents reach within 2% of the optimum in 2-5 evaluations",
                 fontsize=10, x=0.02, ha="left")
    save(fig, "fig5_anytime")


def fig7(run="crosslayer_opus_s0", notes=((3, "I+G sibling pair sets a ~4.8 s floor for placements 0-8"),
                                          (6, "pair test: does P's mitigation change M's slowdown?"),
                                          (10, "isolated M: separates SMT vs shared-L3/DRAM cost"),
                                          (22, "hypothesis: one LFENCE at the rarest site frees issue slots for M"))):
    """Decision trace of one cross-layer agent run."""
    rd = ROOT / "results/raw/opt_ookay/runs" / run
    evs = [json.loads(l) for l in open(rd / "evaluations.jsonl")]
    D = [json.loads(l) for l in open(rd / "decisions.jsonl")]
    pred = {d["n_next"]: (d.get("decision") or {}).get("prediction", {}).get("makespan")
            for d in D if "decision" in d and isinstance((d.get("decision") or {}).get("prediction"), dict)}
    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    for e in evs:
        if e["kind"] == "diagnostic":
            ax.axvspan(e["n"] - .4, e["n"] + .4, color="#ddd", lw=0)
        elif e["kind"] == "eval":
            c = e["cfg"]
            ax.plot(e["n"], e["summary"]["makespan"], "o", color="#00b894", ms=6)
            if e["n"] in (1, 3, 9, 14, 22):
                ax.annotate(f"p{c['p_cfg']}/pl{c['place']}" + (" vpaes" if c['aes'] == 'vpaes' else ""), (e["n"], e["summary"]["makespan"]), fontsize=6,
                            xytext=(0, 6), textcoords="offset points", ha="center", color="#444")
    pn = sorted(k for k, v in pred.items() if isinstance(v, (int, float)))
    ax.plot(pn, [pred[k] for k in pn], "^", color="#f47230", mfc="white", ms=6, mew=1.3, ls="none")
    for k, (n, t) in enumerate(notes):
        ax.annotate(str(k + 1), (n, 7.35), fontsize=7, ha="center", fontweight="bold",
                    bbox=dict(boxstyle="circle,pad=0.2", fc="white", ec="#444", lw=0.8))
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    ax.legend(handles=[Line2D([], [], marker="o", color="#00b894", ls="none", label="measured makespan"),
                       Line2D([], [], marker="^", color="#f47230", mfc="white", ls="none", label="agent's prior prediction"),
                       Patch(color="#ddd", label="diagnostic (charged to budget)")], fontsize=7, loc="upper right",
              bbox_to_anchor=(1, 0.9))
    ax.set_xlabel("budget step"); ax.set_ylabel("makespan (s)")
    ax.set_xticks(range(1, 25)); ax.set_ylim(4.5, 7.6)
    fig.text(0.02, -0.06 - 0.0, "\n".join(f"({k + 1}) step {n}: {t}" for k, (n, t) in enumerate(notes)), fontsize=7.5,
             color="#444", va="top")
    fig.suptitle(f"Fig. 7  Cross-layer agent trace ({run_label(pd.Series(dict(method='crosslayer', llm='claude:claude-opus-5-5', seed=0)))})",
                 fontsize=10, x=0.02, ha="left")
    save(fig, "fig7_agent_trace")


INFO = [("black-box conventional", ["random", "greedy", "coordinate", "model_based"]),
        ("critical-path\n(per-job times + structure)", ["critical_path"]),
        ("per-job model\n(per-job times + structure)", ["model_perjob"]),
        ("LLM blind\n(makespan only, no descriptions)", ["blind"]),
        ("LLM makespan-only\n(makespan + descriptions)", ["mkonly"]),
        ("LLM full\n(per-job times + descriptions)", ["generic"])]


def fig8():
    """Experiment 5: anytime curves per information condition (W1), oracle-scored incumbents."""
    cur = pd.read_csv(P / "opt_curves.csv")
    best = json.load(open(P / "opt_oracle_summary.json"))["best"]["makespan"]
    fig, axes = plt.subplots(1, 6, figsize=(14, 3.2), sharey=True)
    for ax, (lab, ms) in zip(axes, INFO):
        G = []
        for rn in sorted(cur[cur.method.isin(ms)].run.unique()):
            d = cur[cur.run == rn]
            g = ((d.set_index("n").inc_oracle / best - 1) * 100).reindex(range(1, 25)).ffill()
            G.append(g)
            ax.step(g.index, g.values, where="post", color="#257de0", lw=0.9, alpha=0.5)
        med = pd.concat(G, axis=1).median(axis=1)
        ax.step(med.index, med.values, where="post", color="#191919", lw=2.2)
        ax.set_yscale("symlog", linthresh=1)
        ax.set_yticks([0, 1, 2, 5, 10, 20, 40], ["0", "1", "2", "5", "10", "20", "40"])
        ax.axhline(2, color="#999", lw=0.8, ls=":")
        ax.set_title(f"{lab}\n{len(G)} run{'s' if len(G) > 1 else ''}", fontsize=8)
        ax.set_xlabel("evaluations used", fontsize=8)
    axes[0].set_ylabel("incumbent gap to joint optimum (%)")
    from matplotlib.lines import Line2D
    axes[-1].legend(handles=[Line2D([], [], color="#257de0", alpha=0.6, lw=0.9, label="individual run"),
                             Line2D([], [], color="#191919", lw=2.2, label="median"),
                             Line2D([], [], color="#999", lw=0.8, ls=":", label="2% band")], fontsize=7, loc="upper right")
    fig.suptitle("Fig. 8  Information-matched baselines (W1, budget 24): descriptions, not per-job feedback, separate the LLM runs",
                 fontsize=10, x=0.02, y=1.1, ha="left")
    save(fig, "fig8_information_matched")


def fig9():
    """Experiment 6: W2 selected configuration per method, oracle value and confirmation median/range."""
    r = pd.read_csv(P / "w2_opt_runs.csv")
    osum = json.load(open(P / "w2_opt_oracle_summary.json"))
    cf = ROOT / "results/raw/opt_ookay_w2/confirm.jsonl"
    conf = {j["key"]: j["summary"] for j in map(json.loads, open(cf))} if cf.exists() else {}
    order = ["independent", "seq_sched_first", "seq_app_first", "critical_path", "model_based", "model_perjob", "mkonly", "generic"]
    r = r.assign(o=r.method.map(order.index)).sort_values("o").reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    for i, x in r.iterrows():
        col = "#f47230" if isinstance(x.llm, str) else "#257de0"
        ax.plot(x.sel_oracle, i, "o", color=col, ms=7, mfc="white", mew=1.6)
        c = conf.get(x.selected)
        if c:
            ax.plot([min(c["makespans"]), max(c["makespans"])], [i, i], color=col, lw=2)
            ax.plot(c["makespan"], i, "o", color=col, ms=7)
        ax.text(7.02, i, x.selected, fontsize=6.5, va="center", color="#666")
    ax.axvline(osum["best"]["makespan"], color="#191919", lw=1, ls="--")
    ax.axvline(osum["reference_makespan"], color="#999", lw=1, ls=":")
    ax.text(osum["best"]["makespan"], -0.8, " joint optimum", fontsize=7, va="bottom")
    ax.text(osum["reference_makespan"], -0.8, "reference ", fontsize=7, ha="right", va="bottom", color="#666")
    ax.set_yticks(range(len(r)), [run_label(x) for x in r.itertuples()], fontsize=7.5)
    ax.invert_yaxis(); ax.set_xlim(5.6, 7.35)
    ax.set_xlabel("W2 batch makespan of the selected configuration (s)")
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], marker="o", color="#257de0", ls="none", label="conventional"),
                       Line2D([], [], marker="o", color="#f47230", ls="none", label="LLM (Opus 5.5)"),
                       Line2D([], [], marker="o", color="#444", mfc="white", ls="none", label="oracle value (2 reps)"),
                       Line2D([], [], marker="o", color="#444", ls="-", label="confirmation median, range (6 reps)")],
              fontsize=7, loc="lower center", bbox_to_anchor=(0.55, 0.02))
    fig.suptitle("Fig. 9  Generalization workload W2: selected configuration per method (one run each, s0)",
                 fontsize=10, x=0.02, ha="left")
    save(fig, "fig9_w2_methods")


def fig10():
    import os
    os.environ["XL_WORKLOAD"] = "W2"  # placement labels use the W2 job names
    fig3("w2_opt_", "fig10_w2_oracle_heatmap",
         "Fig. 10  W2 exhaustive oracle (384 configs, Ookay; roles E, M, I, G = NPB SP, BT, LU, FT)")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("fig2", fig2), ("fig3", fig3), ("fig4", fig4), ("fig5", fig5), ("fig7", fig7), ("fig6", fig6), ("mech", mech), ("fig8", fig8), ("fig9", fig9), ("fig10", fig10)):
        if which in (name, "all"):
            fn()
