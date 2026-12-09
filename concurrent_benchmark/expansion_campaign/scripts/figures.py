#!/usr/bin/env python3
"""Campaign figures (PNG + PDF in figures/). Palette: validated categorical reference palette (dataviz skill);
identity is never color-only (legends + value labels; tables in the report)."""
import json, re, glob, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import camp

C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"]
INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"
R = camp.CAMP / "results"
FIG = camp.CAMP / "figures"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False})


def save(fig, name):
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(FIG / f"{name}.{ext}", dpi=200)
    plt.close(fig)


def methods_bars(S, scen_names, keys, labels, name, title):
    fig, ax = plt.subplots(figsize=(7.2, 0.55 * len(scen_names) + 1.4))
    h = 0.8 / len(keys)
    for j, (k, lab) in enumerate(zip(keys, labels)):
        for i, s in enumerate(scen_names):
            m = S[s]["methods"]
            kk = k(m) if callable(k) else k
            v = m[kk]
            y = i + (j - (len(keys) - 1) / 2) * h
            ci = v["boot_improvement_ci95"]
            ax.barh(y, 100 * v["improvement_vs_baseline"], height=h * 0.86, color=C[j], label=lab if i == 0 else None)
            ax.errorbar(100 * v["improvement_vs_baseline"], y, xerr=[[100 * (v["improvement_vs_baseline"] - ci[0])], [100 * (ci[1] - v["improvement_vs_baseline"])]],
                        fmt="none", ecolor=INK2, lw=0.8, capsize=1.5)
            ax.text(100 * max(ci[1], v["improvement_vs_baseline"]) + 0.6, y, f"{100 * v['improvement_vs_baseline']:.1f}", va="center", fontsize=6.5, color=INK)
    ax.set_yticks(range(len(scen_names)), [s.replace("_old_oracle", " (2026-11 oracle)") for s in scen_names])
    ax.invert_yaxis()
    ax.set_xlabel("makespan improvement over the conservative baseline (%)")
    ax.set_title(title, loc="left", fontsize=9, color=INK)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12 - 0.3 / len(scen_names)), fontsize=7, ncol=len(keys))
    save(fig, name)


def fig_A():
    S = json.load(open(R / "A_summary.json"))
    scen = [s for s in ("W1", "MEM", "CMP", "CRY", "DOM", "W1_old_oracle", "W2_old_oracle") if s in S]
    methods_bars(S, scen, ["independent", "seq:os>app", "seq:app>os", "joint"],
                 ["independent", "sequential OS→app", "sequential app→OS", "joint"], "fig1_A_methods",
                 "Exp A: optimization methods across workload scenarios (Ookay; 95% bootstrap CI)")
    new = [s for s in ("W1", "MEM", "CMP", "CRY", "DOM") if s in S]
    fig, axs = plt.subplots(1, len(new), figsize=(2.3 * len(new), 2.8), sharey=False)
    x = [100, 47, 20, 7, 0]
    for ax, s in zip(np.atleast_1d(axs), new):
        land = {tuple(k.split("|")): v[0] for k, v in S[s]["landscape"].items()}
        cells = S[s]["max_2x2_interaction"]["cells"]
        show = ["part2", "coresched"] + sorted({c[1] for c in cells} - {"part2", "coresched"})
        for j, o in enumerate(show):
            y = [land.get((str(p), o)) for p in camp.P_LEVELS]
            ax.plot(x, y, marker="o", ms=3.5, lw=1.6, color=C[j], label=S[s]["os_levels"][o])
        ax.set_title(s, fontsize=9, loc="left", color=INK)
        ax.set_xlabel("LFENCE share of P's protected loads (%)", fontsize=7)
        ax.invert_xaxis()
        ax.legend(fontsize=5.5, loc="upper right")
    np.atleast_1d(axs)[0].set_ylabel("batch makespan (s)")
    fig.suptitle("Exp A: app mitigation × OS policy (lines = OS levels incl. the strongest 2×2 crossing pair)", fontsize=9, x=0.01, ha="left")
    save(fig, "fig2_A_interaction")


def fig_B():
    B = json.load(open(R / "screen_B_upgrade.json"))["builds"]
    fig, ax = plt.subplots(figsize=(5.6, 3.8))
    for j, (b, e) in enumerate(B.items()):
        own = [e[c]["smt_pen"] for c in ("ep", "mg", "cg", "aes") if "smt_pen" in e[c]]
        co = [e[c]["co_pen"] for c in ("ep", "mg", "cg", "aes") if "co_pen" in e[c]]
        if own and co:
            ax.scatter(np.mean(own), np.mean(co), s=40 + 12 * e["solo"], color=C[j % len(C)], edgecolor="white", lw=1.5, zorder=3)
            ax.annotate(f"{b} ({e['solo']:.2f} s solo)", (np.mean(own), np.mean(co)), xytext={"icx_slhlf": (-10, 9), "gcc13_L1_cfg00": (6, 10), "icx_lfence": (6, -10)}.get(b, (6, 3)), textcoords="offset points", fontsize=7, color=INK)
    ax.set_xlim(right=ax.get_xlim()[1] + 0.12)
    ax.set_xlabel("own slowdown when SMT sibling is busy (mean over co-runners)")
    ax.set_ylabel("slowdown it imposes on the sibling")
    ax.set_title("Exp B: Spectre-V1 mitigation builds on one SMT core (Upgrade)", loc="left", fontsize=10, color=INK)
    save(fig, "fig3_B_mitigations_smt")


def fig_C():
    Cs = json.load(open(R / "screen_C_upgrade.json"))["impls"]
    impls = [i for i in Cs if Cs[i]["solo"].get("r16384") and i != "bssl_ct64"]
    conds = [("solo", "solo"), ("pl", "+ P LFENCE"), ("pm", "+ P mask"), ("ep", "+ ep.A"), ("mg", "+ mg.A")]
    fig, ax = plt.subplots(figsize=(7, 3.4))
    w = 0.8 / len(conds)
    for j, (c, lab) in enumerate(conds):
        ys = [Cs[i]["solo"]["r16384"] if c == "solo" else Cs[i][c].get("t_sib") for i in impls]
        xs = np.arange(len(impls)) + (j - 2) * w
        ax.bar(xs, [y or 0 for y in ys], width=w * 0.9, color=C[j], label=lab if c == "solo" else lab + " on SMT sibling")
    ax.set_xticks(range(len(impls)), impls)
    ax.set_ylabel("time for 8 GiB AES-128-GCM (s)")
    ax.set_title("Exp C: AES-GCM implementations, solo and with an SMT-sibling co-runner (Upgrade, 16 KiB requests)", loc="left", fontsize=9, color=INK)
    ax.legend(fontsize=7, ncol=3)
    save(fig, "fig4_C_crypto")


def fig_D():
    p = R / "D_summary.json"
    if not p.exists():
        return
    S = json.load(open(p))
    envs = [e for e in ("MIX", "CMP", "MEM") if e in S]
    best_seq = lambda m: min((k for k in m if k.startswith("seq:")), key=lambda k: m[k]["makespan"])
    worst_seq = lambda m: max((k for k in m if k.startswith("seq:")), key=lambda k: m[k]["makespan"])
    best_pair = lambda m: min((k for k in m if k.startswith("pair:")), key=lambda k: m[k]["makespan"])
    methods_bars(S, envs, ["independent", worst_seq, best_seq, best_pair, "joint"],
                 ["independent", "worst sequential order", "best sequential order", "best pairwise joint", "full 3-layer joint"],
                 "fig5_D_methods", "Exp D: three-layer optimization (Ookay; 95% bootstrap CI)")
    fig, ax = plt.subplots(figsize=(7, 3.2))
    keys = sorted(k for k in S[envs[0]]["methods"] if k.startswith(("seq:", "pair:")))
    for j, e in enumerate(envs):
        m = S[e]["methods"]
        ax.scatter(range(len(keys)), [100 * m[k]["gap_to_joint"] for k in keys], color=C[j], s=28, label=e, zorder=3, marker="osD"[j])
    ax.set_xticks(range(len(keys)), [k.replace("seq:", "seq ").replace("pair:", "pair ").replace(">", "→") for k in keys], rotation=35, ha="right", fontsize=7)
    ax.set_ylabel("gap to full joint optimum (%)")
    ax.set_title("Exp D: sequential order sensitivity and pairwise vs full joint", loc="left", fontsize=10, color=INK)
    ax.legend(fontsize=7)
    save(fig, "fig6_D_order_pairwise")


def fig_hw():
    rows = {}
    for f in sorted(glob.glob(str(camp.CAMP / "raw/hwgen/*.out"))):
        cpu = f.rsplit("/", 1)[-1].split("_")[0]
        d = {}
        for l in open(f):
            if l.startswith("RES") and "kind=spectre" in l:
                d.setdefault(re.search(r"name=(\S+)", l).group(1), []).append(int(re.search(r'"elapsed_ns":(\d+)', l).group(1)) / 1e9)
        rows[cpu] = {k: statistics.median(v) for k, v in d.items()}
    B = json.load(open(R / "screen_B_upgrade.json"))["builds"]
    rows = {"coffeelake (Upgrade)": {b: e["solo"] for b, e in B.items()}, **rows}
    builds = ["gcc13_L1_cfg00", "icx_lfence", "icx_slh", "gcc13_L1_cfg15", "gcc13_L1_cfg07", "icx_mask"]
    fig, ax = plt.subplots(figsize=(7, 3.2))
    w = 0.8 / len(rows)
    for j, (cpu, d) in enumerate(rows.items()):
        ys = [d[b] / d["icx_mask"] for b in builds]
        ax.bar(np.arange(len(builds)) + (j - (len(rows) - 1) / 2) * w, ys, width=w * 0.9, color=C[j], label=cpu)
    ax.set_xticks(range(len(builds)), builds, fontsize=7)
    ax.set_ylabel("solo time relative to icx_mask")
    ax.set_title("Hardware generalization: solo cost of Spectre-V1 mitigations by CPU", loc="left", fontsize=10, color=INK)
    ax.legend(fontsize=7)
    save(fig, "fig7_hw_mitigation_cost")


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    for f in (fig_A, fig_B, fig_C, fig_D, fig_hw):
        try:
            f()
            print("ok", f.__name__)
        except Exception as e:  # noqa: BLE001  (partial data while the campaign runs)
            print("skip", f.__name__, type(e).__name__, e)
