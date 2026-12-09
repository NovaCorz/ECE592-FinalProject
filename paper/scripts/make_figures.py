#!/usr/bin/env python3
"""Regenerate every data figure of the final paper from the original artifacts (read-only).
usage: make_figures.py   (run with /gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python)
Outputs: ../paper/figs/*.pdf and ../paper/figs/figure_data.json (every plotted number)."""
import glob, json, pathlib, statistics, sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[2] / "concurrent_benchmark"
PAPER = pathlib.Path(__file__).resolve().parents[1]
PARTNER = pathlib.Path(__file__).resolve().parents[1] / "partner_tables"
OUT = PAPER / "figs"
OUT.mkdir(parents=True, exist_ok=True)
DATA = {}

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Nimbus Roman", "Times New Roman", "DejaVu Serif"],
    "font.size": 7.5, "axes.labelsize": 7.5, "axes.titlesize": 7.5, "legend.fontsize": 6.5,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "lines.linewidth": 1.0, "lines.markersize": 4,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "legend.frameon": False,
    "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False, "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02})
COL, DCOL = 3.4, 7.0
ACC = "#b2182b"  # single accent: marks the configuration a method/selection actually chose


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)


# ------------------------------------------------------------------ Ookay landscapes (Experiment A, W1 oracle)
sys.path[:0] = [str(ROOT / "expansion_campaign/scripts"), str(ROOT / "scripts")]
import analyze_A as A  # noqa: E402
import camp  # noqa: E402

LA, JA = A.load(camp.CAMP / "raw/A.jsonl")
OSL = json.load(open(ROOT / "expansion_campaign/results/A_summary.json"))["DOM"]["os_levels"]
OSL_W1 = json.load(open(ROOT / "expansion_campaign/results/A_summary.json"))["CMP"]["os_levels"]  # same job letters as W1


# Linux admin-guide "Hardware vulnerabilities" table of contents, counted per kernel release (fetched 2026-12-09 from
# https://www.kernel.org/doc/html/<ver>/admin-guide/hw-vuln/index.html; v4.19 has no section, only the L1TF page;
# "latest" = docs.kernel.org, labeled 7.4.0-rc6). Entries include mitigation pages (e.g., Core Scheduling).
HWVULN = [("4.19", 2018.8, 1), ("5.4", 2019.9, 5), ("5.10", 2020.95, 6), ("5.15", 2021.8, 8), ("6.1", 2022.95, 9),
          ("6.6", 2023.8, 12), ("6.12", 2024.9, 13), ("7.4-rc6", 2026.9, 18)]


def fig_dom_crossing():
    """Fig. 1: (a) documented hardware-vulnerability entries per Linux release; (b) DOM 2x2 reversal."""
    L = LA["DOM"]
    fig, (a0, ax) = plt.subplots(1, 2, figsize=(COL, 1.85), gridspec_kw={"width_ratios": [1, 1.55]})
    yrs, cnt = [h[1] for h in HWVULN], [h[2] for h in HWVULN]
    a0.plot(yrs, cnt, "o-", color="k", ms=3, lw=0.9)
    for v, y, c in HWVULN:
        if v in ("4.19", "5.10", "6.1", "6.12", "7.4-rc6"):
            a0.annotate(v, (y, c), xytext=(-3, 4) if v != "4.19" else (4, -1), textcoords="offset points", fontsize=5.3, va="bottom" if v != "4.19" else "top",
                        ha="right" if v != "4.19" else "left")
    a0.set_xlim(2018.2, 2027.4)
    a0.set_ylim(0, 21)
    a0.set_xticks([2019, 2021, 2023, 2025])
    a0.set_xlabel("kernel release year")
    a0.set_ylabel("documented entries")
    a0.set_title("(a) Linux hw-vuln docs", loc="left")
    pls = [("pl07", "P isolated"), ("pl03", "P shares with I")]
    d = {"hwvuln_docs": HWVULN}
    for (pl, lab), ls, mk in zip(pls, ["-", "--"], ["o", "s"]):
        ys = [L[(0, pl)], L[(15, pl)]]
        m = [np.mean(y) for y in ys]
        ax.plot([0, 1], m, ls=ls, marker=mk, color="k", mfc="k" if mk == "o" else "white", label=f"{lab}: {OSL[pl]}")
        for x, y in zip([0, 1], ys):
            ax.scatter([x + (-0.05 if mk == "o" else 0.05)] * len(y), y, s=5, color="0.55", zorder=1, lw=0)
        d[pl] = {"desc": OSL[pl], "cfg00_reps": ys[0], "cfg15_reps": ys[1], "means": m}
    ax.set_xticks([0, 1], ["all-LFENCE\n(cfg00)", "all-mask\n(cfg15)"])
    ax.set_xlim(-0.3, 1.3)
    ax.set_ylabel("batch makespan (s)")
    ax.set_ylim(4, 8.9)
    ax.legend(loc="upper center", handlelength=1.8, fontsize=5.5, borderaxespad=0.1)
    ax.set_title("(b) DOM batch, Kaby Lake", loc="left")
    fig.tight_layout(w_pad=0.6)
    DATA["fig1_dom_crossing"] = d
    save(fig, "fig1_dom_crossing")


def lfence_share(c):
    f = [1, .5, .25, .125]
    return 100 * sum(f[i] for i in range(4) if not (c >> i) & 1) / 1.875


def fig_w1_sweep():
    """Fig. 3: W1 exhaustive oracle (2026-11), 16 mitigation mixes x 12 pinned placements; two placements + per-job."""
    Lo, Jo, _ = A.oracle_landscape(ROOT / "results/raw/opt_ookay/oracle/oracle.jsonl")
    cs = sorted(range(16), key=lambda c: -lfence_share(c))
    x = [lfence_share(c) for c in cs]
    pls = {"pl11": ("P alone; E+M share a core", "-", "o", "k"), "pl07": ("P+M share a core; E+C share", "--", "s", "white")}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(DCOL, 1.7), sharex=True)
    d = {"lfence_share_pct": x, "cfg_order": cs}
    allpl = sorted({k[1] for k in Lo})
    best = [min(np.mean(Lo[(c, p)]) for p in allpl) for c in cs]
    a1.plot(x, best, color="0.7", lw=2.5, label="best of 12 pinned placements", zorder=0)
    d["best_of_12"] = best
    for pl, (lab, ls, mk, mfc) in pls.items():
        m = [np.mean(Lo[(c, pl)]) for c in cs]
        a1.plot(x, m, ls=ls, marker=mk, color="k", mfc=mfc, ms=3.2, label=f"{OSL_W1[pl]}  ({lab})")
        d[pl] = {"desc": OSL_W1[pl], "makespan": m, "reps": [Lo[(c, pl)] for c in cs]}
    a1.set_xlim(102, -2)
    a1.set_ylim(4.6, 7.9)
    a1.set_xlabel("share of protected lookups executed with LFENCE (%)")
    a1.set_ylabel("batch makespan (s)")
    a1.legend(loc="upper right", fontsize=6)
    a1.set_title("(a) makespan of two placements across mitigation mixes", loc="left")
    # (b) per-job completion inside the two placements: P vs the slowest non-P job
    for pl, (lab, ls, mk, mfc) in pls.items():
        P = [np.mean([j["P"] for j in Jo[(c, pl)]]) for c in cs]
        other = [np.mean([max(v for k, v in j.items() if k != "P") for j in Jo[(c, pl)]]) for c in cs]
        a2.plot(x, P, ls=ls, marker=mk, color="k", mfc=mfc, ms=3.2, label=f"{pl}: P (protected app)")
        a2.plot(x, other, ls=ls, color="0.55", lw=1.6, label=f"{pl}: slowest other job")
        d[pl]["P_completion"], d[pl]["slowest_other"] = P, other
    a2.set_xlabel("share of protected lookups executed with LFENCE (%)")
    a2.set_ylabel("completion time (s)")
    a2.legend(loc="upper right", ncol=2, columnspacing=0.8, fontsize=6)
    a2.set_ylim(2, 8.4)
    a2.set_title("(b) which job sets the makespan", loc="left")
    DATA["fig3_w1_sweep"] = d
    save(fig, "fig3_w1_sweep")


def fig_dom_jobs():
    """Fig. 4: per-job completion times in DOM for the 2x2 of Fig. 1."""
    J = JA["DOM"]
    order = ["P", "E", "I", "C", "M", "G"]
    names = {"P": "P  Spectre-V1 lookup (A)", "E": "E  ep.A (A)", "I": "I  is.A x3 (A)", "C": "C  AES-GCM (B)",
             "M": "M  mg.A x3 (B)", "G": "G  cg.A x3 (B)"}
    fig, axs = plt.subplots(1, 2, figsize=(DCOL, 1.45), sharey=True, sharex=True)
    d = {}
    for ax, pl in zip(axs, ["pl07", "pl03"]):
        for app, mk, mfc, lab in [(0, "o", "k", "all-LFENCE build"), (15, "o", "white", "all-mask build")]:
            reps = J[(app, pl)]
            t = {n: float(np.mean([r[n] for r in reps])) for n in order}
            ys = np.arange(len(order))[::-1] + (0.12 if app == 0 else -0.12)
            ax.scatter([t[n] for n in order], ys, marker=mk, facecolors=mfc, edgecolors="k", s=16, zorder=3, label=lab)
            ms = max(t.values())
            ax.axvline(ms, color="k", ls="-" if app == 0 else "--", lw=0.7)
            ax.text(ms + (0.08 if app == 0 else -0.08), -0.85, f"makespan {ms:.2f} s",
                    fontsize=6, ha="left" if app == 0 else "right")
            d[f"{pl}|cfg{app:02d}"] = t
        ax.set_yticks(range(len(order))[::-1], [names[n] for n in order])
        ax.set_title(f"({'a' if pl == 'pl07' else 'b'}) {OSL[pl]}", loc="left")
        ax.set_xlabel("completion time (s)")
        ax.set_xlim(0, 7.8)
        ax.set_ylim(-1.2, len(order) - 0.5)
    axs[0].legend(loc="lower left", handletextpad=0.2)
    DATA["fig4_dom_jobs"] = d
    save(fig, "fig4_dom_jobs")


# ------------------------------------------------------------------ partner's integrated request benchmark (tables only)
def parse_partner(name):
    rows = []
    for l in open(PARTNER / name):
        if "&" in l and "Machine" not in l and "midrule" not in l and "cmidrule" not in l:
            cells = [c.strip().rstrip("\\").strip() for c in l.split("&")]
            if cells[0] and not cells[0].startswith("\\"):
                rows.append(cells)
    return rows


def num(s):
    return float(s.replace("\\,", "").replace("$\\times$", "").replace("\\%", "").replace("+", "").replace("$^\\dagger$", "").replace("$", ""))


def fig_partner():
    """Fig. 2: AES-NI 4-way benefit with LFENCE vs masking, against each machine's LFENCE overhead."""
    eff = {r[0]: r for r in parse_partner("interaction_effect.tex")}
    cost = {r[0]: r for r in parse_partner("protection_cost.tex")}
    orc = {r[0]: r for r in parse_partner("oracle.tex") if r[0] in eff}
    d = {}
    for m in eff:
        over = num(cost[m][4])
        base = num(orc[m][1])                       # LFENCE all sites, AES-NI 1 block, 1 worker (ns/request)
        b_l, b_m = num(eff[m][1]), num(eff[m][2])   # % time saved by 4-way vs 1-block
        mask_ratio = num(eff[m][3])                 # mask/LFENCE time at AES-NI 1-block
        d[m] = {"lfence_overhead_pct": over, "saved_pct_lfence": b_l, "saved_pct_mask": b_m,
                "saved_ns_lfence": base * b_l / 100, "saved_ns_mask": base * mask_ratio * b_m / 100,
                "base_ns": base, "mask_over_lfence": mask_ratio}
    ms = sorted(d, key=lambda m: d[m]["lfence_overhead_pct"])
    x = [d[m]["lfence_overhead_pct"] for m in ms]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL, 1.9))
    for ax, key, yl in [(a1, "saved_pct", "4-way saving (% of request)"), (a2, "saved_ns", "4-way saving (ns/request)")]:
        ax.plot(x, [d[m][key + "_mask"] for m in ms], "o", mfc="white", mec="k", ms=3.5, label="sites index-masked")
        ax.plot(x, [d[m][key + "_lfence"] for m in ms], "o", color="k", ms=3.5, label="sites LFENCE")
        for m in ms:
            ax.plot([d[m]["lfence_overhead_pct"]] * 2, [d[m][key + "_lfence"], d[m][key + "_mask"]], color="0.7", lw=0.6, zorder=0)
        ax.set_xlabel("LFENCE overhead (%)")
        ax.set_ylabel(yl)
        ax.set_ylim(bottom=0)
    a1.set_title("(a) relative", loc="left")
    a2.set_title("(b) absolute", loc="left")
    h, l = a1.get_legend_handles_labels()
    fig.tight_layout(w_pad=1.0, rect=(0, 0, 1, 0.9))
    fig.legend(h, l, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.0), handletextpad=0.1)
    DATA["fig2_partner_aes_x_spectre"] = d
    save(fig, "fig2_partner_interaction")


# ------------------------------------------------------------------ Upgrade compiler screen (Experiment B screen)
def fig_compiler():
    b = json.load(open(ROOT / "expansion_campaign/results/screen_B_upgrade.json"))["builds"]
    lab = {"gcc13_L1_cfg00": "GCC LFENCE", "gcc13_L1_cfg15": "GCC mask", "gcc13_L1_cfg07": "GCC mixed",
           "icx_lfence": "icx LFENCE", "icx_mask": "icx mask", "icx_slh": "icx SLH"}
    off = {"GCC LFENCE": (3, -9), "GCC mask": (5, -2), "GCC mixed": (5, -3), "icx LFENCE": (-4, 4), "icx mask": (5, -2),
           "icx SLH": (-5, -3)}
    off2 = {"GCC LFENCE": (-5, 2), "GCC mask": (5, -2), "GCC mixed": (5, -6), "icx LFENCE": (-6, -1), "icx mask": (5, 1),
            "icx SLH": (6, -5)}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL, 1.85), sharex=True)
    d = {}
    for k, n in lab.items():
        r = b[k]
        own = [r[c]["smt_pen"] for c in ("ep", "mg", "cg", "aes")]
        imp = r["aes"].get("co_pen")
        d[n] = {"solo_s": r["solo"], "own_slowdown_ep_mg_cg_aes": own, "imposed_on_aes": imp}
        mk = "s" if "LFENCE" in n else ("^" if "SLH" in n else "o")
        mfc = "k" if n.startswith("GCC") else "white"
        a1.errorbar(r["solo"], np.mean(own), yerr=[[np.mean(own) - min(own)], [max(own) - np.mean(own)]], fmt=mk,
                    mfc=mfc, mec="k", ecolor="0.5", elinewidth=0.7, capsize=1.5, ms=3.8)
        a1.annotate(n, (r["solo"], np.mean(own)), xytext=off[n], textcoords="offset points", fontsize=5.6,
                    ha="right" if off[n][0] < 0 else "left", va="center")
        if imp:
            a2.plot(r["solo"], imp, mk, mfc=mfc, mec="k", ms=3.8)
            a2.annotate(n, (r["solo"], imp), xytext=off2[n], textcoords="offset points", fontsize=5.6,
                        ha="right" if off2[n][0] < 0 else "left", va="center")
    a1.set_ylabel("own slowdown with busy\nSMT sibling (x)")
    a2.set_ylabel("slowdown imposed on\nAES-GCM sibling (x)")
    for ax in (a1, a2):
        ax.set_xlabel("standalone time (s)")
        ax.set_xlim(0.7, 3.6)
    a1.set_title("(a) slowdown experienced", loc="left")
    a2.set_title("(b) slowdown imposed", loc="left")
    fig.tight_layout(w_pad=0.8)
    DATA["fig5_compiler_smt"] = d
    save(fig, "fig5_compiler_smt")


# ------------------------------------------------------------------ Upgrade U: objectives
def fig_objectives():
    sys.path.insert(0, str(ROOT / "final_campaign/scripts"))
    import mo  # noqa: E402
    U = mo.land_U()["U"]
    L = U["L"]
    cells = sorted(L["makespan"])
    ms = {c: np.mean(L["makespan"][c]) for c in cells}
    sl = {c: np.mean(L["max_slowdown"][c]) for c in cells}
    mk = {"ossl": ("o", "k", "OpenSSL default (AES-NI + AVX GCM)"), "ossl_noavx": ("o", "white", "OpenSSL, AVX bit cleared"),
          "bssl_ni": ("^", "white", "BearSSL x86ni")}
    fig, ax = plt.subplots(figsize=(COL, 2.15))
    for cr, (m, fc, lab) in mk.items():
        cc = [c for c in cells if c[1].split("@")[0] == cr]
        ax.scatter([ms[c] for c in cc], [sl[c] for c in cc], marker=m, facecolors=fc, edgecolors="k", s=12, lw=0.6,
                   label=lab, zorder=2)
    jm, js, base = min(cells, key=ms.get), min(cells, key=sl.get), tuple(U["base"])
    for c, t, xy, ha in [(jm, "makespan optimum", (6, 34), "left"), (js, "max-slowdown optimum", (10, -2), "left"),
                         (base, "conservative baseline", (-6, 22), "right")]:
        ax.annotate(f"{t}\n{c[0]} / {c[1].split('@')[0]} / {c[2]}", (ms[c], sl[c]), xytext=xy, textcoords="offset points", fontsize=5.6, ha=ha, va="center",
                    arrowprops=dict(arrowstyle="-", lw=0.5, color="0.3"))
        ax.scatter([ms[c]], [sl[c]], s=40, facecolors="none", edgecolors=ACC, lw=0.9, zorder=3)
    ax.set_xlabel("batch makespan (s)")
    ax.set_ylabel("maximum relative slowdown (x)")
    ax.set_ylim(1.2, 2.12)
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), handletextpad=0.1, ncol=2, columnspacing=0.8, fontsize=6)
    DATA["fig6_upgrade_objectives"] = {f"{c[0]}|{c[1]}|{c[2]}": {"makespan": ms[c], "max_slowdown": sl[c]} for c in cells}
    DATA["fig6_upgrade_objectives"]["_optima"] = {"makespan": list(jm), "max_slowdown": list(js), "baseline": list(base)}
    DATA["fig6_upgrade_objectives"]["_solo"] = U["solo"]
    save(fig, "fig6_upgrade_objectives")


# ------------------------------------------------------------------ agents vs app-first sequential (Experiment C replay)
def fig_convergence():
    sys.path.insert(0, str(ROOT / "final_campaign/scripts"))
    import analyze_agents as AA  # noqa: E402
    import baselines_grid as B  # noqa: E402
    envs = [("AMEM", "A-MEM"), ("CMP", "CMP"), ("DMEM", "D-MEM"), ("DOM", "DOM")]
    runs = [json.load(open(f)) for f in sorted(glob.glob(str(ROOT / "final_campaign/runs/*/*/result.json")))]
    fig, axs = plt.subplots(1, 4, figsize=(DCOL, 1.45), sharey=True)
    d = {}
    for ax, (e, title) in zip(axs, envs):
        env = B.Env(e)
        bl = json.load(open(ROOT / f"final_campaign/results/baselines_{e}.json"))
        o, base = env.oracle, bl["base_mean"]
        k = np.arange(1, 17)
        pad = lambda t: [100 * (AA.at(t, i, base) / o - 1) for i in k]  # best-so-far stays after a method stops early
        seq = np.array([pad(x["traj_mean"]) for x in bl["methods"]["seq:app>os" if e != "DMEM" else "seq:app>crypto>os"]["matched"]])
        mb = np.array([pad(x["traj_mean"]) for x in bl["methods"]["model_based"]["matched"]])
        ax.fill_between(k, np.percentile(seq, 10, 0), np.percentile(seq, 90, 0), color="0.88", lw=0, step="post",
                        label="app-first, 10th-90th percentile" if e == "AMEM" else None)
        ax.step(k, seq.mean(0), where="post", color="0.4", ls="--", lw=1.1, label="app-first sequential (20 seeds)")
        de = {"oracle_s": o, "seq_mean": seq.mean(0).tolist(), "seq_p10": np.percentile(seq, 10, 0).tolist(),
              "seq_p90": np.percentile(seq, 90, 0).tolist(), "model_based_mean": mb.mean(0).tolist()}
        for r in sorted((r for r in runs if r["env"] == e and r["arm"] == "Gc"), key=lambda r: r["seed"]):
            t = AA.traj(r, env)
            g = [100 * (AA.at(t, i, base) / o - 1) for i in k]
            ax.step(k, g, where="post", color="k", lw=1.0, label="informed agent Gc (3 seeds)" if r["seed"] == 1 else None)
            de[f"Gc_s{r['seed']}"] = g
        ax.axhline(2, color="0.3", lw=0.5, ls=":")
        ax.set_title(title, loc="left")
        ax.set_xlabel("configurations evaluated")
        ax.set_ylim(-0.5, 27)
        ax.set_xlim(1, 16)
        if e == "AMEM":
            ax.annotate("band to 43%", (1.2, 26.5), fontsize=5.5, va="top")
        d[e] = de
    axs[0].set_ylabel("best-so-far gap to\nexhaustive optimum (%)")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(0.5, 0.98), handlelength=2.2)
    DATA["fig8_convergence"] = d
    save(fig, "fig8_convergence")


def fig_blind():
    """Informed vs architecture-blind agent (same budget, same landscapes)."""
    sys.path.insert(0, str(ROOT / "final_campaign/scripts"))
    import analyze_agents as AA  # noqa: E402
    import baselines_grid as B  # noqa: E402
    runs = [json.load(open(f)) for f in sorted(glob.glob(str(ROOT / "final_campaign/runs/*/*/result.json")))]
    fig, axs = plt.subplots(1, 2, figsize=(COL, 1.65), sharey=True)
    d = {}
    for ax, e in zip(axs, ["CMP", "DOM"]):
        env = B.Env(e)
        bl = json.load(open(ROOT / f"final_campaign/results/baselines_{e}.json"))
        o, base = env.oracle, bl["base_mean"]
        k = np.arange(1, 17)
        for arm, ls, col, lab in [("Gc", "-", "k", "informed (named layers, jobs)"), ("Gcb", "--", "0.45", "anonymized (names removed)")]:
            for r in sorted((r for r in runs if r["env"] == e and r["arm"] == arm), key=lambda r: r["seed"]):
                t = AA.traj(r, env)
                g = [100 * (AA.at(t, i, base) / o - 1) for i in k]
                ax.step(k, g, where="post", color=col, ls=ls, lw=1.0, label=lab if r["seed"] == 1 else None)
                d[f"{e}|{arm}_s{r['seed']}"] = g
        ax.axhline(2, color="0.3", lw=0.5, ls=":")
        ax.set_title(e, loc="left")
        ax.set_xlabel("configurations evaluated")
        ax.set_ylim(-0.5, 16)
        ax.set_xlim(1, 16)
    axs[0].set_ylabel("best-so-far gap (%)")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.97), handlelength=2.2)
    DATA["fig9_blind"] = d
    save(fig, "fig9_blind")


# ------------------------------------------------------------------ security: timing-harness artifact and sensitivity
def fig_security():
    fresh = {}
    for f in glob.glob(str(ROOT / "autonomous_security_investigation/raw/fresh/*.result.json")):
        r = json.load(open(f))
        if "max_t" in r:
            it = r["item"]
            fresh[(it["impl"], it["context"], it["test"], it["prep"], it["seed"])] = r["max_t"]
    # Kaby Lake (Ookay) archived values: security_interactions/CROSS_LAYER_SECURITY_REPORT.md (CLS:28-32, CLS:226),
    # verified in final_campaign/docs/PRIOR_FACTS_VERIFIED.md items 3.6-3.8, 3.11.
    kaby = {"AES-GCM, default prep.": [33, 40], "memcpy (no AES), default prep.": [44.4, 37.7],
            "AES-GCM, uniform prep.": [2.08, 2.18, 2.65]}
    coffee = {"AES-GCM, default prep.": [fresh[("ossl", "isolated", "pt", "default", 11)], fresh[("ossl", "isolated", "pt", "default", 12)]],
              "memcpy (no AES), default prep.": [fresh[("ossl", "isolated", "memcpy", "default", 11)]],
              "AES-GCM, uniform prep.": [fresh[("ossl", "isolated", "pt", "uniform", 11)]]}
    cal_k = {"none\n(isolated)": 282, "idle sibling,\nother cores busy": 272, "FP job\n(ep.A)": 96, "memory job\n(mg.A)": 27}
    cal_c = {"none\n(isolated)": fresh[("ossl", "isolated", "cal", "uniform", 11)],
             "Spectre job P": fresh[("ossl", "pPC", "cal", "uniform", 11)],
             "FP job\n(ep.A)": fresh[("ossl", "pPM", "cal", "uniform", 11)]}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(DCOL, 1.8), gridspec_kw={"width_ratios": [1, 1.25]})
    conds = list(kaby)
    for i, cnd in enumerate(conds):
        for dx, src, mk, mfc in [(-0.12, kaby, "o", "k"), (0.12, coffee, "s", "white")]:
            v = src[cnd]
            if src is kaby and cnd.startswith("AES-GCM, default"):
                a1.plot([i + dx] * 2, v, color="k", lw=1.6)  # reported as a range over 5 runs
                a1.plot([i + dx] * 2, v, mk, mfc=mfc, mec="k", ms=3.5)
            else:
                a1.plot([i + dx] * len(v), v, mk, mfc=mfc, mec="k", ms=3.5, ls="none")
    a1.plot([], [], "o", color="k", ms=3.5, label="Kaby Lake i7-7700 (archived)")
    a1.plot([], [], "s", mfc="white", mec="k", ms=3.5, label="Coffee Lake i7-8700 (fresh)")
    a1.set_yscale("log")
    a1.axhspan(0.5, 4.5, color="0.92", lw=0)
    a1.text(1.0, 2.2, "below detection threshold (|t| < 4.5)", fontsize=5.6, ha="center", va="center")
    a1.set_ylim(1, 120)
    a1.set_xticks(range(3), [c.replace(", ", ",\n") for c in conds])
    a1.set_ylabel("dudect max |t| (64 B)")
    a1.legend(loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=2, handletextpad=0.1, columnspacing=0.8)
    a1.set_ylim(1, 300)
    a1.set_title("(a) plaintext test vs. harness-only control", loc="left")
    xs_k = np.array([0, 1, 3, 4])  # none, idle sibling, FP job, memory job
    a2.plot(xs_k, list(cal_k.values()), "o", color="k", ms=3.5, label="Kaby Lake (archived, median of 3)")
    pos_c = {"none\n(isolated)": 0, "Spectre job P": 2, "FP job\n(ep.A)": 3}
    a2.plot([pos_c[k] + 0.08 for k in cal_c], list(cal_c.values()), "s", mfc="white", mec="k", ms=3.5,
            label="Coffee Lake (fresh, 1 run)")
    a2.set_xticks([0, 1, 2, 3, 4], ["none\n(isolated)", "idle sibling,\nother cores busy", "Spectre-V1\njob P", "FP job\n(ep.A)", "memory\njob (mg.A)"])
    a2.set_xlim(-0.5, 4.5)
    a2.set_yscale("log")
    a2.axhspan(0.5, 4.5, color="0.92", lw=0)
    a2.set_ylim(1, 600)
    a2.set_ylabel("positive-control max |t|")
    a2.set_xlabel("program on the crypto service's SMT sibling")
    a2.legend(loc="upper right", ncol=2, handletextpad=0.1, columnspacing=0.8)
    a2.set_ylim(1, 3000)
    a2.set_title("(b) detectability of a known 1-IMUL timing difference", loc="left")
    fig.tight_layout(w_pad=1.5)
    DATA["fig10_security"] = {"kaby": kaby, "coffee": coffee, "cal_kaby": cal_k, "cal_coffee": cal_c}
    save(fig, "fig10_security")


if __name__ == "__main__":
    for f in (fig_dom_crossing, fig_w1_sweep, fig_dom_jobs, fig_partner, fig_compiler, fig_objectives, fig_convergence,
              fig_blind, fig_security):
        f()
        print("ok", f.__name__)
    json.dump(DATA, open(OUT / "figure_data.json", "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
