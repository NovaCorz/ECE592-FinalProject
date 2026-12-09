#!/usr/bin/env python3
"""Final-campaign figures (PNG + PDF in figures/). Same validated palette and style as the expansion campaign;
identity is never colour-only (legends, markers, direct labels; every number is also in REPORT tables)."""
import json, pathlib, sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

FC = pathlib.Path(__file__).resolve().parents[1]
R, FIG = FC / "results", FC / "figures"
C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"]
INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False})
CK = (4, 8, 12, 16)
ENV_LABEL = {"CMP": "CMP", "DOM": "DOM", "AMEM": "A-MEM (neg. control)", "DMEM": "D-MEM"}


def save(fig, name):
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(FIG / f"{name}.{ext}", dpi=200)
    plt.close(fig)


def fig_convergence():
    """Gap to the oracle of the best-so-far configuration after 4/8/12/16 evaluations: agents vs baselines."""
    S = json.load(open(R / "agents_summary.json"))
    envs = list(S)
    series = [("arms", "Gc", "Gc agent (informed)", C[0], "o", "-"), ("arms", "Gcb", "Gc agent (blind)", C[6], "s", "-"),
              ("baselines", "seq:app>os", "sequential app→OS", C[2], "^", "--"), ("baselines", "model_based", "model-based (Bayesian)", C[1], "D", "--"),
              ("baselines", "random", "random", C[3], "v", ":"), ("baselines", "critical_path", "critical-path heuristic", C[4], "P", ":")]
    fig, axs = plt.subplots(1, len(envs), figsize=(2.6 * len(envs), 3.0), sharey=False)
    for ax, e in zip(np.atleast_1d(axs), envs):
        for grp, k, lab, col, mk, ls in series:
            if grp == "baselines" and e == "DMEM" and k == "seq:app>os":
                k = "seq:app>crypto>os"
            v = S[e][grp].get(k)
            if not v:
                continue
            y = [100 * v[f"mean_gap@{c}"] for c in CK]
            ax.plot(CK, y, ls=ls, marker=mk, color=col, lw=1.6, ms=4.5, label=lab)
            if grp == "arms":  # per-seed spread
                for p in v["runs"]:
                    ax.plot(CK, [100 * p[f"gap@{c}"] for c in CK], color=col, lw=0.6, alpha=0.35)
        ax.set_title(ENV_LABEL.get(e, e), loc="left", fontsize=9, color=INK)
        ax.set_xticks(CK)
        ax.set_xlabel("evaluations")
        ax.set_ylim(bottom=-0.5)
    np.atleast_1d(axs)[0].set_ylabel("gap of best-so-far to oracle (%)")
    h, l = np.atleast_1d(axs)[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=6, fontsize=7, bbox_to_anchor=(0.5, -0.02))
    fig.subplots_adjust(bottom=0.25)
    save(fig, "figC1_agents_convergence")


def fig_costs():
    """LLM cost and hardware time per run (agents), and evaluations to reach within 2 % of the oracle."""
    S = json.load(open(R / "agents_summary.json"))
    arms = [("Gc", "Gc informed", C[0]), ("Gcb", "Gc blind", C[6]), ("F", "F single", C[2]), ("H", "H dual", C[1])]
    fig, ax = plt.subplots(figsize=(5.2, 2.6))
    xs, labs = 0, []
    for e, row in S.items():
        for a, lab, col in arms:
            if a in row["arms"]:
                c = [p["cost_usd"] for p in row["arms"][a]["runs"]]
                ax.bar(xs, np.mean(c), color=col, width=0.8, label=lab if lab not in [t.get_label() for t in ax.patches] else None)
                ax.plot([xs] * len(c), c, "k.", ms=3)
                labs.append((xs, f"{e}\n{a}"))
                xs += 1
        xs += 0.6
    ax.set_xticks([x for x, _ in labs], [t for _, t in labs], fontsize=6)
    ax.set_ylabel("LLM cost per run (US$)")
    h, l = ax.get_legend_handles_labels()
    seen = {}
    for hh, ll in zip(h, l):
        seen.setdefault(ll, hh)
    ax.legend(seen.values(), seen.keys(), fontsize=7, ncol=4, loc="upper left")
    save(fig, "figC3_costs")


def fig_ablation():
    """Architecture-knowledge ablation: evaluations until the best-so-far is within 2 % of the oracle (17 = never),
    informed Gc vs blind Gcb, one dot per seed; the application-first sequential median for reference."""
    S = json.load(open(R / "agents_summary.json"))
    envs = [e for e in S if "Gcb" in S[e]["arms"]]
    fig, ax = plt.subplots(figsize=(4.6, 2.6))
    for i, e in enumerate(envs):
        for d, (a, lab, col, mk) in zip((-0.15, 0.15), (("Gc", "informed", C[0], "o"), ("Gcb", "blind", C[6], "s"))):
            v = [p["first_within_2pct"] or 17 for p in S[e]["arms"][a]["runs"]]
            ax.plot([i + d] * len(v), v, mk, color=col, ms=6, mec="white", mew=1, label=lab if i == 0 else None, alpha=0.9)
        seq = next(k for k in ("seq:app>os", "seq:app>crypto>os") if k in S[e]["baselines"])
        ax.plot([i - 0.35, i + 0.35], [S[e]["baselines"][seq]["median_first_within_2pct"]] * 2, color=C[2], lw=2, ls="--",
                label="sequential app→OS (median of 20)" if i == 0 else None)
    ax.set_xticks(range(len(envs)), [ENV_LABEL.get(e, e) for e in envs])
    ax.set_ylabel("evaluations to within 2 % of oracle")
    ax.set_ylim(0, 18)
    ax.legend(fontsize=7, loc="upper left")
    save(fig, "figC2_informed_vs_blind")


def fig_methods():
    """Joint vs independent vs sequential (natural per-layer budget) on every replayed landscape; gap to the oracle."""
    envs = [p.stem.replace("baselines_", "") for p in sorted(R.glob("baselines_*.json"))]
    fig, axs = plt.subplots(1, len(envs), figsize=(2.3 * len(envs), 2.9))
    for ax, e in zip(np.atleast_1d(axs), envs):
        b = json.load(open(R / f"baselines_{e}.json"))
        keys = ["independent"] + sorted(k for k in b["methods"] if k.startswith("seq:"))
        vals = [100 * b["methods"][k]["natural"]["final_gap"] for k in keys] + [0.0]
        labs = ["indep."] + [k[4:].replace("crypto", "C").replace("app", "A").replace("os", "O") for k in keys[1:]] + ["joint"]
        cols = [C[1]] + [C[2]] * (len(keys) - 1) + [C[0]]
        y = np.arange(len(vals))
        ax.barh(y, vals, color=cols, height=0.7)
        ax.set_xlim(0, max(vals) * 1.3 + 0.1)
        for yy, v in zip(y, vals):
            ax.text(v + 0.02 * ax.get_xlim()[1], yy, f"{v:.1f}", va="center", fontsize=7, color=INK)
        ax.set_yticks(y, labs, fontsize=7)
        ax.invert_yaxis()
        ax.set_title(ENV_LABEL.get(e, e), loc="left", fontsize=9, color=INK)
        ax.set_xlabel("gap to oracle (%)")
    save(fig, "figS1_joint_vs_indep_seq")


def fig_mo():
    """Gap to the joint optimum of independent, best and worst sequential order, and app+OS pairwise (3-layer only),
    per objective (panels) and landscape (rows). Whiskers: bootstrap 95 % CI of the independent gap."""
    S = json.load(open(R / "mo_summary.json"))
    objs = [("makespan", "batch makespan"), ("mean_ct", "mean completion time"), ("inv_ws_ref", "weighted speedup (ref)"),
            ("max_slowdown", "max slowdown"), ("c_s_per_gib", "crypto throughput")]
    lands = [n for n in ("A_W1", "A_CMP", "A_DOM", "A_MEM", "A_CRY", "D_MIX", "D_CMP", "D_MEM", "U") if n in S]
    lab = {n: n.replace("A_", "").replace("D_", "D-") + (" (Upgrade)" if n == "U" else "") for n in lands}
    fig, axs = plt.subplots(1, len(objs), figsize=(2.25 * len(objs), 0.32 * len(lands) + 1.3), sharey=True)
    for ax, (k, title) in zip(axs, objs):
        for y, n in enumerate(lands):
            o = S[n]["objectives"].get(k)
            if not o:
                ax.text(0.5, y, "n/a", va="center", ha="center", fontsize=6, color=INK2, transform=ax.get_yaxis_transform())
                continue
            m = o["methods"]
            seq = sorted(100 * v["gap_to_joint"] for x, v in m.items() if x.startswith("seq:"))
            ax.plot([seq[0], seq[-1]], [y, y], color=C[2], lw=1.2, alpha=0.6)
            ax.plot(seq[0], y, "^", color=C[2], ms=5, label="best sequential order")
            ax.plot(seq[-1], y, "v", color=C[2], ms=5, mfc="white", label="worst sequential order")
            ind = m["independent"]
            ax.errorbar(100 * ind["gap_to_joint"], y + 0.22, xerr=[[100 * max(0, ind["gap_to_joint"] - ind["boot_gap_ci95"][0])],
                        [100 * max(0, ind["boot_gap_ci95"][1] - ind["gap_to_joint"])]], fmt="o", color=C[1], ms=4, lw=0.8,
                        capsize=2, label="independent (95 % CI)")
            if "pair:app+os" in m:
                ax.plot(100 * m["pair:app+os"]["gap_to_joint"], y - 0.22, "s", color=C[0], ms=4, label="app+OS joint, crypto at baseline")
        ax.set_title(title, loc="left", fontsize=8, color=INK)
        ax.set_xlabel("gap to joint (%)", fontsize=7)
        ax.set_xlim(left=-1)
    axs[0].set_yticks(range(len(lands)), [lab[n] for n in lands], fontsize=7)
    axs[0].invert_yaxis()
    h, l = axs[0].get_legend_handles_labels()
    for ax in axs[1:]:
        hh, ll = ax.get_legend_handles_labels()
        h, l = h + hh, l + ll
    seen = {}
    for hh, ll in zip(h, l):
        seen.setdefault(ll, hh)
    fig.legend(seen.values(), seen.keys(), loc="lower center", ncol=4, fontsize=7, bbox_to_anchor=(0.5, -0.01))
    fig.subplots_adjust(bottom=0.22)
    save(fig, "figM1_objectives_methods")


def fig_u():
    """Experiment U (Upgrade, 2 SMT cores): (a) P's slowdown vs its own standalone time by build and SMT sibling (I1);
    (b) the sibling's slowdown by P's build (I4); (c) C's slowdown by implementation and sibling (I2)."""
    U = json.load(open(R / "u_interactions.json"))
    apps = list(U["I1"])
    sib_col = {"pPC": (C[0], "o", "sibling C (AES-GCM)"), "pPE": (C[1], "s", "sibling E (ep.A)"), "pPM": (C[2], "^", "sibling M (mg.A)"),
               "float": (INK2, "x", "float (OS-scheduled)")}
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.1), gridspec_kw={"width_ratios": [1.2, 1.2, 0.8]})
    x = np.arange(len(apps))
    for o, (col, mk, lab) in sib_col.items():
        axs[0].plot(x, [U["I1"][a][o]["slowdown"] for a in apps], mk, color=col, ms=6, label=lab, ls="none")
    axs[0].set_title("(a) P slowdown vs own standalone, by sibling", loc="left", fontsize=8, color=INK)
    for o in ("pPC", "pPE", "pPM"):
        col, mk, lab = sib_col[o]
        axs[1].plot(x, [U["I4"][o][a]["sib_slowdown"] for a in apps], mk, color=col, ms=6, label=lab, ls="none")
    axs[1].set_title("(b) slowdown of P's sibling, by P's build", loc="left", fontsize=8, color=INK)
    for ax in axs[:2]:
        ax.set_xticks(x, [a.replace("_", "\n") for a in apps], fontsize=7)
        ax.set_ylabel("time / standalone time", fontsize=7)
        ax.axhline(1, color=GRID, lw=1)
    cr = list(U["I2"])
    xc = np.arange(len(cr))
    for o, (col, mk, lab) in [(k, v) for k, v in sib_col.items()]:
        sib = {"pPC": "P", "pPE": "M", "pPM": "E", "float": "–"}[o]
        axs[2].plot(xc, [U["I2"][c][o]["slowdown"] for c in cr], mk, color=col, ms=6, ls="none",
                    label={"pPC": "C next to P", "pPE": "C next to M", "pPM": "C next to E", "float": "float"}[o])
    axs[2].set_xticks(xc, [c.split("@")[0] for c in cr], fontsize=7)
    axs[2].set_title("(c) C slowdown, by implementation", loc="left", fontsize=8, color=INK)
    axs[0].legend(fontsize=6, loc="upper right")
    axs[1].legend(fontsize=6, loc="lower left")
    axs[2].legend(fontsize=6, loc="center right")
    save(fig, "figU1_upgrade_interactions")


if __name__ == "__main__":
    F = {"convergence": fig_convergence, "costs": fig_costs, "ablation": fig_ablation, "methods": fig_methods, "mo": fig_mo, "u": fig_u}
    for f in sys.argv[1:] or list(F):
        F[f]()
