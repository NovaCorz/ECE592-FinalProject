#!/usr/bin/env python3
"""Result figures from ../results/*.csv (run evaluate.py table first). usage: figures.py [all|NAME ...]"""
import csv, json, statistics as st, sys
from collections import defaultdict

import numpy as np
from interaction import style, save, ME, INK, INK2, GRID

plt = style()
RES = ME / "results"
INTER = json.load(open(RES / "interaction/summary.json"))
APPC = {"F": "#257de0", "G": "#00b894", "H": "#f47230"}  # validated slots 1, 3, 2
APPN = {"F": "F single agent", "G": "G perf. agent + det. evaluator", "H": "H dual agent (proposed)"}
CONV = [("independent", "A independent"), ("seq_mit_first", "B seq. mitigation-first"), ("seq_place_first", "B seq. placement-first"),
        ("coordinate", "coordinate descent"), ("greedy", "greedy"), ("random", "C random"), ("model_based", "D Bayesian (makespan)"),
        ("critical_path", "E critical path (per-job)"), ("model_perjob", "E per-job Bayesian")]


def rows(name):
    f = RES / f"{name}.csv"
    return list(csv.DictReader(open(f))) if f.exists() else []


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def agents(model=None):
    a = rows("agent_runs")
    return [r for r in a if model is None or r["llm"] == model]


def fig_gaps():
    conv, ag = rows("conventional_runs"), agents("claude:claude-opus-5-5")
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.3), sharex=True, constrained_layout=True)
    for ax, wl in zip(axs, ("W1", "W2")):
        labels, y = [], 0
        for m, lab in CONV:
            g = sorted(float(r["gap_pct"]) for r in conv if r["workload"] == wl and r["method"] == m)
            if not g:
                continue
            q1, med, q3 = np.percentile(g, [25, 50, 75])
            ax.plot([q1, q3], [y, y], color=INK2, lw=2.2, solid_capstyle="round")
            ax.plot(med, y, "o", color=INK, ms=4)
            labels.append(lab); y += 1
        for a in "FGH":
            g = [float(r["gap_pct"]) for r in ag if r["workload"] == wl and r["approach"] == a]
            if g:
                ax.plot(g, [y] * len(g), "o", color=APPC[a], ms=5, mec="white", mew=0.6, alpha=0.95)
                ax.plot(st.mean(g), y, "|", color=INK, ms=10, mew=1.4)
            labels.append(APPN[a] + f" (n={len(g)})"); y += 1
        d = 100 * INTER[wl]["noise"]["delta_95_s"] / INTER[wl]["oracle"]["makespan"]
        ax.axvspan(0, d, color="#e8f1fc", zorder=0)
        ax.set_yticks(range(len(labels)), labels if wl == "W1" else [""] * len(labels), fontsize=7)
        ax.invert_yaxis()
        ax.set_title(f"{wl}"); ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True)
    fig.supxlabel("final optimality gap vs permitted-space oracle (%)", fontsize=8.5)
    fig.text(0.5, -0.06, "conventional: median (dot) and IQR (bar) over 100 seeds; agents (Opus 5.5): individual runs (dots), mean (|); "
             "shaded: within measurement noise of the oracle", ha="center", fontsize=7, color=INK2)
    save(fig, "fig_gaps"); plt.close(fig)


def fig_convergence():
    conv, ag = rows("conventional_runs"), agents("claude:claude-opus-5-5")
    raw = {}
    for f in (RES / "conventional").glob("*.jsonl"):
        for l in open(f):
            c = json.loads(l)
            raw.setdefault((c["workload"], c["method"]), []).append(c["best_so_far"])
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.0), constrained_layout=True)
    grays = {"random": ("#9c9c9c", "--"), "model_based": ("#666666", "-"), "model_perjob": ("#191919", "-"),
             "seq_mit_first": ("#9c9c9c", ":")}
    names = {"random": "C random (median)", "model_based": "D Bayesian (median)", "model_perjob": "E per-job Bayesian (median)",
             "seq_mit_first": "B seq. mitigation-first (median)"}
    for ax, wl in zip(axs, ("W1", "W2")):
        o, ref = INTER[wl]["oracle"]["makespan"], INTER[wl]["reference"]["makespan"]
        x = range(0, 9)
        for m, (c, ls) in grays.items():
            b = np.array([[ref] + s for s in raw.get((wl, m), [])])
            if len(b):
                ax.plot(x, 100 * (np.median(b, 0) / o - 1), ls, color=c, lw=1.4, label=names[m])
        for a in "FGH":
            runs = []
            for r in ag:
                if r["workload"] == wl and r["approach"] == a:
                    res = json.load(open(ME / f"runs/{wl}/{r['run']}/result.json"))
                    runs.append([ref] + res["best_so_far"])
            for b in runs:
                ax.plot(x, [100 * (v / o - 1) for v in b], color=APPC[a], lw=0.8, alpha=0.45)
            if runs:
                ax.plot(x, 100 * (np.mean(runs, 0) / o - 1), color=APPC[a], lw=2.0, label=APPN[a] + " (mean)")
        ax.axhspan(0, 100 * INTER[wl]["noise"]["delta_95_s"] / o, color="#e8f1fc", zorder=0)
        ax.set_xlabel("evaluations (0 = reference)"); ax.set_title(f"{wl}: best-so-far gap to oracle (%)")
        ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True); ax.set_xticks(list(x))
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, [x.replace(" (mean)", " (Opus 5.5, mean; thin: runs)") for x in l], loc="lower center", bbox_to_anchor=(0.5, -0.2), ncol=3, fontsize=6.5)
    save(fig, "fig_convergence"); plt.close(fig)


def fig_security():
    ag = [r for r in agents("claude:claude-opus-5-5") if r.get("unsupported") not in (None, "")]
    mets = [("wrong_statuses", "wrong final\nstatuses / run"), ("unsupported", "unsupported\nconclusions / run"),
            ("findings_found", "established findings\nA1-A5 found / run"), ("concerns_correct", "reference concerns\nR1-R9 correct / run")]
    fig, axs = plt.subplots(1, 4, figsize=(7.2, 2.5), constrained_layout=True)
    for ax, (m, lab) in zip(axs, mets):
        for i, wl in enumerate(("W1", "W2")):
            for j, a in enumerate("FGH"):
                v = [num(r.get(m)) for r in ag if r["workload"] == wl and r["approach"] == a and num(r.get(m)) is not None]
                xx = i * 4 + j
                if v:
                    ax.bar(xx, st.mean(v), color=APPC[a], width=0.8, label=APPN[a] if (i == 0 and m == mets[0][0]) else None)
                    ax.plot([xx] * len(v), v, "o", color=INK, ms=2.5)
        ax.set_xticks([1, 5], ["W1", "W2"]); ax.set_title(lab, fontsize=7.5)
        ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
    fig.legend(loc="lower center", bbox_to_anchor=(0.5, -0.14), ncol=3, fontsize=7)
    fig.suptitle("Opus 5.5, 3 runs per cell (dots); bars = mean", fontsize=7.5, color=INK2, y=1.06)
    save(fig, "fig_security"); plt.close(fig)


def fig_tokens():
    ag = [r for r in rows("agent_runs") if r["approach"] in "FGH"]
    models = [m for m in ("claude:claude-opus-5-5", "claude:claude-sonnet-5-5", "claude:claude-haiku-5-5", "codex:gpt-6.2-sol")
              if any(r["llm"] == m for r in ag)]
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.6), constrained_layout=True)
    for ax, (m, lab) in zip(axs, (("cost_usd", "cost per run (USD; Codex: not reported)"), ("output_tokens", "output tokens per run"),
                                  ("llm_calls", "LLM calls per run"))):
        for i, mod in enumerate(models):
            for j, a in enumerate("FGH"):
                v = [num(r[m]) or 0 for r in ag if r["llm"] == mod and r["approach"] == a]
                if not v or (m == "cost_usd" and mod.startswith("codex")):
                    continue
                x = i * 4 + j
                ax.bar(x, st.mean(v), color=APPC[a], width=0.8, label=APPN[a] if (i == 0 and m == "cost_usd") else None)
                ax.plot([x] * len(v), v, "o", color=INK, ms=2)
        ax.set_xticks([i * 4 + 1 for i in range(len(models))], [x.split(":")[-1].replace("claude-", "").replace("-5-5", " 5.5").replace("gpt-6.2-sol", "gpt-6.2") for x in models], fontsize=6.5)
        ax.set_title(lab, fontsize=7.5); ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
    fig.legend(loc="lower center", bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=7)
    save(fig, "fig_tokens"); plt.close(fig)


def fig_models():
    ag = [r for r in rows("agent_runs") if r["approach"] in "FGH"]
    models = [m for m in ("claude:claude-opus-5-5", "claude:claude-sonnet-5-5", "claude:claude-haiku-5-5", "codex:gpt-6.2-sol")
              if any(r["llm"] == m for r in ag)]
    if len(models) < 2:
        return
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9), constrained_layout=True)
    for ax, (m, lab) in zip(axs, (("gap_pct", "final gap to oracle (%)"), ("wrong_statuses", "wrong final statuses per run"))):
        for i, mod in enumerate(models):
            for j, a in enumerate("FGH"):
                for wl, mk, dx in (("W1", "o", -0.15), ("W2", "s", 0.15)):
                    v = [num(r[m]) for r in ag if r["llm"] == mod and r["approach"] == a and r["workload"] == wl and num(r[m]) is not None]
                    ax.plot([i * 4 + j + dx] * len(v), v, mk, color=APPC[a], ms=4, mec="white", mew=0.5, alpha=0.9,
                            label=(APPN[a] if (i == 0 and wl == "W1" and m == "gap_pct") else None))
        ax.set_xticks([i * 4 + 1 for i in range(len(models))],
                      [x.split(":")[-1].replace("claude-", "").replace("-5-5", " 5.5").replace("gpt-6.2-sol", "gpt-6.2") for x in models], fontsize=7)
        ax.set_title(lab + "  (circle W1, square W2)", fontsize=7.5); ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
    fig.legend(loc="lower center", bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=7)
    save(fig, "fig_models"); plt.close(fig)


def fig_hw():
    pts = []
    for wl in ("W1", "W2"):
        f = ME / f"hardware/confirm_{wl}.jsonl"
        if f.exists():
            main = [json.loads(l) for l in open(f)]
            pts += [(wl, p) for p in main]
            fs = ME / f"hardware/confirm_{wl}_supp.jsonl"
            if fs.exists():  # supplement: configurations not measured in session 1 (anchors shown from session 1)
                seen = {p["key"] for p in main}
                pts += [(wl, json.loads(l)) for l in open(fs) if json.loads(l)["key"] not in seen]
    if not pts:
        return
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.0), constrained_layout=True)
    for ax, wl in zip(axs, ("W1", "W2")):
        P = sorted([p for w, p in pts if w == wl], key=lambda p: p["replay_makespan"])
        for i, p in enumerate(P):
            ms = p["summary"]["makespans"]
            ax.plot([i] * len(ms), ms, "o", color="#257de0", ms=2.5, alpha=0.7)
            ax.plot(i, np.median(ms), "_", color=INK, ms=10, mew=1.6)
            ax.plot(i, p["replay_makespan"], "x", color="#f47230", ms=5, mew=1.2)
        ax.set_xticks(range(len(P)), [p["key"].replace("_", "/") for p in P], rotation=60, fontsize=6.3)
        ax.set_title(f"{wl}: fresh hardware (dots, median -) vs replay (x)", fontsize=8)
        ax.set_ylabel("makespan (s)"); ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
    save(fig, "fig_hw"); plt.close(fig)


FIGS = {"gaps": fig_gaps, "convergence": fig_convergence, "security": fig_security, "tokens": fig_tokens,
        "models": fig_models, "hw": fig_hw}

if __name__ == "__main__":
    for n in (sys.argv[1:] if len(sys.argv) > 1 and sys.argv[1] != "all" else FIGS):
        FIGS[n]()
